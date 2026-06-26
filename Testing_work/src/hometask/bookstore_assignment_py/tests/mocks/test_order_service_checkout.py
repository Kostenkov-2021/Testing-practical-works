"""Тесты OrderService.checkout с подменой зависимостей."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from bookstore.exceptions import (
    InvalidOrderStateError,
    InventoryError,
    PaymentDeclinedError,
    PaymentError,
)
from bookstore.interfaces.payment_gateway import PaymentResult, PaymentStatus
from bookstore.models.cart_item import CartItem
from bookstore.models.order import OrderStatus
from bookstore.order_service import OrderService
from tests.conftest import (
    FICTION_BOOK,
    FICTION_BOOK_2,
    MOSCOW_ADDRESS,
    REGULAR_DAY,
    draft_order,
    silver_customer,
)


@pytest.fixture
def mocks():
    books = MagicMock()
    inventory = MagicMock()
    payment = MagicMock()
    notifications = MagicMock()
    clock = MagicMock()
    clock.now.return_value = REGULAR_DAY
    service = OrderService(books, inventory, payment, notifications, clock)
    return service, books, inventory, payment, notifications, clock


class TestOrderServiceCheckout:
    def test_successful_checkout(self, mocks):
        service, _, inventory, payment, notifications, _ = mocks
        order = draft_order(silver_customer(), CartItem(FICTION_BOOK, 2))
        inventory.get_stock.return_value = 10
        inventory.reserve.return_value = "RES-1"
        payment.charge.return_value = PaymentResult(
            PaymentStatus.SUCCESS,
            transaction_id="TX-100",
        )

        result = service.checkout(order, MOSCOW_ADDRESS)

        assert result.order.status == OrderStatus.PAID
        assert result.payment_transaction_id == "TX-100"
        assert result.total == Decimal("3437")
        notifications.send_order_confirmation.assert_called_once()

    def test_insufficient_stock(self, mocks):
        service, _, inventory, payment, _, _ = mocks
        order = draft_order(silver_customer(), CartItem(FICTION_BOOK, 2))
        inventory.get_stock.return_value = 1

        with pytest.raises(InventoryError, match="Недостаточно товара"):
            service.checkout(order, MOSCOW_ADDRESS)

        assert order.status == OrderStatus.DRAFT
        inventory.reserve.assert_not_called()
        payment.charge.assert_not_called()

    def test_reservation_failure_releases_previous(self, mocks):
        service, _, inventory, _, _, _ = mocks
        order = draft_order(
            silver_customer(),
            CartItem(FICTION_BOOK, 1),
            CartItem(FICTION_BOOK_2, 1),
        )
        inventory.get_stock.return_value = 10
        inventory.reserve.side_effect = ["RES-1", InventoryError("Сбой склада")]

        with pytest.raises(InventoryError):
            service.checkout(order, MOSCOW_ADDRESS)

        inventory.release.assert_called_once_with("RES-1")
        assert order.status == OrderStatus.DRAFT

    def test_payment_declined_releases_and_cancels(self, mocks):
        service, _, inventory, payment, _, _ = mocks
        order = draft_order(silver_customer(), CartItem(FICTION_BOOK, 2))
        inventory.get_stock.return_value = 10
        inventory.reserve.return_value = "RES-1"
        payment.charge.return_value = PaymentResult(
            PaymentStatus.DECLINED,
            decline_reason="Недостаточно средств",
        )

        with pytest.raises(PaymentDeclinedError):
            service.checkout(order, MOSCOW_ADDRESS)

        assert inventory.release.call_count >= 1
        assert order.status == OrderStatus.CANCELLED

    def test_payment_gateway_error_releases_and_cancels(self, mocks):
        service, _, inventory, payment, _, _ = mocks
        order = draft_order(silver_customer(), CartItem(FICTION_BOOK, 2))
        inventory.get_stock.return_value = 10
        inventory.reserve.return_value = "RES-1"
        payment.charge.side_effect = PaymentError("Шлюз недоступен")

        with pytest.raises(PaymentError):
            service.checkout(order, MOSCOW_ADDRESS)

        inventory.release.assert_called_once_with("RES-1")
        assert order.status == OrderStatus.CANCELLED

    def test_notification_failure_order_stays_paid(self, mocks):
        service, _, inventory, payment, notifications, _ = mocks
        order = draft_order(silver_customer(), CartItem(FICTION_BOOK, 2))
        inventory.get_stock.return_value = 10
        inventory.reserve.return_value = "RES-1"
        payment.charge.return_value = PaymentResult(
            PaymentStatus.SUCCESS,
            transaction_id="TX-200",
        )
        notifications.send_order_confirmation.side_effect = RuntimeError("SMTP down")

        result = service.checkout(order, MOSCOW_ADDRESS)

        assert result.order.status == OrderStatus.PAID
        assert result.order.payment_transaction_id == "TX-200"

    def test_not_draft_status_raises(self, mocks):
        service, _, _, _, _, _ = mocks
        order = draft_order(silver_customer(), CartItem(FICTION_BOOK, 1))
        order.status = OrderStatus.PAID

        with pytest.raises(InvalidOrderStateError):
            service.checkout(order, MOSCOW_ADDRESS)
