import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# --- Product Catalog ---------------------------------------------------------

PRODUCTS: List[Dict[str, Any]] = [
    {
        "id": "mug-001",
        "name": "Stoneware Coffee Mug",
        "description": "Sturdy 300ml stoneware mug, perfect for hot coffee.",
        "price": 800,
        "currency": "INR",
        "category": "mug",
        "color": "white",
        "size": None,
    },
    {
        "id": "mug-002",
        "name": "Blue Traveler Mug",
        "description": "Insulated travel mug with lid, 400ml.",
        "price": 1200,
        "currency": "INR",
        "category": "mug",
        "color": "blue",
        "size": None,
    },
    {
        "id": "tee-001",
        "name": "Classic Black T-Shirt",
        "description": "100% cotton unisex tee.",
        "price": 699,
        "currency": "INR",
        "category": "tshirt",
        "color": "black",
        "size": None,  # size chosen at order time
    },
    {
        "id": "tee-002",
        "name": "White Logo T-Shirt",
        "description": "Minimal front logo, soft fabric.",
        "price": 899,
        "currency": "INR",
        "category": "tshirt",
        "color": "white",
        "size": None,
    },
    {
        "id": "hood-001",
        "name": "Black Zip Hoodie",
        "description": "Medium weight hoodie with front zip.",
        "price": 1499,
        "currency": "INR",
        "category": "hoodie",
        "color": "black",
        "size": None,
    },
    {
        "id": "hood-002",
        "name": "Blue Pullover Hoodie",
        "description": "Cozy pullover hoodie with kangaroo pocket.",
        "price": 1599,
        "currency": "INR",
        "category": "hoodie",
        "color": "blue",
        "size": None,
    },
]

# --- Orders Storage ----------------------------------------------------------

ORDERS: List[Dict[str, Any]] = []

_ORDERS_PATH = Path(__file__).with_name("day9_orders.json")


def _load_orders_from_disk() -> None:
    global ORDERS
    if _ORDERS_PATH.exists():
        try:
            ORDERS = json.loads(_ORDERS_PATH.read_text(encoding="utf-8"))
        except Exception:
            # If file is corrupted, start fresh (for this challenge it's fine)
            ORDERS = []


def _save_orders_to_disk() -> None:
    _ORDERS_PATH.write_text(json.dumps(ORDERS, indent=2), encoding="utf-8")


# Load orders once when the module is imported
_load_orders_from_disk()


# --- Catalog API (ACP-ish merchant layer) ------------------------------------

def list_products(filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Naive filtering by:
    - category: str
    - max_price: int
    - color: str
    - size: str (we just include it in 'supported_sizes' in result, if needed)
    - search: substring on name/description (case-insensitive)
    """
    if filters is None:
        filters = {}

    category = filters.get("category")
    max_price = filters.get("max_price")
    color = filters.get("color")
    size = filters.get("size")
    search = filters.get("search")

    results: List[Dict[str, Any]] = []

    for p in PRODUCTS:
        if category and p.get("category") != category:
            continue
        if max_price is not None and p.get("price", 0) > max_price:
            continue
        if color and p.get("color") != color:
            continue
        if search:
            haystack = (p.get("name", "") + " " + p.get("description", "")).lower()
            if search.lower() not in haystack:
                continue

        # For this challenge we don't maintain inventory per size.
        # We just echo back the chosen size later in the order.
        p_copy = dict(p)
        if size:
            p_copy["requested_size"] = size

        results.append(p_copy)

    return results


def create_order(line_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    line_items: [{ "product_id": "...", "quantity": 1, "size": "M", "color": "black" }, ...]
    Returns the created order dict.
    """
    if not line_items:
        raise ValueError("line_items must not be empty")

    items_for_order: List[Dict[str, Any]] = []
    total = 0
    currency = "INR"

    for li in line_items:
        product_id = li.get("product_id")
        quantity = int(li.get("quantity", 1))
        chosen_size = li.get("size")
        chosen_color = li.get("color")

        product = next((p for p in PRODUCTS if p["id"] == product_id), None)
        if not product:
            raise ValueError(f"Unknown product_id: {product_id}")

        line_total = product["price"] * quantity
        total += line_total
        currency = product.get("currency", currency)

        items_for_order.append(
            {
                "product_id": product["id"],
                "name": product["name"],
                "unit_price": product["price"],
                "quantity": quantity,
                "line_total": line_total,
                "currency": product["currency"],
                "chosen_size": chosen_size,
                "chosen_color": chosen_color or product.get("color"),
            }
        )

    order_id = f"ord-{len(ORDERS) + 1:04d}"
    created_at = datetime.now(timezone.utc).isoformat()

    order = {
        "id": order_id,
        "items": items_for_order,
        "total": total,
        "currency": currency,
        "created_at": created_at,
    }

    ORDERS.append(order)
    _save_orders_to_disk()
    return order


def get_last_order() -> Optional[Dict[str, Any]]:
    if not ORDERS:
        return None
    return ORDERS[-1]
