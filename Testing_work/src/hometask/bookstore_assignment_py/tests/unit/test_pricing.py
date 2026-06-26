"""Модульные тесты PricingService."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

import pytest

from bookstore.exceptions import PricingError
from bookstore.models.book import Book, BookCategory
from bookstore.models.cart_item import CartItem
from bookstore.pricing import PricingService
from tests.conftest import (
    CHILDREN_BOOK,
    FICTION_BOOK,
    RARE_BOOK,
    REGULAR_DAY,
    TEXTBOOK,
    blocked_customer,
    bronze_customer,
    draft_order,
    gold_customer,
    silver_customer,
)


@pytest.fixture
def pricing() -> PricingService:
    return PricingService()


class TestPricingService:
    def test_silver_two_books_example_from_requirements(self, pricing):
        order = draft_order(silver_customer(), CartItem(FICTION_BOOK, 2))
        result = pricing.calculate_order_total(order, REGULAR_DAY)

        assert result.subtotal == Decimal("3000")
        assert result.discount_rate == Decimal("0.05")
        assert result.discount_amount == Decimal("150")
        assert result.subtotal_after_discount == Decimal("2850")
        assert result.delivery_fee == Decimal("302")
        assert result.vat == Decimal("285")
        assert result.total == Decimal("3437")

    def test_gold_five_thousand_free_delivery(self, pricing):
        book = Book(
            "978-gold",
            "Дорогая",
            "Автор",
            BookCategory.FICTION,
            Decimal("5000"),
            500,
            2020,
        )
        order = draft_order(gold_customer(), CartItem(book, 1))
        result = pricing.calculate_order_total(order, REGULAR_DAY)

        assert result.total == Decimal("4950")
        assert result.delivery_fee == Decimal("0")

    def test_bronze_welcome15_applies_promo(self, pricing):
        book = Book(
            "978-welcome",
            "Книга",
            "Автор",
            BookCategory.FICTION,
            Decimal("2000"),
            400,
            2020,
        )
        order = draft_order(bronze_customer(), CartItem(book, 1))
        order.promo_code = "WELCOME15"
        result = pricing.calculate_order_total(order, REGULAR_DAY)

        assert result.discount_rate == Decimal("0.15")
        assert result.discount_amount == Decimal("300")
        assert result.subtotal_after_discount == Decimal("1700")

    def test_student25_all_textbooks(self, pricing):
        assert pricing.applicable_promo_discount(
            "STUDENT25", [CartItem(TEXTBOOK, 1)]
        ) == Decimal("0.25")

    def test_student25_mixed_categories(self, pricing):
        items = [CartItem(TEXTBOOK, 1), CartItem(FICTION_BOOK, 1)]
        assert pricing.applicable_promo_discount("STUDENT25", items) == Decimal("0")

    def test_rare_books_excluded_from_discount(self, pricing):
        order = draft_order(
            silver_customer(),
            CartItem(FICTION_BOOK, 1),
            CartItem(RARE_BOOK, 1),
        )
        result = pricing.calculate_order_total(order, REGULAR_DAY)

        assert result.discountable_subtotal == Decimal("1500")
        assert result.non_discountable_subtotal == Decimal("12000")
        assert result.discount_amount == Decimal("75")

    def test_children_book_free_delivery(self, pricing):
        assert pricing.calculate_delivery_fee(
            [CartItem(CHILDREN_BOOK, 1)], Decimal("100")
        ) == Decimal("0")

    def test_delivery_above_threshold_free(self, pricing):
        assert pricing.calculate_delivery_fee(
            [CartItem(FICTION_BOOK, 1)], Decimal("3000")
        ) == Decimal("0")

    def test_delivery_weight_over_one_kg(self, pricing):
        heavy = Book(
            "978-heavy",
            "Тяжёлая",
            "Автор",
            BookCategory.FICTION,
            Decimal("1000"),
            1200,
            2020,
        )
        assert pricing.calculate_delivery_fee(
            [CartItem(heavy, 1)], Decimal("1000")
        ) == Decimal("302")

    def test_black_friday_discount(self, pricing):
        order = draft_order(bronze_customer(), CartItem(FICTION_BOOK, 1))
        rate = pricing.best_discount_rate(order, datetime(2025, 11, 28))

        assert rate == Decimal("0.30")

    def test_unknown_promo_raises(self, pricing):
        with pytest.raises(PricingError, match="Неизвестный промокод"):
            pricing.applicable_promo_discount("UNKNOWN", [CartItem(FICTION_BOOK, 1)])

    def test_empty_order_raises(self, pricing):
        with pytest.raises(PricingError, match="пустым"):
            pricing.validate_order(draft_order(bronze_customer()))

    def test_blocked_customer_raises(self, pricing):
        order = draft_order(blocked_customer(), CartItem(FICTION_BOOK, 1))
        with pytest.raises(PricingError, match="заблокирован"):
            pricing.validate_order(order)

    def test_quantity_above_limit_raises(self, pricing):
        order = draft_order(bronze_customer(), CartItem(FICTION_BOOK, 21))
        with pytest.raises(PricingError, match="лимит количества"):
            pricing.validate_order(order)

    def test_subtotal_above_limit_raises(self, pricing):
        expensive = Book(
            "978-exp",
            "Дорого",
            "Автор",
            BookCategory.FICTION,
            Decimal("100001"),
            100,
            2020,
        )
        order = draft_order(bronze_customer(), CartItem(expensive, 1))

        with pytest.raises(PricingError, match="превышает лимит"):
            pricing.validate_order(order)

    def test_is_black_friday_boundaries(self, pricing):
        assert pricing.is_black_friday(datetime(2025, 11, 24))
        assert pricing.is_black_friday(datetime(2025, 11, 30))
        assert not pricing.is_black_friday(datetime(2025, 11, 23))
