import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

# --- Product Catalog (local seed) --------------------------------------------
# --- Product Catalog (local seed with images for tshirts + hoodies only) -----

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
        "image": None,   # no image for mugs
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
        "image": None,   # no image for mugs
    },
    {
        "id": "tee-001",
        "name": "Classic Black T-Shirt",
        "description": "100% cotton unisex tee.",
        "price": 699,
        "currency": "INR",
        "category": "tshirt",
        "color": "black",
        "size": None,
        "image": "https://images.unsplash.com/photo-1520975918318-3a4a62b5e2e5?w=800",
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
        "image": "https://images.unsplash.com/photo-1523381210434-271e8be1f52b?w=800",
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
        "image": "https://images.unsplash.com/photo-1536871003299-6b4b94a5b9d9?w=800",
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
        "image": "https://images.unsplash.com/photo-1520974735194-1f2f0adf8f4c?w=800",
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

# --- Helper: map DummyJSON product -> our schema -----------------------------

DUMMYJSON_BASE = "https://dummyjson.com"


def _map_dummyjson_product(p: Dict[str, Any]) -> Dict[str, Any]:
    """
    Map a dummyjson.com product into our product schema.

    We prefix the id with 'dj-' so we don't collide with local IDs.
    Prices are assumed to be in USD; we keep them as-is and set currency='USD'.
    """
    return {
        "id": f"dj-{p.get('id')}",
        "name": p.get("title"),
        "description": p.get("description"),
        "price": p.get("price"),
        "currency": "USD",
        "category": p.get("category", "misc"),
        "color": None,  # dummyjson doesn't have color; LLM shouldn't rely on it
        "size": None,
        "image": p.get("thumbnail"),
        "source": "dummyjson",
    }


def _fetch_dummyjson_products(
    category: Optional[str],
    search: Optional[str],
    limit: int = 12,
) -> List[Dict[str, Any]]:
    """
    Fetch products from dummyjson.com based on category/search.

    If category is provided, we use /products/category/{category}.
    Otherwise, we use /products/search?q={search or 'all'}.
    """
    results: List[Dict[str, Any]] = []
    try:
        if category:
            url = f"{DUMMYJSON_BASE}/products/category/{category}"
            resp = requests.get(url, timeout=5)
            resp.raise_for_status()
            data = resp.json()
            products = data.get("products", [])
        else:
            q = search or "all"
            url = f"{DUMMYJSON_BASE}/products/search"
            resp = requests.get(url, params={"q": q, "limit": limit}, timeout=5)
            resp.raise_for_status()
            data = resp.json()
            products = data.get("products", [])

        for p in products[:limit]:
            results.append(_map_dummyjson_product(p))
    except Exception:
        # If dummyjson is unreachable or errors, we just return an empty list
        results = []

    return results


# --- Catalog API (ACP-ish merchant layer) ------------------------------------


def list_products(filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Flexible catalog lookup that mixes local seed products and remote DummyJSON.

    Filters:
    - category: str
    - max_price: int
    - color: str
    - size: str (we just include it in 'requested_size' in result, if needed)
    - search: substring on name/description (case-insensitive)
    - remote_first: bool (optional) – if True, prefer remote DummyJSON catalog.
    """
    if filters is None:
        filters = {}

    category = filters.get("category")
    max_price = filters.get("max_price")
    color = filters.get("color")
    size = filters.get("size")
    search = filters.get("search")
    remote_first = bool(filters.get("remote_first", False))

    results: List[Dict[str, Any]] = []

    # --- 1) Local products ---------------------------------------------------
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

        p_copy = dict(p)
        if size:
            p_copy["requested_size"] = size

        results.append(p_copy)

    # --- 2) Remote DummyJSON products ----------------------------------------
    # We fetch from remote if:
    # - caller explicitly wants remote_first, OR
    # - local results are empty and we have category/search filters.
    should_fetch_remote = remote_first or (not results and (category or search))

    if should_fetch_remote:
        remote_products = _fetch_dummyjson_products(category=category, search=search)
        for rp in remote_products:
            # Apply max_price filter for remote products too
            if max_price is not None and rp.get("price", 0) > max_price:
                continue
            results.append(rp)

    return results


def create_order(line_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    line_items: [{ "product_id": "...", "quantity": 1, "size": "M", "color": "black" }, ...]
    Returns the created order dict.

    This is an ACP-style "merchant layer" function:
    - Takes line_items input
    - Computes totals
    - Persists to day9_orders.json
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

        # Look up in local catalog first
        product = next((p for p in PRODUCTS if p["id"] == product_id), None)

        # If not found locally, we don't try to refetch from dummyjson here.
        # For remote items, you would typically carry the price + name
        # through the line_items object itself. For this challenge, we assume
        # orders use known local IDs.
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
