import asyncio
import json
from datetime import datetime, timezone
from typing import Optional
import reflex as rx
from sqlmodel import select
from inventory_app.models import Order, OrderItem, Product
from inventory_app.state.auth_state import AuthState
from inventory_app.state.schemas import (
    CartItemDTO,
    OrderLogDTO,
    ProductDTO,
    SizeOptionDTO,
    US_SIZES,
    parse_size_stock,
    resolve_stock_status,
)


class CartState(AuthState):
    store_products: list[ProductDTO] = []
    customer_orders: list[OrderLogDTO] = []
    cart_quantities: dict[str, int] = {}
    search_query: str = ""
    selected_category: str = "All"
    selected_size_filter: str = "All"
    last_order_confirmation: str = ""
    confirmation_seq: int = 0
    confirmation_user_id: Optional[int] = None
    active_cart_user_id: Optional[int] = None
    is_store_polling: bool = False

    selected_product_id: Optional[int] = None
    selected_size: str = ""
    selected_sizes: list[str] = []
    selected_payment_method: str = ""
    bag_open: bool = False
    orders_open: bool = False

    def set_search_query(self, val: str) -> None:
        self.search_query = val
        if val.strip() != "":
            self.selected_product_id = None

    def set_selected_category(self, cat: str) -> None:
        self.selected_category = cat
        self.selected_product_id = None

    def set_selected_size_filter(self, size: str) -> None:
        self.selected_size_filter = size

    def set_bag_open(self, val: bool) -> None:
        self.bag_open = val

    def set_orders_open(self, val: bool) -> None:
        self.orders_open = val

    def set_selected_payment_method(self, method: str) -> None:
        self.selected_payment_method = method

    def _sync_session_owner(self) -> None:
        if self.active_cart_user_id is not None and self.current_user_id != self.active_cart_user_id:
            self.cart_quantities = {}
            self.selected_payment_method = ""
            self.customer_orders = []
            self.last_order_confirmation = ""
            self.confirmation_user_id = None
            self.bag_open = False
            self.orders_open = False
        if self.confirmation_user_id is not None and self.current_user_id != self.confirmation_user_id:
            self.last_order_confirmation = ""
            self.confirmation_user_id = None
        self.active_cart_user_id = self.current_user_id

    @rx.event(background=True)
    async def auto_clear_confirmation(self, seq: int):
        await asyncio.sleep(10)
        async with self:
            if self.confirmation_seq == seq:
                self.last_order_confirmation = ""
                self.confirmation_user_id = None

    def open_orders_modal(self):
        if not self.is_authenticated:
            self.auth_mode = "login"
            return [
                rx.toast.info("Sign in to view your order history."),
                rx.redirect("/login"),
            ]
        self._sync_session_owner()
        self._fetch_customer_orders()
        self.orders_open = True

    def open_product_detail(self, product_id: int) -> None:
        self.selected_product_id = product_id
        initial = self.selected_size_filter if self.selected_size_filter != "All" else ""
        self.selected_size = initial
        self.selected_sizes = [initial] if initial else []

    def close_product_detail(self) -> None:
        self.selected_product_id = None
        self.selected_size = ""
        self.selected_sizes = []

    def select_size(self, size: str) -> None:
        updated = list(self.selected_sizes)
        if size in updated:
            updated.remove(size)
        else:
            updated.append(size)
        self.selected_sizes = updated
        self.selected_size = updated[-1] if updated else ""

    def _fetch_store_products(self) -> None:
        with rx.session() as session:
            db_products = session.exec(
                select(Product)
                .where(Product.is_archived == False)
                .order_by(Product.id.desc())
            ).all()
            dtos: list[ProductDTO] = []
            for p in db_products:
                size_map = parse_size_stock(getattr(p, "size_stock_json", "{}"), p.stock_quantity)
                total_qty = sum(size_map.values())
                dtos.append(
                    ProductDTO(
                        id=p.id,
                        name=p.name,
                        brand=getattr(p, "brand", "Nike") or "Nike",
                        category=p.category,
                        colorway=getattr(p, "colorway", "") or "",
                        image_url=getattr(p, "image_url", "") or "",
                        description=p.description,
                        price=p.price,
                        price_display=f"₱{p.price:,.2f}",
                        stock_quantity=total_qty,
                        sizes=[
                            SizeOptionDTO(size=sz, qty=size_map[sz], available=size_map[sz] > 0)
                            for sz in US_SIZES
                        ],
                        stock_tag=p.stock_tag,
                        effective_status=resolve_stock_status(total_qty, p.stock_tag),
                        is_archived=p.is_archived,
                    )
                )
            self.store_products = dtos

    def _fetch_customer_orders(self) -> None:
        if not self.is_authenticated or not self.current_user_id:
            self.customer_orders = []
            return

        with rx.session() as session:
            db_orders = session.exec(
                select(Order)
                .where(Order.user_id == self.current_user_id)
                .order_by(Order.created_at.desc())
                .limit(20)
            ).all()
            orders: list[OrderLogDTO] = []
            for order in db_orders:
                items = session.exec(
                    select(OrderItem).where(OrderItem.order_id == order.id)
                ).all()
                summary = ", ".join(
                    f"{i.product_name} [{getattr(i, 'size', 'US 9')}] x{i.quantity}"
                    for i in items
                )
                orders.append(
                    OrderLogDTO(
                        id=order.id,
                        username=order.username,
                        total_amount=round(order.total_amount, 2),
                        total_display=f"₱{order.total_amount:,.2f}",
                        item_count=order.item_count,
                        summary=summary or "No items",
                        status=getattr(order, "status", "Pending") or "Pending",
                        payment_method=getattr(order, "payment_method", "Cash on Delivery") or "Cash on Delivery",
                        created_at=order.created_at.strftime("%b %d, %H:%M"),
                    )
                )
            self.customer_orders = orders

    def load_storefront(self):
        self._sync_session_owner()
        self._fetch_store_products()
        if self.is_authenticated:
            self._fetch_customer_orders()
        else:
            self.customer_orders = []
        if not self.is_store_polling:
            return CartState.poll_store_updates

    @rx.event(background=True)
    async def poll_store_updates(self):
        async with self:
            if self.is_store_polling:
                return
            self.is_store_polling = True

        try:
            while True:
                await asyncio.sleep(2.5)
                async with self:
                    self._sync_session_owner()
                    self._fetch_store_products()
                    if self.is_authenticated:
                        self._fetch_customer_orders()
        except Exception:
            async with self:
                self.is_store_polling = False

    @rx.var
    def selected_product(self) -> Optional[ProductDTO]:
        if self.selected_product_id is None:
            return None
        return next((p for p in self.store_products if p.id == self.selected_product_id), None)

    @rx.var
    def filtered_products(self) -> list[ProductDTO]:
        items = self.store_products
        if self.selected_category != "All":
            items = [p for p in items if p.category.lower() == self.selected_category.lower()]
        if self.selected_size_filter != "All":
            items = [
                p
                for p in items
                if any(s.size == self.selected_size_filter and s.available for s in p.sizes)
            ]
        q = self.search_query.strip().lower()
        if not q:
            return items
        return [
            p
            for p in items
            if q in p.name.lower()
            or q in p.brand.lower()
            or q in p.category.lower()
            or q in p.colorway.lower()
        ]

    @rx.var
    def cart_items(self) -> list[CartItemDTO]:
        product_map = {p.id: p for p in self.store_products}
        items: list[CartItemDTO] = []
        for key, qty in self.cart_quantities.items():
            if qty <= 0 or "|" not in key:
                continue
            pid_str, size = key.split("|", 1)
            pid = int(pid_str)
            if pid in product_map:
                p = product_map[pid]
                size_obj = next((s for s in p.sizes if s.size == size), None)
                avail = size_obj.qty if size_obj else 0
                sub = round(p.price * qty, 2)
                items.append(
                    CartItemDTO(
                        cart_key=key,
                        product_id=p.id,
                        name=p.name,
                        brand=p.brand,
                        size=size,
                        image_url=p.image_url,
                        price=p.price,
                        price_display=f"₱{p.price:,.2f}",
                        quantity=qty,
                        available_stock=avail,
                        subtotal=sub,
                        subtotal_display=f"₱{sub:,.2f}",
                    )
                )
        return items

    @rx.var
    def cart_total_display(self) -> str:
        total = sum(item.subtotal for item in self.cart_items)
        return f"₱{total:,.2f}"

    @rx.var
    def cart_item_count(self) -> int:
        return sum(self.cart_quantities.values())

    @rx.var
    def cannot_checkout(self) -> bool:
        if self.cart_item_count == 0:
            return True
        if self.is_authenticated and not self.selected_payment_method:
            return True
        return False

    @rx.var
    def checkout_button_label(self) -> str:
        if not self.is_authenticated:
            return "Sign In to Checkout"
        if not self.selected_payment_method:
            return "Select a Payment Method"
        return f"Place Order · {self.selected_payment_method}"

    def add_selected_to_bag(self):
        if not self.selected_product_id:
            return
        chosen = list(self.selected_sizes) if self.selected_sizes else ([self.selected_size] if self.selected_size else [])
        if not chosen:
            return rx.toast.warning("Please select at least one US size first.")

        self._fetch_store_products()
        product = next((p for p in self.store_products if p.id == self.selected_product_id), None)
        if not product:
            return rx.toast.error("This sneaker is no longer available.")

        updated = dict(self.cart_quantities)
        added_names: list[str] = []
        for sz in chosen:
            size_obj = next((s for s in product.sizes if s.size == sz), None)
            avail = size_obj.qty if size_obj else 0
            key = f"{self.selected_product_id}|{sz}"
            current_qty = updated.get(key, 0)
            if current_qty + 1 > avail:
                return rx.toast.warning(
                    f"Only {avail} pair(s) available in {sz} for '{product.name}'."
                )
            updated[key] = current_qty + 1
            added_names.append(sz)

        self.cart_quantities = updated
        self.last_order_confirmation = ""
        self.bag_open = True
        sizes_label = ", ".join(added_names)
        return rx.toast.success(f"Added {product.name} ({sizes_label}) to Bag.")

    def increment_bag_item(self, cart_key: str):
        if "|" not in cart_key:
            return
        pid_str, size = cart_key.split("|", 1)
        return self._add_to_bag(int(pid_str), size, open_bag=False)

    def _add_to_bag(self, product_id: int, size: str, open_bag: bool):
        self._fetch_store_products()
        product = next((p for p in self.store_products if p.id == product_id), None)
        if not product:
            return rx.toast.error("This sneaker is no longer available.")

        size_obj = next((s for s in product.sizes if s.size == size), None)
        avail = size_obj.qty if size_obj else 0
        key = f"{product_id}|{size}"
        current_qty = self.cart_quantities.get(key, 0)

        if current_qty + 1 > avail:
            return rx.toast.warning(
                f"Only {avail} pair(s) available in {size} for '{product.name}'."
            )

        updated = dict(self.cart_quantities)
        updated[key] = current_qty + 1
        self.cart_quantities = updated
        self.last_order_confirmation = ""
        if open_bag:
            self.bag_open = True
        return rx.toast.success(f"Added {product.name} ({size}) to Bag.")

    def decrement_bag_item(self, cart_key: str) -> None:
        current_qty = self.cart_quantities.get(cart_key, 0)
        updated = dict(self.cart_quantities)
        if current_qty <= 1:
            updated.pop(cart_key, None)
        else:
            updated[cart_key] = current_qty - 1
        self.cart_quantities = updated

    def remove_bag_item(self, cart_key: str) -> None:
        updated = dict(self.cart_quantities)
        updated.pop(cart_key, None)
        self.cart_quantities = updated

    def checkout(self):
        if not self.is_authenticated:
            self.bag_open = False
            self.auth_mode = "login"
            return [
                rx.toast.info("Please sign in to complete your checkout."),
                rx.redirect("/login"),
            ]

        if not self.cart_quantities:
            return rx.toast.error("Your bag is empty.")

        if not self.selected_payment_method:
            return rx.toast.warning("Please select a payment method before checking out.")

        chosen_method = self.selected_payment_method
        parsed_entries: list[tuple[int, str, int]] = []
        for key, qty in self.cart_quantities.items():
            if qty > 0 and "|" in key:
                pid_str, size = key.split("|", 1)
                parsed_entries.append((int(pid_str), size, qty))

        product_ids = list({pid for pid, _, _ in parsed_entries})

        with rx.session() as session:
            locked_products = session.exec(
                select(Product)
                .where(Product.id.in_(product_ids))
                .with_for_update()
            ).all()
            product_map = {p.id: p for p in locked_products}
            size_maps = {
                p.id: parse_size_stock(p.size_stock_json, p.stock_quantity)
                for p in locked_products
            }

            total_amount = 0.0
            total_items = 0

            for pid, size, qty in parsed_entries:
                product = product_map.get(pid)
                if not product or product.is_archived:
                    session.rollback()
                    self._fetch_store_products()
                    return rx.toast.error("One or more sneakers in your bag are no longer available.")
                avail = size_maps[pid].get(size, 0)
                if qty > avail:
                    session.rollback()
                    self._fetch_store_products()
                    return rx.toast.error(
                        f"Insufficient {size} stock for '{product.name}' (Available: {avail})."
                    )
                size_maps[pid][size] -= qty
                total_amount += product.price * qty
                total_items += qty

            order = Order(
                user_id=self.current_user_id or 0,
                username=self.current_username,
                total_amount=round(total_amount, 2),
                item_count=total_items,
                status="Pending",
                payment_method=chosen_method,
            )
            session.add(order)
            session.flush()

            for pid, smap in size_maps.items():
                product = product_map[pid]
                product.size_stock_json = json.dumps(smap)
                product.stock_quantity = sum(smap.values())
                product.updated_at = datetime.now(timezone.utc)
                session.add(product)

            for pid, size, qty in parsed_entries:
                product = product_map[pid]
                session.add(
                    OrderItem(
                        order_id=order.id,
                        product_id=product.id,
                        product_name=product.name,
                        size=size,
                        quantity=qty,
                        unit_price=product.price,
                    )
                )

            session.commit()
            order_id = order.id

        self.cart_quantities = {}
        self.selected_payment_method = ""
        self.bag_open = False
        self.selected_product_id = None
        self._fetch_store_products()
        self._fetch_customer_orders()
        self.confirmation_seq += 1
        self.confirmation_user_id = self.current_user_id
        self.active_cart_user_id = self.current_user_id
        self.last_order_confirmation = (
            f"Order #{order_id} confirmed via {chosen_method}! Total: ₱{total_amount:,.2f} ({total_items} pair/s)."
        )
        return [
            rx.toast.success(self.last_order_confirmation),
            CartState.auto_clear_confirmation(self.confirmation_seq),
        ]
