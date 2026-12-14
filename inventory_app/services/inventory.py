"""PostgreSQL reads and transactions shared by the Reflex views."""
import json
import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import reflex as rx
from sqlalchemy import func
from sqlmodel import Session, select

from inventory_app.models import Order, OrderItem, Product
from inventory_app.services.accounts import Identity, identity_is_current
from inventory_app.services.photos import image_url_for, stored_image_url
from inventory_app.state.schemas import (
    SHOE_CATEGORIES,
    PAYMENT_METHODS,
    US_SIZES,
    OrderLogDTO,
    ProductDTO,
    SizeOptionDTO,
    parse_size_stock,
    resolve_stock_status,
)

logger = logging.getLogger(__name__)
ORDER_STATUSES = ("Pending", "Processing", "Shipped", "Completed", "Cancelled")
STOCK_TAGS = ("auto", "normal", "low_stock", "overstock")


class InventoryError(ValueError):
    """A validation or concurrency error that can be shown to the user."""


class SessionExpired(InventoryError):
    """A database account changed since sign-in."""


def money(amount: float | str | Decimal) -> Decimal:
    return Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def product_dto(product: Product) -> ProductDTO:
    sizes = parse_size_stock(product.size_stock_json, product.stock_quantity)
    total = sum(sizes.values())
    return ProductDTO(
        id=product.id,
        name=product.name,
        brand=product.brand or "Nike",
        category=product.category,
        colorway=product.colorway or "",
        image_url=image_url_for(product.image_url),
        description=product.description,
        price=product.price,
        price_display=f"₱{product.price:,.2f}",
        stock_quantity=total,
        sizes=[SizeOptionDTO(size=size, qty=qty, available=qty > 0) for size, qty in sizes.items()],
        stock_tag=product.stock_tag,
        effective_status=resolve_stock_status(total, product.stock_tag),
        is_archived=product.is_archived,
    )


@dataclass(frozen=True)
class Snapshot:
    products: list[ProductDTO]
    orders: list[OrderLogDTO]
    revenue: float = 0.0
    status_counts: dict[str, int] | None = None


def require_identity(session: Session, identity: Identity, role: str, *, lock: bool = False) -> None:
    if identity.role != role or not identity_is_current(session, identity, lock=lock):
        raise SessionExpired("Your session expired. Please sign in again.")


def authorize_admin(identity: Identity) -> None:
    with rx.session() as session:
        require_identity(session, identity, "admin")


def read_snapshot(identity: Identity | None) -> Snapshot:
    with rx.session() as session:
        # Use one consistent view of stock, orders and aggregates.
        session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
        if identity is None:
            catalog = select(Product).where(Product.is_archived.is_(False)).order_by(Product.id.desc())
            return Snapshot([product_dto(product) for product in session.exec(catalog)], [])
        require_identity(session, identity, identity.role)
        products = select(Product)
        orders = select(Order)
        admin = identity.role == "admin"
        if admin:
            products = products.order_by(Product.id)
        else:
            products = products.where(Product.is_archived.is_(False)).order_by(Product.id.desc())
            orders = orders.where(Order.user_id == identity.user_id)
        products_dto = [product_dto(product) for product in session.exec(products)]
        recent = session.exec(
            orders.order_by(Order.created_at.desc(), Order.id.desc()).limit(50 if admin else 20)
        ).all()
        summaries: dict[int, list[str]] = defaultdict(list)
        if recent:
            lines = session.exec(
                select(OrderItem)
                .where(OrderItem.order_id.in_([order.id for order in recent]))
                .order_by(OrderItem.id)
            )
            for line in lines:
                summaries[line.order_id].append(f"{line.product_name} [{line.size}] x{line.quantity}")
        logs = [
            OrderLogDTO(
                id=order.id,
                username=order.username,
                total_amount=round(order.total_amount, 2),
                total_display=f"₱{order.total_amount:,.2f}",
                item_count=order.item_count,
                summary=", ".join(summaries[order.id]) or "No items",
                status=order.status or "Pending",
                payment_method=order.payment_method,
                created_at=order.created_at.strftime("%b %d, %H:%M"),
            )
            for order in recent
        ]
        if not admin:
            return Snapshot(products_dto, logs)

        counts = {}
        revenue = Decimal(0)
        for status, count, total in session.exec(
            select(Order.status, func.count(), func.sum(Order.total_amount)).group_by(Order.status)
        ):
            counts[status] = count
            if status != "Cancelled":
                revenue += money(total or 0)
        return Snapshot(products_dto, logs, float(revenue), counts)


