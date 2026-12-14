"""End-to-end checks against a running KickVault stack and dedicated test database."""
import io
import os
import re
from uuid import uuid4

import pytest
from PIL import Image
import reflex as rx
from playwright.sync_api import expect, sync_playwright
from sqlmodel import select

from inventory_app.models import User
from inventory_app.security import hash_password

BASE_URL = os.environ.get("KICKVAULT_TEST_URL")
pytestmark = pytest.mark.skipif(not BASE_URL, reason="Set KICKVAULT_TEST_URL for browser tests.")
PASSWORD = "Test-only inventory passphrase!"


@pytest.fixture
def accounts():
    names = [f"e2e-{role}-{uuid4().hex[:8]}" for role in ("admin", "user")]
    with rx.session() as session:
        for role, username in zip(("admin", "user"), names, strict=True):
            session.add(User(username=username, password_hash=hash_password(PASSWORD), role=role))
        session.commit()
    return names


def sign_in(page, username, path):
    page.goto(f"{BASE_URL}/login")
    page.get_by_placeholder("Enter username").fill(username)
    page.locator('input[name="password"]').fill(PASSWORD)
    page.get_by_role("button", name="Sign In").click()
    expect(page).to_have_url(re.compile(f"{re.escape(BASE_URL)}/{path}/?$"), timeout=15000)


def assert_fits(page):
    metrics = page.evaluate("""() => {
        const width = innerWidth;
        const scrollWidth = document.documentElement.scrollWidth;
        if (scrollWidth <= width + 1) return null;
        const overflowing = [...document.querySelectorAll("body *")]
            .filter(el => el.getBoundingClientRect().right > width + 1)
            .slice(0, 15)
            .map(el => [el.tagName, el.className, Math.round(el.getBoundingClientRect().right),
                el.textContent.slice(0, 60)]);
        return {width, scrollWidth, overflowing};
    }""")
    assert metrics is None, metrics


