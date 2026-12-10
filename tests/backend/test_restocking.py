"""
Tests for restocking API endpoints.
"""
import pytest
from datetime import date, timedelta


class TestDemandRestockingFields:
    """Test suite for the restocking fields exposed by /api/demand."""

    def test_demand_forecasts_expose_restocking_fields(self, client):
        """Test that forecasts carry cost, category and stock for restocking."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        data = response.json()
        assert len(data) > 0

        for forecast in data:
            assert isinstance(forecast["unit_cost"], (int, float))
            assert forecast["unit_cost"] > 0
            assert isinstance(forecast["category"], str)
            assert isinstance(forecast["quantity_on_hand"], int)
            assert forecast["quantity_on_hand"] >= 0

    def test_some_forecast_needs_restocking(self, client):
        """Test that at least one non-decreasing item has stock below forecasted demand."""
        data = client.get("/api/demand").json()

        needs_restock = [
            f for f in data
            if f["trend"] != "decreasing" and f["forecasted_demand"] > f["quantity_on_hand"]
        ]
        assert len(needs_restock) > 0


class TestRestockingOrderEndpoints:
    """Test suite for submitting and listing restocking orders."""

    def test_get_restocking_orders_empty(self, client, clean_restocking_orders):
        """Test that no orders exist before any submission."""
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restocking_order(self, client, clean_restocking_orders):
        """Test submitting a valid order."""
        # WDG-001 costs 12.5 (Actuators), SNR-420 costs 31.0 (Sensors)
        payload = {
            "items": [
                {"sku": "WDG-001", "quantity": 10},
                {"sku": "SNR-420", "quantity": 2},
            ],
            "budget": 500,
        }
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"].startswith(f"RST-{date.today().year}-")
        assert order["status"] == "Submitted"
        assert order["budget"] == 500
        assert len(order["items"]) == 2
        assert abs(order["total_value"] - (10 * 12.5 + 2 * 31.0)) < 0.01

    def test_restocking_order_lead_time_is_slowest_category(self, client, clean_restocking_orders):
        """Test that the lead time is the maximum over the order's categories."""
        # Actuators 21 days, Sensors 10 days: the order takes 21 days
        payload = {
            "items": [
                {"sku": "WDG-001", "quantity": 1},
                {"sku": "SNR-420", "quantity": 1},
            ],
            "budget": 1000,
        }
        order = client.post("/api/restocking-orders", json=payload).json()

        assert order["lead_time_days"] == 21
        expected = date.today() + timedelta(days=21)
        assert order["expected_delivery"] == expected.isoformat()

    def test_created_order_appears_in_list(self, client, clean_restocking_orders):
        """Test that a submitted order is returned by the list endpoint."""
        payload = {"items": [{"sku": "WDG-001", "quantity": 5}], "budget": 100}
        created = client.post("/api/restocking-orders", json=payload).json()

        listed = client.get("/api/restocking-orders").json()
        assert len(listed) == 1
        assert listed[0]["id"] == created["id"]

    def test_orders_listed_most_recent_first(self, client, clean_restocking_orders):
        """Test that the newest order comes first."""
        payload = {"items": [{"sku": "WDG-001", "quantity": 1}], "budget": 100}
        first = client.post("/api/restocking-orders", json=payload).json()
        second = client.post("/api/restocking-orders", json=payload).json()

        listed = client.get("/api/restocking-orders").json()
        assert [o["id"] for o in listed] == [second["id"], first["id"]]

    def test_client_cannot_override_price(self, client, clean_restocking_orders):
        """Test that unit cost comes from the forecasts, not from the request."""
        payload = {
            "items": [{"sku": "WDG-001", "quantity": 10, "unit_cost": 0.01}],
            "budget": 500,
        }
        order = client.post("/api/restocking-orders", json=payload).json()
        assert order["items"][0]["unit_cost"] == 12.5
        assert abs(order["total_value"] - 125.0) < 0.01

    def test_reject_empty_order(self, client, clean_restocking_orders):
        """Test that an order without items is rejected."""
        response = client.post("/api/restocking-orders", json={"items": [], "budget": 100})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_reject_zero_quantity(self, client, clean_restocking_orders):
        """Test that a quantity below 1 is rejected."""
        payload = {"items": [{"sku": "WDG-001", "quantity": 0}], "budget": 100}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400

    def test_reject_unknown_sku(self, client, clean_restocking_orders):
        """Test that an unknown SKU is rejected."""
        payload = {"items": [{"sku": "NOPE-000", "quantity": 1}], "budget": 100}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_reject_total_over_budget(self, client, clean_restocking_orders):
        """Test that an order above the budget is rejected and not stored."""
        # 10 x 12.5 = 125 exceeds a budget of 100
        payload = {"items": [{"sku": "WDG-001", "quantity": 10}], "budget": 100}
        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking-orders").json() == []

    def test_reject_malformed_body(self, client, clean_restocking_orders):
        """Test that a body missing required fields fails validation."""
        response = client.post("/api/restocking-orders", json={"items": []})
        assert response.status_code == 422
