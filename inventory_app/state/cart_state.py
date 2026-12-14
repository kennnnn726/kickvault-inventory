from uuid import uuid4

import reflex as rx

from inventory_app.services import inventory
from inventory_app.state.live_state import LiveState
from inventory_app.state.schemas import PAYMENT_METHODS, SHOE_CATEGORIES, US_SIZES, CartItemDTO, OrderLogDTO, ProductDTO


class CartState(LiveState):
    store_products: list[ProductDTO] = []
    customer_orders: list[OrderLogDTO] = []
    _cart_quantities: dict[str, int] = {}
    search_query: str = ""
    selected_category: str = "All"
    last_order_confirmation: str = ""
    bag_notice: str = ""
    _checkout_key: str = ""

    # Nike-style modals
    selected_product_id: int | None = None
    selected_sizes: list[str] = []
    selected_size_filter: str = "All"
    selected_payment_method: str = ""
    bag_open: bool = False
    orders_open: bool = False

    def set_search_query(self, val: str) -> None:
        self.search_query = val

    def set_selected_category(self, cat: str) -> None:
        if cat in SHOE_CATEGORIES:
            self.selected_category = cat

    def set_selected_size_filter(self, size: str):
        if size in ("All", *US_SIZES):
            self.selected_size_filter = size

    def set_selected_payment_method(self, method: str):
        if method in PAYMENT_METHODS and method != self.selected_payment_method:
            self.selected_payment_method = method
            self._checkout_key = uuid4().hex

    def open_orders_modal(self):
        if not self._authorized("user"):
            return self._home()
        self.orders_open = True

    def set_bag_open(self, val: bool) -> None:
        self.bag_open = val

    def set_orders_open(self, val: bool) -> None:
        self.orders_open = val and self._authorized("user")

    def open_product_detail(self, product_id: int):
        if product_id in {product.id for product in self.store_products}:
            self.selected_product_id = product_id
            self.selected_sizes = []

    def close_product_detail(self):
        self.selected_product_id = None
        self.selected_sizes = []

    def select_size(self, size: str):
        if size not in US_SIZES:
            return
        if size in self.selected_sizes:
            self.selected_sizes = [selected for selected in self.selected_sizes if selected != size]
        else:
            self.selected_sizes = [*self.selected_sizes, size]

    def _apply_snapshot(self, snapshot: inventory.Snapshot) -> None:
        if self.store_products != snapshot.products:
            self.store_products = snapshot.products
        if self.customer_orders != snapshot.orders:
            self.customer_orders = snapshot.orders
        ids = {product.id for product in snapshot.products}
        available = {
            key: qty for key, qty in self._cart_quantities.items()
            if int(key.split("|", 1)[0]) in ids
        }
        if available != self._cart_quantities:
            self._set_bag(available)
            self.bag_notice = "Unavailable sneakers were removed from your bag."

    def load_storefront(self):
        if self.is_authenticated and not self._authorized("user"):
            return self._home()
        return LiveState.stream_updates

    def _set_bag(self, quantities: dict[str, int]) -> None:
        self._cart_quantities = quantities
        self._checkout_key = uuid4().hex

    @rx.var(cache=True)
    def selected_product(self) -> ProductDTO | None:
        if self.selected_product_id is None:
            return None
        return next((p for p in self.store_products if p.id == self.selected_product_id), None)

    @rx.var(cache=True)
    def filtered_products(self) -> list[ProductDTO]:
        items = self.store_products
        if self.selected_category != "All":
            items = [p for p in items if p.category.lower() == self.selected_category.lower()]
        if self.selected_size_filter != "All":
            items = [product for product in items if any(
                option.size == self.selected_size_filter and option.available for option in product.sizes
            )]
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

    @rx.var(cache=True)
    def cart_items(self) -> list[CartItemDTO]:
        product_map = {p.id: p for p in self.store_products}
        items: list[CartItemDTO] = []
        for key, qty in self._cart_quantities.items():
            if qty <= 0 or "|" not in key:
                continue
            pid_str, size = key.split("|", 1)
            pid = int(pid_str)
            if pid in product_map:
                p = product_map[pid]
                size_obj = next((s for s in p.sizes if s.size == size), None)
                avail = size_obj.qty if size_obj else 0
                sub = float(inventory.money(p.price) * qty)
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

    @rx.var(cache=True)
    def cart_total_display(self) -> str:
        total = sum(inventory.money(item.subtotal) for item in self.cart_items)
        return f"₱{total:,.2f}"

    @rx.var(cache=True)
    def cart_item_count(self) -> int:
        return sum(self._cart_quantities.values())

    @rx.var(cache=True)
    def cannot_checkout(self) -> bool:
        return not self.cart_item_count or (self.is_authenticated and not self.selected_payment_method)

    @rx.var(cache=True)
    def checkout_button_label(self) -> str:
        if not self.is_authenticated:
            return "Sign In to Checkout"
        if not self.selected_payment_method:
            return "Select a Payment Method"
        return f"Place Order · {self.selected_payment_method}"

    def add_selected_to_bag(self):
        if not self.selected_sizes:
            return rx.toast.warning("Please select at least one US size.")
        return self._add_to_bag(self.selected_product_id, self.selected_sizes, open_bag=True)

    def increment_bag_item(self, cart_key: str):
        if cart_key not in self._cart_quantities:
            return
        pid_str, size = cart_key.split("|", 1)
        return self._add_to_bag(int(pid_str), [size], open_bag=False)

    def _add_to_bag(self, product_id: int | None, sizes: list[str], *, open_bag: bool):
        product = next((p for p in self.store_products if p.id == product_id), None)
        if not product:
            return rx.toast.error("This sneaker is no longer available.")

        stock = {option.size: option.qty for option in product.sizes}
        updated = dict(self._cart_quantities)
        for size in sizes:
            key = f"{product_id}|{size}"
            available = stock.get(size, 0)
            if updated.get(key, 0) >= available:
                return rx.toast.warning(f"Only {available} pair(s) available in {size} for '{product.name}'.")
            updated[key] = updated.get(key, 0) + 1

        self._set_bag(updated)
        self.last_order_confirmation = ""
        self.bag_notice = ""
        if open_bag:
            self.bag_open = True
        return rx.toast.success(f"Added {product.name} ({', '.join(sizes)}) to Bag.")

    def decrement_bag_item(self, cart_key: str) -> None:
        if cart_key not in self._cart_quantities:
            return
        current_qty = self._cart_quantities.get(cart_key, 0)
        updated = dict(self._cart_quantities)
        if current_qty <= 1:
            updated.pop(cart_key, None)
        else:
            updated[cart_key] = current_qty - 1
        self._set_bag(updated)

    def remove_bag_item(self, cart_key: str) -> None:
        if cart_key not in self._cart_quantities:
            return
        updated = dict(self._cart_quantities)
        updated.pop(cart_key, None)
        self._set_bag(updated)


    async def checkout(self):
        if not self._authorized("user"):
            self.bag_open = False
            return self._home()
        if not self._cart_quantities:
            return rx.toast.error("Your bag is empty.")
        if not self.selected_payment_method:
            return rx.toast.warning("Choose a payment method before checking out.")
        prices = {item.product_id: item.price for item in self.cart_items}
        receipt, error = await self._transaction(
            inventory.checkout, dict(self._cart_quantities), self._checkout_key, prices, self.selected_payment_method
        )
        if error:
            return error
        self._set_bag({})
        self.bag_open = False
        self.selected_payment_method = ""
        self.bag_notice = ""
        self.last_order_confirmation = (
            f"Order #{receipt.order_id} confirmed (Pending)! "
            f"Total: ₱{receipt.total:,.2f} ({receipt.quantity} pair/s)."
        )
        self.close_product_detail()
        return rx.toast.success(self.last_order_confirmation)