def test_live_inventory_checkout_and_responsive_layout(accounts):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.environ.get("CHROMIUM_PATH"),
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        admin = browser.new_page(viewport={"width": 1280, "height": 900})
        shopper = browser.new_page(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
        )
        anonymous = browser.new_page()
        anonymous.goto(f"{BASE_URL}/admin")
        expect(anonymous.get_by_role("heading", name="Sign In")).to_be_visible()
        expect(anonymous.get_by_text("Order Revenue Trend")).to_have_count(0)
        anonymous.goto(BASE_URL)
        expect(anonymous.get_by_text("KICKVAULT PH", exact=True)).to_be_visible()
        sign_in(admin, accounts[0], "admin")
        sign_in(shopper, accounts[1], "")
        shopper.goto(f"{BASE_URL}/admin")
        expect(shopper).to_have_url(f"{BASE_URL}/")
        admin.goto(BASE_URL)
        expect(admin).to_have_url(re.compile(r"/admin/?$"))

        def nav(label):
            admin.get_by_text(label, exact=True).filter(visible=True).first.click()

        admin.set_viewport_size({"width": 390, "height": 844})
        nav("Sneakers")
        admin.get_by_role("button", name="Add Sneaker").click()
        modal = admin.get_by_role("dialog")
        modal.get_by_role("button", name="Back", exact=True).click()
        expect(modal).to_be_hidden()
        admin.get_by_role("button", name="Add Sneaker").click()
        name = f"Live Runner {uuid4().hex[:8]}"
        modal.get_by_placeholder("e.g., Air Jordan 1 Retro High OG").fill(name)
        modal.get_by_placeholder("8995.00").fill("125.10")
        sample = io.BytesIO()
        Image.new("RGB", (24, 24), "green").save(sample, "PNG")
        modal.locator('input[type="file"]').set_input_files(
            {"name": "sneaker.png", "mimeType": "image/png", "buffer": sample.getvalue()}
        )
        image = modal.locator('img[src*="/_upload/sneaker_"]')
        expect(image).to_be_visible()
        assert image.evaluate("(img) => img.complete && img.naturalWidth > 0")
        expect(image).to_have_css("height", "64px")
        expect(image).to_have_css("object-fit", "contain")
        modal.locator('input[type="number"]').nth(3).fill("3")
        modal.get_by_role("button", name="Save Sneaker").click()
        admin.set_viewport_size({"width": 1280, "height": 900})
        row = admin.get_by_role("row").filter(has_text=name)
        expect(row.get_by_text("Low Stock", exact=True)).to_be_visible(timeout=5000)
        expect(shopper.get_by_text(name, exact=True)).to_be_visible(timeout=5000)
        assert_fits(shopper)

        row.get_by_role("button", name="Edit", exact=True).click()
        modal.get_by_placeholder("8995.00").fill("129.10")
        modal.get_by_role("button", name="Save Sneaker").click()
        expect(row.get_by_text("₱129.10")).to_be_visible()
        expect(shopper.get_by_text("₱129.10", exact=True)).to_be_visible()

        categories = shopper.get_by_role("group", name="Sneaker categories")
        expect(shopper.get_by_role("combobox", name="Category")).to_have_count(0)
        categories.get_by_role("button", name="Basketball").click()
        expect(shopper.get_by_role("heading", name="Basketball")).to_be_visible()
        expect(shopper.get_by_role("button", name=name, exact=True)).to_have_count(0)
        featured = categories.get_by_role("button", name="New & Featured")
        featured.press("Enter")
        expect(featured).to_have_attribute("aria-pressed", "true")

        product = shopper.get_by_role("button", name=name, exact=True)
        photo = shopper.get_by_role("img", name=name, exact=True)
        expect(photo).to_have_css("object-fit", "contain")
        assert photo.bounding_box()["height"] <= 224
        shopper.emulate_media(reduced_motion="reduce")
        product.focus()
        product.press("Enter")
        detail = shopper.locator(".kv-detail-view")
        expect(detail.get_by_role("heading", name=name)).to_be_visible()
        expect(detail).to_have_css("animation-name", "none")
        detail_photo = detail.get_by_role("img", name=name, exact=True)
        assert detail_photo.bounding_box()["height"] <= 352
        size = detail.get_by_role("button", name="US 9", exact=True)
        expect(size).to_have_attribute("aria-pressed", "false")
        size.click()
        expect(size).to_have_attribute("aria-pressed", "true")
        detail.get_by_role("button", name="Add to Bag").click()
        bag = shopper.get_by_role("dialog", name="Bag")
        assert_fits(shopper)
        assert bag.get_by_role("button", name="Increase quantity").bounding_box()["height"] >= 44
        expect(bag).to_have_css("animation-name", "none")
        bag.get_by_role("button", name="Increase quantity").click()
        expect(bag.get_by_text("₱258.20", exact=True)).to_have_count(2)
        bag.get_by_role("button", name="Decrease quantity").click()
        expect(bag.get_by_text("₱129.10", exact=True)).to_have_count(2)
        nav("Dashboard")
        expect(admin.locator(".recharts-pie").first).to_be_visible()
        bag.get_by_role("button", name="GCash").click()
        bag.get_by_role("button", name="Place Order · GCash").click()
        expect(shopper.get_by_text(re.compile(r"Order #\d+ confirmed")).first).to_be_visible()
        expect(admin.get_by_text(re.compile(rf"{name} \[US 9\] x1"))).to_be_visible(timeout=5000)
        nav("Sneakers")
        expect(row.get_by_text("9: 2", exact=True)).to_be_visible(timeout=5000)

        nav("Orders")
        order = admin.get_by_role("row").filter(has_text=name)
        expect(order).to_be_visible(timeout=5000)
        expect(order.get_by_text("GCash", exact=True)).to_be_visible()
        admin.set_viewport_size({"width": 390, "height": 844})
        expect(order).to_have_css("display", "grid")
        order.get_by_role("combobox", name="Update order status").click()
        admin.get_by_role("option", name="Cancelled").click()
        nav("Sneakers")
        expect(row.get_by_text("9: 3", exact=True)).to_be_visible(timeout=5000)
        nav("Orders")
        shopper.get_by_role("button", name="My Orders").click()
        expect(shopper.get_by_role("dialog").get_by_text("Cancelled", exact=True)).to_be_visible()
        shopper.get_by_role("button", name="Close orders").click()
        expect(shopper.get_by_role("dialog", name="My Orders")).to_be_hidden()
        admin.set_viewport_size({"width": 1280, "height": 900})
        order.get_by_role("combobox").click()
        admin.get_by_role("option", name="Completed").click()

        nav("Dashboard")
        expect(admin.locator(".recharts-pie").first).to_be_visible()
        expect(admin.locator(".recharts-area").first).to_be_visible()
        for width in (320, 360, 375, 390, 430, 768, 1280):
            admin.set_viewport_size({"width": width, "height": 850})
            shopper.set_viewport_size({"width": width, "height": 850})
            assert_fits(admin)
            expect(categories.get_by_role("button", name="Classics")).to_be_visible()
            expect(shopper.get_by_role("combobox", name="Category")).to_have_count(0)
            assert_fits(shopper)
            if width <= 430:
                expect(shopper.get_by_text("KICKVAULT", exact=True)).to_have_css(
                    "white-space", "nowrap"
                )
                dashboard_grid = admin.locator(".kv-dashboard-kpis")
                expect(dashboard_grid).to_be_visible()
                assert dashboard_grid.evaluate(
                    "el => getComputedStyle(el).gridTemplateColumns.split(' ').length"
                ) == 2
                catalog_grid = shopper.locator(".kv-catalog-grid")
                assert catalog_grid.evaluate(
                    "el => getComputedStyle(el).gridTemplateColumns.split(' ').length"
                ) == (1 if width == 320 else 2)
                sizes = shopper.locator(".kv-size-filters")
                expect(sizes).to_have_css("flex-wrap", "nowrap")
            nav("Sneakers")
            expect(row).to_be_visible()
            assert_fits(admin)
            nav("Orders")
            expect(order).to_be_visible()
            assert_fits(admin)
            if width < 768:
                expect(order).to_have_css("display", "grid")
            else:
                expect(order).to_have_css("display", "table-row")
            nav("Dashboard")
        nav("Sneakers")
        row.get_by_role("button", name="Archive").click()
        expect(shopper.get_by_text(name, exact=True)).to_have_count(0, timeout=5000)
        admin.get_by_role("switch").click()
        row.get_by_role("button", name="Restore").click()
        expect(shopper.get_by_text(name, exact=True)).to_be_visible(timeout=5000)

        shopper.get_by_text("Sign Out", exact=True).click()
        expect(shopper.get_by_role("heading", name="Sign In")).to_be_visible()
        # A change made outside the app reaches the connected admin over PostgreSQL.
        with rx.session() as session:
            user = session.exec(select(User).where(User.username == accounts[0])).one()
            user.role = "user"
            session.commit()
        expect(admin.get_by_role("heading", name="Sign In")).to_be_visible(timeout=5000)
        expect(admin.get_by_text("Order Revenue Trend")).to_have_count(0)
        browser.close()
