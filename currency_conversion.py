"""Currency calculations and server-side access to reference rates."""

import os
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import requests
from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = "https://api.exchangeratesapi.io/v1"
CACHE_SECONDS = 60 * 60
SUPPORTED = {"INR", "USD", "EUR", "GBP"}
CURRENCIES = {
    "INR": {"name": "Indian Rupee", "symbol": "₹", "flag": "🇮🇳"},
    "USD": {"name": "US Dollar", "symbol": "$", "flag": "🇺🇸"},
    "EUR": {"name": "Euro", "symbol": "€", "flag": "🇪🇺"},
    "GBP": {"name": "British Pound", "symbol": "£", "flag": "🇬🇧"},
}

# Demonstration rates: 1 EUR equals the listed amount. These are illustrative,
# fixed sample values and are not current market quotes.
SAMPLE_EUR_RATES = {
    "EUR": Decimal("1"),
    "USD": Decimal("1.08"),
    "GBP": Decimal("0.85"),
    "INR": Decimal("90.00"),
}
_live_cache = {"expires": 0, "data": None}


class ConversionError(Exception):
    """A safe, user-facing conversion or rate-data error."""


def _validated_pair(source, target):
    if source not in SUPPORTED or target not in SUPPORTED:
        raise ConversionError("Choose one of the supported currencies.")
    if source == target:
        raise ConversionError("Choose two different currencies.")


def _live_eur_rates():
    now = time.monotonic()
    if _live_cache["data"] and now < _live_cache["expires"]:
        return _live_cache["data"]

    api_key = os.getenv("EXCHANGE_API_KEY", "").strip()
    if not api_key:
        raise ConversionError("Live rates need an API key. Add it to your local .env file.")
    try:
        response = requests.get(
            f"{API_BASE_URL}/latest",
            params={"access_key": api_key, "symbols": "USD,GBP,INR"},
            timeout=8,
        )
        response.raise_for_status()
        body = response.json()
    except requests.Timeout as exc:
        raise ConversionError("The rate service took too long to respond. Try again.") from exc
    except (requests.RequestException, ValueError) as exc:
        raise ConversionError("Live rates are temporarily unavailable. Try sample rates.") from exc

    if not isinstance(body, dict) or body.get("success") is not True:
        code = (body.get("error") or {}).get("code") if isinstance(body, dict) else None
        if code == 101:
            message = "The API key was rejected. Check the key in your .env file."
        elif code == 104:
            message = "The API request limit has been reached. Try sample rates."
        elif code == 105:
            message = "Your API plan does not allow this rate request."
        else:
            message = "The rate service returned an error. Try sample rates."
        raise ConversionError(message)

    raw = body.get("rates")
    try:
        rates = {"EUR": Decimal("1")}
        for code in ("USD", "GBP", "INR"):
            value = Decimal(str(raw[code]))
            if not value.is_finite() or value <= 0:
                raise InvalidOperation
            rates[code] = value
    except (TypeError, KeyError, InvalidOperation):
        raise ConversionError("The rate service returned incomplete rate data.") from None

    snapshot = {"rates": rates, "date": str(body.get("date", "Unavailable"))}
    _live_cache.update(data=snapshot, expires=now + CACHE_SECONDS)
    return snapshot


def get_eur_rates(mode):
    if mode == "sample":
        return {"rates": SAMPLE_EUR_RATES, "date": "Illustrative sample rates"}
    if mode == "live":
        return _live_eur_rates()
    raise ConversionError("Choose sample or live rates.")


def get_rate(source, target, mode="sample"):
    _validated_pair(source, target)
    eur_rates = get_eur_rates(mode)["rates"]
    return eur_rates[target] / eur_rates[source]


def convert_amount(amount, source, target, mode="sample"):
    _validated_pair(source, target)
    try:
        amount = Decimal(str(amount))
    except InvalidOperation as exc:
        raise ConversionError("Enter a valid amount greater than zero.") from exc
    if not amount.is_finite() or amount <= 0:
        raise ConversionError("Enter an amount greater than zero.")

    snapshot = get_eur_rates(mode)
    rate = snapshot["rates"][target] / snapshot["rates"][source]
    converted = (amount * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "amount": str(amount),
        "from": source,
        "to": target,
        "converted": str(converted),
        "rate": str(rate.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)),
        "mode": mode,
        "source": "Illustrative sample rates" if mode == "sample" else "Exchange Rates API",
        "date": snapshot["date"],
    }


def get_rates_snapshot(mode="sample"):
    snapshot = get_eur_rates(mode)
    rates = snapshot["rates"]
    return {
        "mode": mode,
        "source": "Illustrative sample rates" if mode == "sample" else "Exchange Rates API",
        "date": snapshot["date"],
        "base": "EUR",
        "rates": {code: str(value) for code, value in rates.items()},
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
    }
