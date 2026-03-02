import json
from pathlib import Path
from typing import List, Dict, Any

from flask import Flask, jsonify, request, abort


BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "data" / "customers.json"

app = Flask(__name__)


def load_customers() -> List[Dict[str, Any]]:
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Data file not found: {DATA_FILE}")
    with DATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


CUSTOMERS = load_customers()


@app.route("/api/health", methods=["GET"])
def health() -> Any:
    return jsonify({"status": "ok"})


def paginate(data: List[Dict[str, Any]], page: int, limit: int) -> Dict[str, Any]:
    total = len(data)
    start = (page - 1) * limit
    end = start + limit
    return {
        "data": data[start:end],
        "total": total,
        "page": page,
        "limit": limit,
    }


@app.route("/api/customers", methods=["GET"])
def get_customers() -> Any:
    try:
        page = int(request.args.get("page", 1))
        limit = int(request.args.get("limit", 10))
    except ValueError:
        abort(400, description="page and limit must be integers")

    if page < 1 or limit < 1:
        abort(400, description="page and limit must be positive integers")

    result = paginate(CUSTOMERS, page, limit)
    return jsonify(result)


@app.route("/api/customers/<customer_id>", methods=["GET"])
def get_customer(customer_id: str) -> Any:
    for customer in CUSTOMERS:
        if str(customer.get("customer_id")) == str(customer_id):
            return jsonify({"data": customer})
    abort(404, description="customer not found")


@app.errorhandler(404)
def handle_404(error):  # type: ignore[override]
    return jsonify({"error": str(error)}), 404


@app.errorhandler(400)
def handle_400(error):  # type: ignore[override]
    return jsonify({"error": str(error)}), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
