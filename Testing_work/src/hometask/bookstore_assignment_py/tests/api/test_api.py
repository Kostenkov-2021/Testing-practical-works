"""Тесты HTTP API через TestClient с подменой зависимостей."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from bookstore import api
from bookstore.exceptions import BookNotFoundError, PaymentError
from bookstore.interfaces.payment_gateway import PaymentResult, PaymentStatus
from tests.conftest import FICTION_BOOK, REGULAR_DAY, blocked_customer, silver_customer


@pytest.fixture
def client():
    books = MagicMock()
    inventory = MagicMock()
    payment = MagicMock()
    notifications = MagicMock()
    clock = MagicMock()
    clock.now.return_value = REGULAR_DAY

    api._ORDERS.clear()
    api._CUSTOMERS.clear()

    api.app.dependency_overrides[api.get_book_repository] = lambda: books
    api.app.dependency_overrides[api.get_inventory] = lambda: inventory
    api.app.dependency_overrides[api.get_payment_gateway] = lambda: payment
    api.app.dependency_overrides[api.get_notifications] = lambda: notifications
    api.app.dependency_overrides[api.get_clock] = lambda: clock

    yield TestClient(api.app), books, inventory, payment

    api.app.dependency_overrides.clear()
    api._ORDERS.clear()
    api._CUSTOMERS.clear()


def _checkout_body():
    return {
        "shipping_address": {
            "country": "RU",
            "city": "Москва",
            "postal_code": "101000",
            "street": "Тверская, 1",
        }
    }


class TestBookstoreApi:
    def test_create_order_returns_201(self, client):
        test_client, *_ = client
        api._CUSTOMERS["user1"] = silver_customer("user1")

        response = test_client.post("/orders", json={"customer_id": "user1"})

        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "DRAFT"
        assert data["customer_id"] == "user1"
        assert "order_id" in data
        assert "items_count" in data
        assert "subtotal" in data

    def test_create_order_blocked_returns_403(self, client):
        test_client, *_ = client
        api._CUSTOMERS["blocked"] = blocked_customer("blocked")

        response = test_client.post("/orders", json={"customer_id": "blocked"})

        assert response.status_code == 403
        assert "detail" in response.json()

    def test_create_order_unknown_customer_returns_404(self, client):
        test_client, *_ = client
        response = test_client.post("/orders", json={"customer_id": "ghost"})

        assert response.status_code == 404

    def test_create_order_invalid_body_returns_422(self, client):
        test_client, *_ = client
        response = test_client.post("/orders", json={})

        assert response.status_code == 422

    def test_add_item_unknown_book_returns_404(self, client):
        test_client, books, *_ = client
        api._CUSTOMERS["user2"] = silver_customer("user2")
        order_id = test_client.post("/orders", json={"customer_id": "user2"}).json()[
            "order_id"
        ]
        books.get_by_isbn.side_effect = BookNotFoundError("Книга не найдена")

        response = test_client.post(
            f"/orders/{order_id}/items",
            json={"isbn": "missing-isbn-1", "quantity": 1},
        )

        assert response.status_code == 404

    def test_checkout_insufficient_stock_returns_409(self, client):
        test_client, books, inventory, _ = client
        api._CUSTOMERS["stock"] = silver_customer("stock")
        books.get_by_isbn.return_value = FICTION_BOOK
        inventory.get_stock.return_value = 0
        order_id = test_client.post("/orders", json={"customer_id": "stock"}).json()[
            "order_id"
        ]
        test_client.post(
            f"/orders/{order_id}/items",
            json={"isbn": FICTION_BOOK.isbn, "quantity": 2},
        )

        response = test_client.post(f"/orders/{order_id}/checkout", json=_checkout_body())

        assert response.status_code == 409

    def test_checkout_payment_declined_returns_402(self, client):
        test_client, books, inventory, payment = client
        api._CUSTOMERS["pay"] = silver_customer("pay")
        books.get_by_isbn.return_value = FICTION_BOOK
        inventory.get_stock.return_value = 100
        inventory.reserve.return_value = "RES-1"
        payment.charge.return_value = PaymentResult(
            PaymentStatus.DECLINED,
            decline_reason="Карта отклонена",
        )
        order_id = test_client.post("/orders", json={"customer_id": "pay"}).json()[
            "order_id"
        ]
        test_client.post(
            f"/orders/{order_id}/items",
            json={"isbn": FICTION_BOOK.isbn, "quantity": 2},
        )

        response = test_client.post(f"/orders/{order_id}/checkout", json=_checkout_body())

        assert response.status_code == 402

    def test_checkout_gateway_error_returns_502(self, client):
        test_client, books, inventory, payment = client
        api._CUSTOMERS["gw"] = silver_customer("gw")
        books.get_by_isbn.return_value = FICTION_BOOK
        inventory.get_stock.return_value = 100
        inventory.reserve.return_value = "RES-1"
        payment.charge.side_effect = PaymentError("Шлюз недоступен")
        order_id = test_client.post("/orders", json={"customer_id": "gw"}).json()[
            "order_id"
        ]
        test_client.post(
            f"/orders/{order_id}/items",
            json={"isbn": FICTION_BOOK.isbn, "quantity": 2},
        )

        response = test_client.post(f"/orders/{order_id}/checkout", json=_checkout_body())

        assert response.status_code == 502

    def test_checkout_empty_order_returns_422(self, client):
        test_client, *_ = client
        api._CUSTOMERS["empty"] = silver_customer("empty")
        order_id = test_client.post("/orders", json={"customer_id": "empty"}).json()[
            "order_id"
        ]

        response = test_client.post(f"/orders/{order_id}/checkout", json=_checkout_body())

        assert response.status_code == 422

    def test_checkout_invalid_address_returns_422(self, client):
        test_client, *_ = client
        api._CUSTOMERS["addr"] = silver_customer("addr")
        order_id = test_client.post("/orders", json={"customer_id": "addr"}).json()[
            "order_id"
        ]

        response = test_client.post(f"/orders/{order_id}/checkout", json={})

        assert response.status_code == 422

    def test_checkout_success_returns_schema(self, client):
        test_client, books, inventory, payment = client
        api._CUSTOMERS["ok"] = silver_customer("ok")
        books.get_by_isbn.return_value = FICTION_BOOK
        inventory.get_stock.return_value = 100
        inventory.reserve.return_value = "RES-1"
        payment.charge.return_value = PaymentResult(
            PaymentStatus.SUCCESS,
            transaction_id="TX-API-1",
        )
        order_id = test_client.post("/orders", json={"customer_id": "ok"}).json()[
            "order_id"
        ]
        test_client.post(
            f"/orders/{order_id}/items",
            json={"isbn": FICTION_BOOK.isbn, "quantity": 2},
        )

        response = test_client.post(f"/orders/{order_id}/checkout", json=_checkout_body())

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "PAID"
        assert Decimal(data["total"]) == Decimal("3437")
        assert data["transaction_id"] == "TX-API-1"

    def test_get_order_unknown_returns_404(self, client):
        test_client, *_ = client
        response = test_client.get("/orders/unknown-id")

        assert response.status_code == 404

    def test_checkout_already_paid_returns_409(self, client):
        test_client, books, inventory, payment = client
        api._CUSTOMERS["paid"] = silver_customer("paid")
        books.get_by_isbn.return_value = FICTION_BOOK
        inventory.get_stock.return_value = 100
        inventory.reserve.return_value = "RES-1"
        payment.charge.return_value = PaymentResult(
            PaymentStatus.SUCCESS,
            transaction_id="TX-1",
        )
        order_id = test_client.post("/orders", json={"customer_id": "paid"}).json()[
            "order_id"
        ]
        test_client.post(
            f"/orders/{order_id}/items",
            json={"isbn": FICTION_BOOK.isbn, "quantity": 2},
        )
        test_client.post(f"/orders/{order_id}/checkout", json=_checkout_body())

        response = test_client.post(f"/orders/{order_id}/checkout", json=_checkout_body())

        assert response.status_code == 409
