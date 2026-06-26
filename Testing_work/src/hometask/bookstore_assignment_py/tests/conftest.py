"""Общие тестовые данные для bookstore_assignment_py."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from bookstore.models.address import Address
from bookstore.models.book import Book, BookCategory
from bookstore.models.cart_item import CartItem
from bookstore.models.customer import Customer, CustomerTier
from bookstore.models.order import Order


FICTION_BOOK = Book(
    isbn="978-test-0001",
    title="Тестовая художественная",
    author="Автор",
    category=BookCategory.FICTION,
    base_price=Decimal("1500"),
    weight_grams=600,
    publication_year=2020,
)

FICTION_BOOK_2 = Book(
    isbn="978-test-0002",
    title="Вторая книга",
    author="Автор 2",
    category=BookCategory.FICTION,
    base_price=Decimal("1500"),
    weight_grams=600,
    publication_year=2021,
)

TEXTBOOK = Book(
    isbn="978-test-0003",
    title="Учебник",
    author="Иванов",
    category=BookCategory.TEXTBOOK,
    base_price=Decimal("900"),
    weight_grams=800,
    publication_year=2021,
)

CHILDREN_BOOK = Book(
    isbn="978-test-0004",
    title="Сказки",
    author="Петрова",
    category=BookCategory.CHILDREN,
    base_price=Decimal("500"),
    weight_grams=300,
    publication_year=2020,
)

RARE_BOOK = Book(
    isbn="978-test-0005",
    title="Редкое издание",
    author="Коллекционер",
    category=BookCategory.RARE,
    base_price=Decimal("12000"),
    weight_grams=1200,
    publication_year=1965,
)

REGULAR_DAY = datetime(2025, 6, 15)
MOSCOW_ADDRESS = Address(
    country="RU",
    city="Москва",
    postal_code="101000",
    street="Тверская, 1",
)


def bronze_customer(customer_id: str = "bronze") -> Customer:
    return Customer(
        customer_id=customer_id,
        name="Бронза",
        email=f"{customer_id}@test.com",
        tier=CustomerTier.BRONZE,
    )


def silver_customer(customer_id: str = "silver") -> Customer:
    return Customer(
        customer_id=customer_id,
        name="Серебро",
        email=f"{customer_id}@test.com",
        tier=CustomerTier.SILVER,
    )


def gold_customer(customer_id: str = "gold") -> Customer:
    return Customer(
        customer_id=customer_id,
        name="Золото",
        email=f"{customer_id}@test.com",
        tier=CustomerTier.GOLD,
    )


def blocked_customer(customer_id: str = "blocked") -> Customer:
    return Customer(
        customer_id=customer_id,
        name="Заблокирован",
        email=f"{customer_id}@test.com",
        is_blocked=True,
    )


def draft_order(customer: Customer, *items: CartItem) -> Order:
    return Order(order_id="test-order", customer=customer, items=list(items))
