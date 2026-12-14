"""Integration tests. Supply a dedicated, migrated PostgreSQL test database."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
import reflex as rx
from sqlmodel import select

from inventory_app.models import Order, Product, User
from inventory_app.security import hash_password
from inventory_app.services import inventory
from inventory_app.services.accounts import authenticate, credential_stamp
from inventory_app.state.schemas import US_SIZES, parse_size_stock, resolve_stock_status


@pytest.fixture(scope="module")
def actors():
    with rx.session() as session:
        result = []
        for role in ("admin", "user", "user"):
            user = User(username=f"test-{uuid4().hex}", password_hash=hash_password("Integration passphrase!"), role=role)
            session.add(user)
            session.flush()
            result.append(inventory.Identity(
                user.id, user.username, user.role, credential_stamp(user),
                datetime.now(timezone.utc) + timedelta(hours=1),
            ))
        session.commit()
        return result


def add_product(admin, *, quantity=2, price="125.10"):
    fields = inventory.ProductInput(
        uuid4().hex, "Nike", "Running", "", "", "", price, "auto",
        {size: str(quantity if size == "US 9" else 0) for size in US_SIZES},
    )
    inventory.save_product(admin, fields, None, None)
    with rx.session() as session:
        pid = session.exec(select(Product.id).where(Product.name == fields.name)).one()
    return pid, fields


def test_size_stock_and_thresholds():
    assert parse_size_stock("{}", 7)["US 9"] == 7
    assert parse_size_stock('{"US 8": -1, "US 9": 2}')["US 8"] == 0
    assert resolve_stock_status(0, "overstock") == "Out of Stock"
    assert resolve_stock_status(5, "auto") == "Low Stock"
    assert resolve_stock_status(50, "auto") == "Overstock"


def test_sign_in_and_rate_limit(actors):
    admin, _, _ = actors
    source = uuid4().hex
    assert authenticate(admin.username, "wrong", source) is None
    assert authenticate(admin.username, "Integration passphrase!", source).role == "admin"
    for _ in range(10):
        assert authenticate(admin.username, "wrong", source) is None
    assert authenticate(admin.username, "Integration passphrase!", source) is None


def test_concurrent_checkout_and_replay(actors):
    admin, shopper_a, shopper_b = actors
    pid, _ = add_product(admin, quantity=1)
    bag = {f"{pid}|US 9": 1}
    prices = {pid: 125.10}

    def place(identity):
        try:
            return inventory.checkout(identity, bag, str(identity.user_id) + "-" + str(pid), prices)
        except inventory.InventoryError:
            return None

    with ThreadPoolExecutor(max_workers=2) as executor:
        receipts = list(executor.map(place, [shopper_a, shopper_b]))
    assert sum(receipt is not None for receipt in receipts) == 1
    winner = shopper_a if receipts[0] else shopper_b
    receipt = next(receipt for receipt in receipts if receipt)
    assert place(winner) == receipt
    dto, _ = inventory.read_product(admin, pid)
    assert dto.stock_quantity == 0
    assert any(order.id == receipt.order_id for order in inventory.read_snapshot(winner).orders)
    loser = shopper_b if winner == shopper_a else shopper_a
    assert all(order.id != receipt.order_id for order in inventory.read_snapshot(loser).orders)


def test_atomic_failure_and_stale_edit(actors):
    admin, shopper, _ = actors
    pid, fields = add_product(admin)
    _, version = inventory.read_product(admin, pid)
    other, _ = add_product(admin, quantity=0)
    with pytest.raises(inventory.InventoryError, match="remain"):
        inventory.checkout(shopper, {f"{pid}|US 9": 1, f"{other}|US 9": 1}, uuid4().hex, {pid: 125.1, other: 125.1})
    dto, _ = inventory.read_product(admin, pid)
    assert dto.stock_quantity == 2
    with pytest.raises(inventory.InventoryError, match="price changed"):
        inventory.checkout(shopper, {f"{pid}|US 9": 1}, uuid4().hex, {pid: 100})
    inventory.checkout(shopper, {f"{pid}|US 9": 1}, uuid4().hex, {pid: 125.1})
    with pytest.raises(inventory.InventoryError, match="changed while"):
        inventory.save_product(admin, fields, pid, version)
    with pytest.raises(inventory.SessionExpired):
        inventory.update_product(shopper, pid, archived=True)
    with pytest.raises(inventory.SessionExpired):
        inventory.checkout(admin, {f"{pid}|US 9": 1}, uuid4().hex, {pid: 125.1})


def test_cancellation_restore_and_reopen(actors):
    admin, shopper, _ = actors
    pid, _ = add_product(admin, quantity=3)
    receipt = inventory.checkout(shopper, {f"{pid}|US 9": 2}, uuid4().hex, {pid: 125.1})
    assert str(receipt.total) == "250.20"
    inventory.update_order(admin, receipt.order_id, "Cancelled")
    inventory.update_order(admin, receipt.order_id, "Cancelled")
    assert inventory.read_product(admin, pid)[0].stock_quantity == 3
    inventory.update_product(admin, pid, archived=True)
    inventory.update_product(admin, pid, archived=True)
    with pytest.raises(inventory.InventoryError, match="Cannot reopen"):
        inventory.update_order(admin, receipt.order_id, "Pending")
    assert all(product.id != pid for product in inventory.read_snapshot(shopper).products)
    inventory.update_product(admin, pid, archived=False)
    inventory.update_order(admin, receipt.order_id, "Completed")
    assert inventory.read_product(admin, pid)[0].stock_quantity == 1
    with rx.session() as session:
        assert session.get(Order, receipt.order_id).status == "Completed"


def test_customer_registration_and_public_snapshot(actors):
    from inventory_app.services.accounts import register_customer

    username = f"member-{uuid4().hex}"
    source = uuid4().hex
    customer = register_customer(username, "New customer passphrase", source)
    assert customer.role == "user"
    assert register_customer(username, "Another valid passphrase", source) is None
    assert authenticate(username, "New customer passphrase", source).user_id == customer.user_id

    admin, _, _ = actors
    product_id, _ = add_product(admin)
    inventory.update_product(admin, product_id, archived=True)
    snapshot = inventory.read_snapshot(None)
    assert all(product.id != product_id for product in snapshot.products)
    assert snapshot.orders == []
