import asyncio
import csv
import io
import logging
from datetime import datetime
from typing import Any

import reflex as rx
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from inventory_app.services import inventory
from inventory_app.services.photos import MAX_UPLOAD_BYTES, persist_photo
from inventory_app.services.changes import changes
from inventory_app.state.live_state import LiveState
from inventory_app.state.schemas import OrderLogDTO, ProductDTO, US_SIZES

logger = logging.getLogger(__name__)


def _csv_text(value: str) -> str:
    if value.lstrip(" ").startswith(("=", "+", "-", "@", "\t", "\r", "\n")):
        return "'" + value
    return value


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


class InventoryState(LiveState):
    products: list[ProductDTO] = []
    order_logs: list[OrderLogDTO] = []
    show_archived: bool = False
    _stock_edit_version: datetime | None = None
    _revenue: float = 0.0
    _status_counts: dict[str, int] = {}
    admin_search: str = ""
    active_nav: str = "dashboard"
    selected_category_filter: str = "All"
    selected_order_status: str = "All"

    modal_open: bool = False
    _editing_product_id: int | None = None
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

    @rx.var(cache=True)
    def is_editing(self) -> bool:
        return self._editing_product_id is not None

    @rx.var(cache=True)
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

    @rx.var(cache=True)
    def total_active_skus(self) -> int:
        return sum(1 for p in self.products if not p.is_archived)

    @rx.var(cache=True)
    def available_stock_total(self) -> int:
        return sum(p.stock_quantity for p in self.products if not p.is_archived)

    @rx.var(cache=True)
    def pending_orders_count(self) -> int:
        return self._status_counts.get("Pending", 0)

    @rx.var(cache=True)
    def restock_needed_products(self) -> list[ProductDTO]:
        return [
            p
            for p in self.products
            if not p.is_archived and p.effective_status in ("Low Stock", "Out of Stock")
        ][:6]

    @rx.var(cache=True)
    def recent_five_orders(self) -> list[OrderLogDTO]:
        return self.order_logs[:5]

    @rx.var(cache=True)
    def order_status_tabs(self) -> list[StatusTabDTO]:
        tabs: list[StatusTabDTO] = []
        for status in ("All", *inventory.ORDER_STATUSES):
            if status == "All":
                cnt = sum(self._status_counts.values())
            else:
                cnt = self._status_counts.get(status, 0)
            tabs.append(StatusTabDTO(label=status, count=cnt))
        return tabs

    @rx.var(cache=True)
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

    @rx.var(cache=True)
    def total_revenue_display(self) -> str:
        return f"₱{self._revenue:,.2f}"

    @rx.var(cache=True)
    def total_inventory_value_display(self) -> str:
        total = sum(p.price * p.stock_quantity for p in self.products if not p.is_archived)
        return f"₱{total:,.2f}"

    @rx.var(cache=True)
    def category_stats(self) -> list[CategoryStatDTO]:
        totals: dict[str, float] = {}
        for p in self.products:
            if not p.is_archived and p.stock_quantity and p.price:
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

    @rx.var(cache=True)
    def category_chart_data(self) -> list[dict[str, Any]]:
        return [
            {"name": c.name, "value": c.value, "fill": c.color}
            for c in self.category_stats
        ]

    @rx.var(cache=True)
    def order_chart_data(self) -> list[dict[str, Any]]:
        active_orders = [o for o in self.order_logs if o.status != "Cancelled"]
        recent = list(reversed(active_orders[:10]))
        return [
            {"name": f"#{o.id}", "amount": o.total_amount}
            for o in recent
        ]

    async def export_orders_csv(self):
        if not self._authorized("admin"):
            return self._home()
        try:
            snapshot = await asyncio.to_thread(inventory.read_snapshot, self._identity)
        except inventory.SessionExpired:
            return await self._expire_session()
        except SQLAlchemyError:
            logger.exception("order_export_failed")
            return rx.toast.error("Orders are temporarily unavailable.")
        self._apply_snapshot(snapshot)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Order ID", "Customer", "Sneakers & Sizes", "Items", "Total (PHP)", "Status", "Timestamp"])
        for o in self.filtered_orders:
            writer.writerow([f"#{o.id}", _csv_text(o.username), _csv_text(o.summary), o.item_count, f"{o.total_amount:.2f}", o.status, o.created_at])
        return rx.download(
            data=output.getvalue(),
            filename="kickvault_orders.csv",
        )


    def _apply_snapshot(self, snapshot: inventory.Snapshot) -> None:
        if self.products != snapshot.products:
            self.products = snapshot.products
        if self.order_logs != snapshot.orders:
            self.order_logs = snapshot.orders
        if self._revenue != snapshot.revenue:
            self._revenue = snapshot.revenue
        if self._status_counts != snapshot.status_counts:
            self._status_counts = snapshot.status_counts or {}

    def load_admin_dashboard(self):
        if not self._authorized("admin"):
            return self._home()
        return LiveState.stream_updates

    def manual_refresh(self):
        if not self._authorized("admin"):
            return self._home()
        changes.publish()
        return [LiveState.stream_updates, rx.toast.info("Refreshing inventory and orders…")]

    async def update_order_status(self, order_id: int, new_status: str):
        if not self._authorized("admin"):
            return self._home()
        message, error = await self._transaction(inventory.update_order, order_id, new_status)
        return error or rx.toast.success(message)

    def toggle_show_archived(self, checked: bool) -> None:
        self.show_archived = checked

    def set_modal_open(self, val: bool) -> None:
        self.modal_open = val

    def open_add_modal(self) -> None:
        if not self._authorized("admin"):
            return
        self._editing_product_id = None
        self._stock_edit_version = None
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

    async def open_edit_modal(self, product_id: int):
        if not self._authorized("admin"):
            return self._home()
        try:
            target, self._stock_edit_version = await asyncio.to_thread(
                inventory.read_product, self._identity, product_id
            )
        except inventory.SessionExpired:
            return await self._expire_session()
        except inventory.InventoryError as error:
            return rx.toast.error(str(error))
        except SQLAlchemyError:
            logger.exception("product_edit_load_failed")
            return rx.toast.error("Inventory is temporarily unavailable.")
        self._editing_product_id = target.id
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

    def clear_form_image(self):
        if self._authorized("admin"):
            self.form_image_url = ""

    async def handle_image_upload(self, files: list[rx.UploadFile]):
        if not self._authorized("admin"):
            return self._home()
        if not self.modal_open or not files:
            return
        try:
            await asyncio.to_thread(inventory.authorize_admin, self._identity)
            image = await files[0].read(MAX_UPLOAD_BYTES + 1)
            self.form_image_url = await asyncio.to_thread(persist_photo, image)
        except inventory.SessionExpired:
            return await self._expire_session()
        except ValueError as error:
            return rx.toast.error(str(error))
        except (OSError, SQLAlchemyError):
            logger.exception("image_upload_failed")
            return rx.toast.error("Image upload is temporarily unavailable.")
        return rx.toast.success("Sneaker photo uploaded.")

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


    async def save_product(self):
        if not self._authorized("admin"):
            return self._home()
        fields = inventory.ProductInput(
            self.form_name, self.form_brand, self.form_category, self.form_colorway,
            self.form_image_url, self.form_description, self.form_price, self.form_stock_tag,
            {size: getattr(self, "form_us" + size.split()[1]) for size in US_SIZES},
        )
        message, error = await self._transaction(
            inventory.save_product, fields, self._editing_product_id, self._stock_edit_version
        )
        if error:
            return error
        self.modal_open = False
        return rx.toast.success(message)

    async def update_stock_tag(self, product_id: int, new_tag: str):
        if not self._authorized("admin"):
            return self._home()
        message, error = await self._transaction(inventory.update_product, product_id, tag=new_tag)
        return error or rx.toast.success(message)

    async def set_product_archived(self, product_id: int, archived: bool):
        if not self._authorized("admin"):
            return self._home()
        message, error = await self._transaction(inventory.update_product, product_id, archived=archived)
        return error or rx.toast.info(message)