def _locked_products(session: Session, ids: set[int]) -> dict[int, Product]:
    return {
        product.id: product
        for product in session.exec(
            select(Product).where(Product.id.in_(ids)).order_by(Product.id).with_for_update()
        )
    }


def _write_stock(product: Product, sizes: dict[str, int]) -> None:
    product.size_stock_json = json.dumps(sizes)
    product.stock_quantity = sum(sizes.values())
    product.updated_at = datetime.now(timezone.utc)


@dataclass(frozen=True)
class ProductInput:
    name: str
    brand: str
    category: str
    colorway: str
    image_url: str
    description: str
    price: str
    stock_tag: str
    sizes: dict[str, str]


def read_product(identity: Identity, product_id: int) -> tuple[ProductDTO, datetime]:
    with rx.session() as session:
        require_identity(session, identity, "admin")
        product = session.get(Product, product_id)
        if product is None:
            raise InventoryError("Sneaker not found.")
        return product_dto(product), product.updated_at


def save_product(
    identity: Identity, fields: ProductInput, product_id: int | None, version: datetime | None
) -> str:
    name = fields.name.strip()
    if not name:
        raise InventoryError("Sneaker name is required.")
    if any(len(value) > limit for value, limit in (
        (name, 160), (fields.brand, 100), (fields.colorway, 160),
        (fields.image_url, 2048), (fields.description, 4000),
    )):
        raise InventoryError("One or more fields exceed their maximum length.")
    if fields.category not in SHOE_CATEGORIES[1:] or fields.stock_tag not in STOCK_TAGS:
        raise InventoryError("Choose a valid category and stock tag.")
    try:
        if len(fields.price) > 30 or any(len(value) > 10 for value in fields.sizes.values()):
            raise ValueError
        raw_price = Decimal(fields.price)
        if not raw_price.is_finite() or not 0 <= raw_price <= 999_999_999:
            raise ValueError
        price = money(raw_price)
        sizes = {size: int(fields.sizes[size] or 0) for size in US_SIZES}
        if any(not 0 <= quantity <= 1_000_000 for quantity in sizes.values()):
            raise ValueError
    except (InvalidOperation, ValueError):
        raise InventoryError("Enter a valid non-negative price and whole pair quantities.") from None

    try:
        image_url = stored_image_url(fields.image_url.strip())
    except ValueError:
        raise InventoryError("Enter an HTTP or HTTPS sneaker image URL or upload a photo.") from None

    with rx.session() as session:
        require_identity(session, identity, "admin", lock=True)
        if product_id is None:
            product = Product()
        else:
            product = _locked_products(session, {product_id}).get(product_id)
            if product is None:
                raise InventoryError("Sneaker not found.")
            if product.updated_at != version:
                raise InventoryError("This sneaker changed while you were editing. Reopen it to see current stock.")
        product.name = name
        product.brand = fields.brand.strip() or "Nike"
        product.category = fields.category
        product.colorway = fields.colorway.strip()
        product.image_url = image_url
        product.description = fields.description.strip()
        product.price = float(price)
        product.stock_tag = fields.stock_tag
        _write_stock(product, sizes)
        session.add(product)
        session.commit()
    return f"Updated '{name}'." if product_id is not None else f"Added '{name}' ({sum(sizes.values())} pairs)."


def update_product(identity: Identity, product_id: int, *, tag: str | None = None, archived: bool | None = None) -> str:
    if (tag is None) == (archived is None):
        raise InventoryError("Choose one inventory action.")
    if tag is not None and tag not in STOCK_TAGS:
        raise InventoryError("Choose a valid stock tag.")
    with rx.session() as session:
        require_identity(session, identity, "admin", lock=True)
        product = _locked_products(session, {product_id}).get(product_id)
        if product is None:
            raise InventoryError("Sneaker not found.")
        if archived is not None:
            action = "archived" if archived else "restored"
            message = f"'{product.name}' {action}."
            if product.is_archived == archived:
                return message
            product.is_archived = archived
        else:
            message = f"Tag updated to '{tag}'."
            if product.stock_tag == tag:
                return message
            product.stock_tag = tag
        product.updated_at = datetime.now(timezone.utc)
        session.commit()
    return message


