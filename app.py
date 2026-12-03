"""Flask web application for the local currency converter demo."""

from decimal import Decimal, InvalidOperation

from flask import Flask, jsonify, render_template, request

from currency_conversion import (
    CURRENCIES,
    ConversionError,
    convert_amount,
    get_rate,
    get_rates_snapshot,
)

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html", currencies=CURRENCIES)


@app.get("/api/rates")
def rates():
    mode = request.args.get("mode", "sample").lower()
    if mode not in {"sample", "live"}:
        return jsonify(error="Choose sample or live rates."), 400
    try:
        snapshot = get_rates_snapshot(mode)
        return jsonify(snapshot)
    except ConversionError as exc:
        return jsonify(error=str(exc)), 503


@app.post("/api/convert")
def convert():
    payload = request.get_json(silent=True) or {}
    amount_value = payload.get("amount")
    source = str(payload.get("from", "")).upper()
    target = str(payload.get("to", "")).upper()
    mode = str(payload.get("mode", "sample")).lower()

    try:
        amount = Decimal(str(amount_value))
        if not amount.is_finite() or amount <= 0:
            raise ConversionError("Enter an amount greater than zero.")
        result = convert_amount(amount, source, target, mode)
        return jsonify(result)
    except (InvalidOperation, TypeError, ValueError):
        return jsonify(error="Enter a valid amount greater than zero."), 400
    except ConversionError as exc:
        status = 503 if mode == "live" else 400
        return jsonify(error=str(exc)), status


if __name__ == "__main__":
    app.run(debug=True)
