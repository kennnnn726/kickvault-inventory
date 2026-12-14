from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Column, DateTime, Index
from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True, nullable=False)
    password_hash: str = Field(nullable=False)
    role: str = Field(default="user", nullable=False)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class Product(SQLModel, table=True):
    __tablename__ = "products"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, nullable=False)
    brand: str = Field(default="Nike", nullable=False)
    category: str = Field(default="Lifestyle", nullable=False)
    colorway: str = Field(default="", nullable=False)
    image_url: str = Field(default="", nullable=False)
    description: str = Field(default="", nullable=False)
    price: float = Field(default=0.0, nullable=False)
    stock_quantity: int = Field(default=0, nullable=False)
    size_stock_json: str = Field(default="{}", nullable=False)
    stock_tag: str = Field(default="auto", nullable=False)
    is_archived: bool = Field(default=False, nullable=False)
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class Order(SQLModel, table=True):
    __tablename__ = "orders"
    __table_args__ = (Index("ix_orders_user_created", "user_id", "created_at"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", nullable=False)
    username: str = Field(nullable=False)
    total_amount: float = Field(default=0.0, nullable=False)
    item_count: int = Field(default=0, nullable=False)
    status: str = Field(default="Pending", nullable=False)
    payment_method: str = Field(default="Cash on Delivery", nullable=False)
    checkout_key: str | None = Field(default=None, unique=True, index=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="orders.id", nullable=False, index=True)
    product_id: int = Field(foreign_key="products.id", nullable=False)
    product_name: str = Field(nullable=False)
    size: str = Field(default="US 9", nullable=False)
    quantity: int = Field(nullable=False)
    unit_price: float = Field(nullable=False)


class LoginLimit(SQLModel, table=True):
    __tablename__ = "login_limits"

    source_key: str = Field(primary_key=True)
    window_started: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))
    attempts: int = Field(nullable=False)
