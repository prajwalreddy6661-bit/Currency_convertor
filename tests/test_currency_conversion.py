from decimal import Decimal

import pytest

import currency_conversion as conversion
from app import app
from currency_conversion import ConversionError, convert_amount


@pytest.mark.parametrize(
    ("amount", "source", "target", "expected"),
    [
        (1000, "INR", "USD", "12.00"),
        (1000, "INR", "EUR", "11.11"),
        (1000, "INR", "GBP", "9.44"),
        (10, "USD", "INR", "833.33"),
        (10, "EUR", "INR", "900.00"),
        (10, "GBP", "INR", "1058.82"),
    ],
)
def test_required_sample_conversions(amount, source, target, expected):
    assert convert_amount(Decimal(str(amount)), source, target)["converted"] == expected


@pytest.mark.parametrize("amount", ["0", "-1", "NaN", "Infinity"])
def test_rejects_non_positive_or_non_finite_amount(amount):
    with pytest.raises(ConversionError):
        convert_amount(amount, "USD", "INR")


def test_rejects_unsupported_or_identical_currency():
    with pytest.raises(ConversionError):
        convert_amount(1, "CAD", "INR")
    with pytest.raises(ConversionError):
        convert_amount(1, "INR", "INR")


def test_missing_key_has_clear_error(monkeypatch):
    monkeypatch.delenv("EXCHANGE_API_KEY", raising=False)
    conversion._live_cache.update(data=None, expires=0)
    with pytest.raises(ConversionError, match="API key"):
        convert_amount(1, "EUR", "USD", "live")


def test_live_response_is_cached_and_cross_rates_work(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"success": True, "base": "EUR", "date": "2026-12-03", "rates": {"USD": 1.1, "GBP": 0.9, "INR": 99}}

    calls = []
    monkeypatch.setenv("EXCHANGE_API_KEY", "test-key")
    monkeypatch.setattr(conversion.requests, "get", lambda *args, **kwargs: (calls.append(1) or FakeResponse()))
    conversion._live_cache.update(data=None, expires=0)
    result = convert_amount(10, "USD", "INR", "live")
    assert result["converted"] == "900.00"
    assert result["date"] == "2026-12-03"
    convert_amount(1, "EUR", "GBP", "live")
    assert len(calls) == 1


def test_api_timeout_has_friendly_error(monkeypatch):
    def timeout(*args, **kwargs):
        raise conversion.requests.Timeout()

    monkeypatch.setenv("EXCHANGE_API_KEY", "test-key")
    monkeypatch.setattr(conversion.requests, "get", timeout)
    conversion._live_cache.update(data=None, expires=0)
    with pytest.raises(ConversionError, match="too long"):
        convert_amount(1, "EUR", "USD", "live")


def test_flask_routes_validate_and_return_json():
    client = app.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/api/rates").json["mode"] == "sample"
    converted = client.post("/api/convert", json={"amount": 10, "from": "EUR", "to": "USD", "mode": "sample"})
    assert converted.json["converted"] == "10.80"
    assert client.post("/api/convert", json={"amount": 0, "from": "EUR", "to": "USD"}).status_code == 400
