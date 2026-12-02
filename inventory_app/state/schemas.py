import json
from pydantic import BaseModel

US_SIZES = ["US 7", "US 8", "US 9", "US 10", "US 11", "US 12"]
SHOE_CATEGORIES = ["All", "Basketball", "Running", "Lifestyle", "Classics"]
PAYMENT_METHODS = ["Cash on Delivery", "GCash", "Maya", "Card"]
LOW_STOCK_THRESHOLD = 5
OVERSTOCK_THRESHOLD = 50


def parse_size_stock(raw_json: str, fallback_total: int = 0) -> dict[str, int]:
    try:
        data = json.loads(raw_json) if raw_json else {}
        if isinstance(data, dict) and data:
            return {sz: max(0, int(data.get(sz, 0))) for sz in US_SIZES}
    except Exception:
        pass
    base = {sz: 0 for sz in US_SIZES}
    if fallback_total > 0:
        base["US 9"] = fallback_total
    return base


def resolve_stock_status(stock_quantity: int, stock_tag: str) -> str:
    if stock_quantity <= 0:
        return "Out of Stock"
    if stock_tag == "low_stock":
        return "Low Stock"
    if stock_tag == "overstock":
        return "Overstock"
    if stock_tag == "normal":
        return "Normal"
    if stock_quantity <= LOW_STOCK_THRESHOLD:
        return "Low Stock"
    if stock_quantity >= OVERSTOCK_THRESHOLD:
        return "Overstock"
    return "Normal"


class SizeOptionDTO(BaseModel):
    size: str
    qty: int
    available: bool


class ProductDTO(BaseModel):
    id: int
    name: str
    brand: str
    category: str
    colorway: str
    image_url: str
    description: str
    price: float
    price_display: str
    stock_quantity: int
    sizes: list[SizeOptionDTO]
    stock_tag: str
    effective_status: str
    is_archived: bool


class CartItemDTO(BaseModel):
    cart_key: str
    product_id: int
    name: str
    brand: str
    size: str
    image_url: str
    price: float
    price_display: str
    quantity: int
    available_stock: int
    subtotal: float
    subtotal_display: str


class OrderLogDTO(BaseModel):
    id: int
    username: str
    total_amount: float
    total_display: str
    item_count: int
    summary: str
    status: str
    payment_method: str = "Cash on Delivery"
    created_at: str
