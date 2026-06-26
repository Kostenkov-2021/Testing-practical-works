"""Property-based тесты PricingService."""

from __future__ import annotations

from decimal import Decimal

from hypothesis import given, strategies as st

from bookstore.models.cart_item import CartItem
from bookstore.models.customer import CustomerTier
from bookstore.models.order import Order
from bookstore.pricing import PricingService
from tests.conftest import (
    CHILDREN_BOOK,
    FICTION_BOOK,
    REGULAR_DAY,
    TEXTBOOK,
    bronze_customer,
)

pricing = PricingService()
BOOKS = [FICTION_BOOK, TEXTBOOK, CHILDREN_BOOK]


@st.composite
def valid_orders(draw):
    customer = bronze_customer()
    count = draw(st.integers(min_value=1, max_value=3))
    items = []
    for _ in range(count):
        book = draw(st.sampled_from(BOOKS))
        qty = draw(st.integers(min_value=1, max_value=5))
        items.append(CartItem(book, qty))
    return Order(order_id="prop-order", customer=customer, items=items)


@given(order=valid_orders())
def test_total_equals_sum_of_components(order: Order):
    breakdown = pricing.calculate_order_total(order, REGULAR_DAY)
    expected = (
        breakdown.subtotal_after_discount
        + breakdown.delivery_fee
        + breakdown.vat
    )

    assert breakdown.total == expected


@given(order=valid_orders())
def test_discount_does_not_exceed_discountable_subtotal(order: Order):
    breakdown = pricing.calculate_order_total(order, REGULAR_DAY)

    assert breakdown.discount_amount <= breakdown.discountable_subtotal


@given(order=valid_orders())
def test_subtotal_after_discount_non_negative(order: Order):
    breakdown = pricing.calculate_order_total(order, REGULAR_DAY)

    assert breakdown.subtotal_after_discount >= Decimal("0")


@given(order=valid_orders())
def test_delivery_fee_non_negative(order: Order):
    breakdown = pricing.calculate_order_total(order, REGULAR_DAY)

    assert breakdown.delivery_fee >= Decimal("0")


@given(order=valid_orders())
def test_vat_matches_rate(order: Order):
    breakdown = pricing.calculate_order_total(order, REGULAR_DAY)

    assert breakdown.vat == pricing.calculate_vat(breakdown.subtotal_after_discount)


@given(order=valid_orders())
def test_best_discount_is_max_of_applicable(order: Order):
    rate = pricing.best_discount_rate(order, REGULAR_DAY)
    tier = {
        CustomerTier.BRONZE: Decimal("0"),
        CustomerTier.SILVER: Decimal("0.05"),
        CustomerTier.GOLD: Decimal("0.10"),
    }[order.customer.tier]

    assert rate == max(tier, Decimal("0"), Decimal("0"))
