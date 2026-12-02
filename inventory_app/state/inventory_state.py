import asyncio
import csv
import io
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
import reflex as rx
from pydantic import BaseModel
from sqlmodel import select
from inventory_app.models import Order, OrderItem, Product
from inventory_app.state.auth_state import AuthState
from inventory_app.state.schemas import (
    OrderLogDTO,
    ProductDTO,
    SizeOptionDTO,
    US_SIZES,
    parse_size_stock,
    resolve_stock_status,
)


class CategoryStatDTO(BaseModel):
    name: str
    value: float
    value_display: str
    percent: int
    color: str


class StatusTabDTO(BaseModel):
    label: str
    count: int


CHART_COLORS = ["#111111", "#C8EE44", "#E2F88E", "#94A3B8", "#475569"]
ORDER_STATUSES = ["All", "Pending", "Processing", "Shipped", "Completed", "Cancelled"]


class InventoryState(AuthState):
    products: list[ProductDTO] = []
    order_logs: list[OrderLogDTO] = []
    show_archived: bool = False
    is_polling: bool = False
    admin_search: str = ""
    active_nav: str = "dashboard"
    selected_category_filter: str = "All"
    selected_order_status: str = "All"

    modal_open: bool = False
    editing_product_id: Optional[int] = None
    form_name: str = ""
    form_brand: str = "Nike"
    form_category: str = "Lifestyle"
    form_colorway: str = ""
    form_image_url: str = ""
    form_description: str = ""
    form_price: str = ""
    form_stock_tag: str = "auto"

    form_us7: str = "0"
    form_us8: str = "0"
    form_us9: str = "0"
    form_us10: str = "0"
    form_us11: str = "0"
    form_us12: str = "0"

    def set_admin_search(self, val: str) -> None:
        self.admin_search = val

    def set_active_nav(self, nav: str) -> None:
        self.active_nav = nav

    def set_selected_category_filter(self, val: str) -> None:
        self.selected_category_filter = val

    def set_selected_order_status(self, val: str) -> None:
        self.selected_order_status = val

    def clear_form_image(self) -> None:
        self.form_image_url = ""

    async def handle_image_upload(self, files: list[rx.UploadFile]):
        if not files:
            return
        file = files[0]
        upload_data = await file.read()
        ext = Path(file.filename or "sneaker.png").suffix.lower() or ".png"
        unique_name = f"sneaker_{uuid.uuid4().hex[:12]}{ext}"

        upload_dir = rx.get_upload_dir()
        upload_dir.mkdir(parents=True, exist_ok=True)
        outfile = upload_dir / unique_name
        outfile.write_bytes(upload_data)

        self.form_image_url = f"http://localhost:8000/_upload/{unique_name}"
        return rx.toast.success("Sneaker photo uploaded.")

    @rx.var
    def is_editing(self) -> bool:
        return self.editing_product_id is not None

    @rx.var
    def visible_products(self) -> list[ProductDTO]:
        base = self.products if self.show_archived else [p for p in self.products if not p.is_archived]
        if self.selected_category_filter != "All":
            base = [p for p in base if p.category.lower() == self.selected_category_filter.lower()]
        q = self.admin_search.strip().lower()
        if not q:
            return base
        return [
            p
            for p in base
            if q in p.name.lower() or q in p.brand.lower() or q in p.category.lower() or q in p.colorway.lower()
        ]

    @rx.var
    def total_active_skus(self) -> int:
        return sum(1 for p in self.products if not p.is_archived)

    @rx.var
    def available_stock_total(self) -> int:
        return sum(p.stock_quantity for p in self.products if not p.is_archived)

    @rx.var
    def pending_orders_count(self) -> int:
        return sum(1 for o in self.order_logs if o.status == "Pending")

    @rx.var
    def restock_needed_products(self) -> list[ProductDTO]:
        return [
            p
            for p in self.products
            if not p.is_archived and p.effective_status in ("Low Stock", "Out of Stock")
        ][:6]

    @rx.var
    def recent_five_orders(self) -> list[OrderLogDTO]:
        return self.order_logs[:5]

    @rx.var
    def order_status_tabs(self) -> list[StatusTabDTO]:
        tabs: list[StatusTabDTO] = []
        for status in ORDER_STATUSES:
            if status == "All":
                cnt = len(self.order_logs)
            else:
                cnt = sum(1 for o in self.order_logs if o.status == status)
            tabs.append(StatusTabDTO(label=status, count=cnt))
        return tabs

    @rx.var
    def filtered_orders(self) -> list[OrderLogDTO]:
        items = self.order_logs
        if self.selected_order_status != "All":
            items = [o for o in items if o.status == self.selected_order_status]
        q = self.admin_search.strip().lower()
        if not q:
            return items
        return [
            o
            for o in items
            if q in o.username.lower() or q in o.summary.lower() or q in str(o.id)
        ]

    @rx.var
    def total_revenue_display(self) -> str:
        total = sum(o.total_amount for o in self.order_logs if o.status != "Cancelled")
        return f"₱{total:,.2f}"

    @rx.var
    def total_inventory_value_display(self) -> str:
        total = sum(p.price * p.stock_quantity for p in self.products if not p.is_archived)
        return f"₱{total:,.2f}"

    @rx.var
    def category_stats(self) -> list[CategoryStatDTO]:
        totals: dict[str, float] = {}
        for p in self.products:
            if not p.is_archived:
                val = p.price * p.stock_quantity
                totals[p.category] = totals.get(p.category, 0.0) + val
        grand = sum(totals.values()) or 1.0
        sorted_cats = sorted(totals.items(), key=lambda x: x[1], reverse=True)[:5]
        return [
            CategoryStatDTO(
                name=cat,
                value=round(val, 2),
                value_display=f"₱{val:,.2f}",
                percent=int(round((val / grand) * 100)),
                color=CHART_COLORS[idx % len(CHART_COLORS)],
            )
            for idx, (cat, val) in enumerate(sorted_cats)
        ]

    @rx.var
    def category_chart_data(self) -> list[dict[str, Any]]:
        return [
            {"name": c.name, "value": c.value, "fill": c.color}
            for c in self.category_stats
        ]

    @rx.var
    def order_chart_data(self) -> list[dict[str, Any]]:
        active_orders = [o for o in self.order_logs if o.status != "Cancelled"]
        recent = list(reversed(active_orders[:10]))
        return [
            {"name": f"#{o.id}", "amount": o.total_amount}
            for o in recent
        ]

    def export_orders_csv(self):
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Order ID", "Customer", "Sneakers & Sizes", "Items", "Total (PHP)", "Status", "Timestamp"])
        for o in self.filtered_orders:
            writer.writerow([f"#{o.id}", o.username, o.summary, o.item_count, f"{o.total_amount:.2f}", o.status, o.created_at])
        return rx.download(
            data=output.getvalue(),
            filename="kickvault_orders.csv",
        )

    def _fetch_admin_data(self) -> None:
        with rx.session() as session:
            db_products = session.exec(
                select(Product).order_by(Product.id.asc())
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
            self.products = dtos

            db_orders = session.exec(
                select(Order).order_by(Order.created_at.desc()).limit(50)
            ).all()
            logs: list[OrderLogDTO] = []
            for order in db_orders:
                items = session.exec(
                    select(OrderItem).where(OrderItem.order_id == order.id)
                ).all()
                summary = ", ".join(
                    f"{i.product_name} [{getattr(i, 'size', 'US 9')}] x{i.quantity}"
                    for i in items
                )
                logs.append(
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
            self.order_logs = logs

    def load_admin_dashboard(self):
        if not self.is_authenticated:
            return rx.redirect("/login")
        if self.current_role != "admin":
            return rx.redirect("/")
        self._fetch_admin_data()
        if not self.is_polling:
            return InventoryState.poll_admin_updates

    @rx.event(background=True)
    async def poll_admin_updates(self):
        async with self:
            if self.is_polling:
                return
            self.is_polling = True

        try:
            while True:
                await asyncio.sleep(2.5)
                async with self:
                    if not self.is_authenticated or self.current_role != "admin":
                        self.is_polling = False
                        break
                    self._fetch_admin_data()
        except Exception:
            async with self:
                self.is_polling = False

    def manual_refresh(self):
        self._fetch_admin_data()
        return rx.toast.info("Synced with PostgreSQL.")

    def update_order_status(self, order_id: int, new_status: str):
        with rx.session() as session:
            order = session.exec(
                select(Order).where(Order.id == order_id).with_for_update()
            ).first()
            if not order:
                return rx.toast.error("Order not found.")

            old_status = order.status
            if old_status == new_status:
                return

            items = session.exec(
                select(OrderItem).where(OrderItem.order_id == order.id)
            ).all()
            product_ids = list({item.product_id for item in items})

            if product_ids:
                locked_products = session.exec(
                    select(Product)
                    .where(Product.id.in_(product_ids))
                    .with_for_update()
                ).all()
                product_map = {p.id: p for p in locked_products}
            else:
                product_map = {}

            if old_status != "Cancelled" and new_status == "Cancelled":
                for item in items:
                    prod = product_map.get(item.product_id)
                    if prod:
                        smap = parse_size_stock(prod.size_stock_json, prod.stock_quantity)
                        sz = item.size if item.size in smap else "US 9"
                        smap[sz] += item.quantity
                        prod.size_stock_json = json.dumps(smap)
                        prod.stock_quantity = sum(smap.values())
                        prod.updated_at = datetime.now(timezone.utc)
                        session.add(prod)
                toast_msg = f"Order #{order.id} cancelled — per-size stock restored."

            elif old_status == "Cancelled" and new_status != "Cancelled":
                temp_maps = {
                    pid: parse_size_stock(p.size_stock_json, p.stock_quantity)
                    for pid, p in product_map.items()
                }
                for item in items:
                    smap = temp_maps.get(item.product_id)
                    sz = item.size if smap and item.size in smap else "US 9"
                    if not smap or smap.get(sz, 0) < item.quantity:
                        session.rollback()
                        return rx.toast.error(
                            f"Cannot reopen Order #{order.id}: insufficient {sz} stock for '{item.product_name}'."
                        )
                    smap[sz] -= item.quantity

                for pid, smap in temp_maps.items():
                    prod = product_map[pid]
                    prod.size_stock_json = json.dumps(smap)
                    prod.stock_quantity = sum(smap.values())
                    prod.updated_at = datetime.now(timezone.utc)
                    session.add(prod)
                toast_msg = f"Order #{order.id} reopened as {new_status} — stock deducted."
            else:
                toast_msg = f"Order #{order.id} marked as {new_status}."

            order.status = new_status
            session.add(order)
            session.commit()

        self._fetch_admin_data()
        return rx.toast.success(toast_msg)

    def toggle_show_archived(self, checked: bool) -> None:
        self.show_archived = checked

    def set_modal_open(self, val: bool) -> None:
        self.modal_open = val

    def open_add_modal(self) -> None:
        self.editing_product_id = None
        self.form_name = ""
        self.form_brand = "Nike"
        self.form_category = "Lifestyle"
        self.form_colorway = ""
        self.form_image_url = ""
        self.form_description = ""
        self.form_price = ""
        self.form_stock_tag = "auto"
        self.form_us7 = "0"
        self.form_us8 = "0"
        self.form_us9 = "0"
        self.form_us10 = "0"
        self.form_us11 = "0"
        self.form_us12 = "0"
        self.modal_open = True

    def open_edit_modal(self, product_id: int) -> None:
        target = next((p for p in self.products if p.id == product_id), None)
        if not target:
            return
        self.editing_product_id = target.id
        self.form_name = target.name
        self.form_brand = target.brand
        self.form_category = target.category
        self.form_colorway = target.colorway
        self.form_image_url = target.image_url
        self.form_description = target.description
        self.form_price = str(target.price)
        self.form_stock_tag = target.stock_tag
        smap = {s.size: str(s.qty) for s in target.sizes}
        self.form_us7 = smap.get("US 7", "0")
        self.form_us8 = smap.get("US 8", "0")
        self.form_us9 = smap.get("US 9", "0")
        self.form_us10 = smap.get("US 10", "0")
        self.form_us11 = smap.get("US 11", "0")
        self.form_us12 = smap.get("US 12", "0")
        self.modal_open = True

    def close_modal(self) -> None:
        self.modal_open = False

    def set_form_name(self, val: str) -> None:
        self.form_name = val

    def set_form_brand(self, val: str) -> None:
        self.form_brand = val

    def set_form_category(self, val: str) -> None:
        self.form_category = val

    def set_form_colorway(self, val: str) -> None:
        self.form_colorway = val

    def set_form_image_url(self, val: str) -> None:
        self.form_image_url = val

    def set_form_description(self, val: str) -> None:
        self.form_description = val

    def set_form_price(self, val: str) -> None:
        self.form_price = val

    def set_form_stock_tag(self, val: str) -> None:
        self.form_stock_tag = val

    def set_form_us7(self, val: str) -> None:
        self.form_us7 = val

    def set_form_us8(self, val: str) -> None:
        self.form_us8 = val

    def set_form_us9(self, val: str) -> None:
        self.form_us9 = val

    def set_form_us10(self, val: str) -> None:
        self.form_us10 = val

    def set_form_us11(self, val: str) -> None:
        self.form_us11 = val

    def set_form_us12(self, val: str) -> None:
        self.form_us12 = val

    def save_product(self):
        name = self.form_name.strip()
        brand = self.form_brand.strip() or "Nike"
        category = self.form_category.strip() or "Lifestyle"
        colorway = self.form_colorway.strip()
        image_url = self.form_image_url.strip()
        description = self.form_description.strip()

        if not name:
            return rx.toast.error("Sneaker name is required.")

        try:
            price = round(float(self.form_price), 2)
            size_map = {
                "US 7": int(self.form_us7 or 0),
                "US 8": int(self.form_us8 or 0),
                "US 9": int(self.form_us9 or 0),
                "US 10": int(self.form_us10 or 0),
                "US 11": int(self.form_us11 or 0),
                "US 12": int(self.form_us12 or 0),
            }
            if price < 0 or any(v < 0 for v in size_map.values()):
                raise ValueError
        except ValueError:
            return rx.toast.error("Price and size quantities must be valid non-negative numbers.")

        total_stock = sum(size_map.values())
        size_json = json.dumps(size_map)

        with rx.session() as session:
            if self.editing_product_id is None:
                product = Product(
                    name=name,
                    brand=brand,
                    category=category,
                    colorway=colorway,
                    image_url=image_url,
                    description=description,
                    price=price,
                    stock_quantity=total_stock,
                    size_stock_json=size_json,
                    stock_tag=self.form_stock_tag,
                )
                session.add(product)
                msg = f"Added '{name}' ({total_stock} pairs)."
            else:
                product = session.get(Product, self.editing_product_id)
                if not product:
                    return rx.toast.error("Sneaker not found.")
                product.name = name
                product.brand = brand
                product.category = category
                product.colorway = colorway
                product.image_url = image_url
                product.description = description
                product.price = price
                product.stock_quantity = total_stock
                product.size_stock_json = size_json
                product.stock_tag = self.form_stock_tag
                product.updated_at = datetime.now(timezone.utc)
                session.add(product)
                msg = f"Updated '{name}'."
            session.commit()

        self.modal_open = False
        self._fetch_admin_data()
        return rx.toast.success(msg)

    def update_stock_tag(self, product_id: int, new_tag: str):
        with rx.session() as session:
            product = session.get(Product, product_id)
            if not product:
                return rx.toast.error("Product not found.")
            product.stock_tag = new_tag
            product.updated_at = datetime.now(timezone.utc)
            session.add(product)
            session.commit()

        self._fetch_admin_data()
        return rx.toast.success(f"Tag updated to '{new_tag}'.")

    def toggle_archive_product(self, product_id: int):
        with rx.session() as session:
            product = session.get(Product, product_id)
            if not product:
                return rx.toast.error("Product not found.")
            product.is_archived = not product.is_archived
            product.updated_at = datetime.now(timezone.utc)
            action = "archived" if product.is_archived else "restored"
            name = product.name
            session.add(product)
            session.commit()

        self._fetch_admin_data()
        return rx.toast.info(f"'{name}' {action}.")