@dataclass(frozen=True)
class CheckoutReceipt:
    order_id: int
    total: Decimal
    quantity: int


def checkout(
    identity: Identity, bag: dict[str, int], checkout_key: str, expected_prices: dict[int, float],
    payment_method: str = "Cash on Delivery",
) -> CheckoutReceipt:
    if payment_method not in PAYMENT_METHODS:
        raise InventoryError("Choose a valid payment method.")
    entries = [(int(key.split("|", 1)[0]), key.split("|", 1)[1], quantity) for key, quantity in bag.items()]
    if not entries or any(size not in US_SIZES or quantity <= 0 for _, size, quantity in entries):
        raise InventoryError("Your bag is empty or contains an invalid selection.")
    ids = {product_id for product_id, _, _ in entries}

    with rx.session() as session:
        require_identity(session, identity, "user", lock=True)
        products = _locked_products(session, ids)
        # The product locks serialize repeat submissions for the same bag.
        previous = session.exec(
            select(Order).where(Order.user_id == identity.user_id, Order.checkout_key == checkout_key)
        ).first()
        if previous:
            return CheckoutReceipt(previous.id, money(previous.total_amount), previous.item_count)
        if any(product_id not in products or products[product_id].is_archived for product_id in ids):
            raise InventoryError("One or more sneakers in your bag are no longer available.")
        sizes = {
            pid: parse_size_stock(product.size_stock_json, product.stock_quantity)
            for pid, product in products.items()
        }
        total = Decimal(0)
        for pid, size, quantity in entries:
            product = products[pid]
            if expected_prices.get(pid) != product.price:
                raise InventoryError("A price changed. Review your updated bag before checking out.")
            available = sizes[pid][size]
            if quantity > available:
                raise InventoryError(f"Only {available} pair(s) of '{product.name}' remain in {size}.")
            sizes[pid][size] -= quantity
            total += money(product.price) * quantity

        count = sum(qty for _, _, qty in entries)
        order = Order(
            user_id=identity.user_id, username=identity.username,
            total_amount=float(total), item_count=count, status="Pending", checkout_key=checkout_key, payment_method=payment_method,
        )
        session.add(order)
        session.flush()
        order_id = order.id
        for pid, size_stock in sizes.items():
            _write_stock(products[pid], size_stock)
        session.add_all([
            OrderItem(
                order_id=order_id, product_id=pid, product_name=products[pid].name,
                size=size, quantity=quantity, unit_price=products[pid].price,
            )
            for pid, size, quantity in entries
        ])
        session.commit()

    logger.info("checkout_committed order_id=%s pairs=%s", order_id, count)
    return CheckoutReceipt(order_id, total, count)


def update_order(identity: Identity, order_id: int, status: str) -> str:
    if status not in ORDER_STATUSES:
        raise InventoryError("Choose a valid order status.")
    with rx.session() as session:
        require_identity(session, identity, "admin", lock=True)
        order = session.exec(select(Order).where(Order.id == order_id).with_for_update()).first()
        if order is None:
            raise InventoryError("Order not found.")
        if order.status == status:
            return f"Order #{order_id} is already {status}."
        if "Cancelled" in (order.status, status):
            lines = session.exec(select(OrderItem).where(OrderItem.order_id == order_id)).all()
            products = _locked_products(session, {line.product_id for line in lines})
            sizes = {
                pid: parse_size_stock(product.size_stock_json, product.stock_quantity)
                for pid, product in products.items()
            }
            for line in lines:
                product = products[line.product_id]
                stock = sizes[line.product_id]
                size = line.size if line.size in stock else "US 9"
                if status == "Cancelled":
                    stock[size] += line.quantity
                elif product.is_archived or stock[size] < line.quantity:
                    raise InventoryError(f"Cannot reopen order #{order_id}: '{product.name}' lacks available {size} stock.")
                else:
                    stock[size] -= line.quantity
            for pid, stock in sizes.items():
                _write_stock(products[pid], stock)
        order.status = status
        session.commit()
    logger.info("order_status_committed order_id=%s status=%s", order_id, status)
    return f"Order #{order_id} marked as {status}."
