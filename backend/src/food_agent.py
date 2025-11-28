import logging
import os
import json
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    WorkerOptions,
    cli,
    RunContext,
    function_tool,
)

from livekit.plugins import deepgram, silero, google
from livekit.plugins.turn_detector.multilingual import MultilingualModel
from livekit.plugins.murf import TTS as MurfTTS

load_dotenv(".env.local")

logger = logging.getLogger("food-agent-day7")
logger.setLevel(logging.INFO)

# ---------------------------------------------------------------------
# PATHS: use shared-data/catalog.json and shared-data/orders.json
# ---------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "shared-data")
CATALOG_PATH = os.path.join(DATA_DIR, "catalog.json")
ORDERS_PATH = os.path.join(DATA_DIR, "orders.json")

os.makedirs(DATA_DIR, exist_ok=True)


def load_catalog() -> List[Dict[str, Any]]:
    if not os.path.exists(CATALOG_PATH):
        logger.error(f"catalog.json not found at {CATALOG_PATH}")
        return []
    try:
        with open(CATALOG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        # extra safety: ensure it's a list
        if not isinstance(data, list):
            logger.error("catalog.json did not contain a list at the top level")
            return []
        return data
    except Exception as e:
        logger.error(f"Error loading catalog.json: {e}")
        return []


def load_orders() -> List[Dict[str, Any]]:
    if not os.path.exists(ORDERS_PATH):
        logger.info(f"orders.json not found at {ORDERS_PATH}, starting empty list")
        return []
    try:
        with open(ORDERS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            logger.error("orders.json did not contain a list at the top level, resetting to []")
            return []
        return data
    except Exception as e:
        logger.error(f"Error loading orders.json, resetting to []: {e}")
        return []


def save_orders(orders: List[Dict[str, Any]]) -> None:
    try:
        with open(ORDERS_PATH, "w", encoding="utf-8") as f:
            json.dump(orders, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved {len(orders)} orders to {ORDERS_PATH}")
    except Exception as e:
        logger.error(f"Error saving orders.json: {e}")


CATALOG = load_catalog()
logger.info(f"Loaded {len(CATALOG)} catalog items from {CATALOG_PATH}")

def find_item_by_name(name: str) -> Optional[Dict[str, Any]]:
    """
    Very simple name matching against the catalog.
    """
    if not CATALOG:
        logger.warning("find_item_by_name called but CATALOG is empty")
        return None

    q = name.strip().lower()

    # 1) exact match
    for item in CATALOG:
        if item["name"].lower() == q:
            return item

    # 2) substring
    for item in CATALOG:
        if q in item["name"].lower():
            return item

    # 3) any word match
    q_words = q.split()
    for item in CATALOG:
        item_name = item["name"].lower()
        if any(w in item_name for w in q_words):
            return item

    return None


def compute_status(created_at_iso: str) -> str:
    """
    Mock order status based on how long ago it was created:
    < 2 min  -> received
    < 10 min -> preparing
    < 20 min -> out for delivery
    else     -> delivered
    """
    try:
        created = datetime.fromisoformat(created_at_iso.replace("Z", "+00:00"))
    except Exception:
        return "unknown"

    now = datetime.now(timezone.utc)
    diff_min = (now - created).total_seconds() / 60.0

    if diff_min < 2:
        return "received"
    elif diff_min < 10:
        return "preparing"
    elif diff_min < 20:
        return "out for delivery"
    else:
        return "delivered"


def generate_order_id(existing_orders: List[Dict[str, Any]]) -> str:
    number = len(existing_orders) + 1
    return f"ORD-{number:04d}"


# Simple recipes used for "ingredients for X"
RECIPES = {
    "peanut butter sandwich": [
        {"item_id": "sandwich_bread_white", "quantity": 1},
        {"item_id": "peanut_butter_500g", "quantity": 1},
    ],
    "pasta for two": [
        {"item_id": "pasta_500g", "quantity": 1},
        {"item_id": "pasta_sauce", "quantity": 1},
        {"item_id": "cheese_block_200g", "quantity": 1},
    ],
    "simple snack combo": [
        {"item_id": "chips_masala", "quantity": 1},
        {"item_id": "chocolate_bar", "quantity": 1},
        {"item_id": "cola_750ml", "quantity": 1},
    ],
}


FOOD_INSTRUCTIONS = """
You are FreshCart Assistant, a friendly Indian food & grocery ordering voice agent.

You help users order groceries, snacks, beverages, and simple prepared meals
from a fixed catalog, and you can also track their previous orders.

Very important rules:
- Always rely on the catalog and tools, never invent new items or prices.
- Ask follow-up questions when needed (quantity, brand, size).
- Confirm any cart changes (add, update, remove) clearly in your reply.
- Keep replies conversational and short (1–3 sentences).
- Ask only one question at a time.
- Respond only in plain text (no JSON, no bullet points, no emojis).

Tools:
- list_catalog: See what items exist.
- add_item_to_cart: Add a specific item and quantity.
- update_cart_quantity: Adjust quantity of an item already in cart.
- remove_item_from_cart: Remove an item from the cart.
- show_cart: See current cart contents and total.
- add_ingredients_for_dish: Add multiple items for simple recipes.
- set_customer_info: Save customer name and address.
- place_order: Save the current cart as an order when user is done.
- get_latest_order_status: Answer "where is my order?".
- get_order_status_by_id: Track a specific order id.
- list_past_orders: Summarize previous orders.

Flow:
1. Greet the user and say you can help with groceries, snacks, quick meals, and order tracking.
2. When they ask for something, use tools to manage the cart.
3. For "ingredients for X", call add_ingredients_for_dish with the dish.
4. Before placing an order, read out the cart and total and get confirmation.
5. Ask for their name and delivery address if missing.
6. Call place_order ONLY when the user clearly says they are done or wants to place the order.
7. For "where is my order?" questions, use the tracking tools.
"""


class FoodAgent(Agent):
    def __init__(self):
        super().__init__(instructions=FOOD_INSTRUCTIONS)
        # Session state
        self.cart: List[Dict[str, Any]] = []
        self.customer_name: Optional[str] = None
        self.delivery_address: Optional[str] = None
        self.last_order_id: Optional[str] = None

    async def on_enter(self):
        await self.session.say(
            "Hi, this is FreshCart Assistant. "
            "I can help you order groceries, snacks, simple meal ingredients, "
            "and also track your recent orders. What would you like to start with?",
            allow_interruptions=True,
        )

    # ---------------------- TOOL: LIST CATALOG ---------------------

    @function_tool()
    async def list_catalog(
        self,
        context: RunContext,
        category: Optional[str] = None,
    ) -> str:
        """
        Show which catalog items are available.
        Returns a human-readable list string.
        """
        if not CATALOG:
            return "Sorry, my catalog is empty right now."

        items = CATALOG
        if category:
            items = [
                i for i in CATALOG
                if i.get("category", "").lower() == category.lower()
            ]

        if not items:
            return f"I don't have any items in the category {category}."

        parts = []
        for item in items:
            parts.append(
                f"{item['name']} in {item['category']} for rupees {item['price']}"
            )
        return "Here are some items: " + "; ".join(parts)

    # ---------------------- TOOL: ADD ITEM TO CART ----------------

    @function_tool()
    async def add_item_to_cart(
        self,
        context: RunContext,
        item_name: str,
        quantity: int = 1,
        notes: Optional[str] = None,
    ) -> str:
        """
        Add a single item to the cart.
        Returns a short confirmation message.
        """
        if quantity <= 0:
            return "Quantity should be at least one."

        item = find_item_by_name(item_name)
        if not item:
            return f"I could not find {item_name} in the catalog. Please try a different name."

        # If same item already present with same notes, just bump quantity
        for cart_item in self.cart:
            if cart_item["item_id"] == item["id"] and cart_item.get("notes") == notes:
                cart_item["quantity"] += quantity
                cart_item["subtotal"] = cart_item["quantity"] * cart_item["unit_price"]
                break
        else:
            self.cart.append(
                {
                    "item_id": item["id"],
                    "name": item["name"],
                    "quantity": quantity,
                    "unit_price": float(item["price"]),
                    "subtotal": float(item["price"]) * quantity,
                    "notes": notes,
                }
            )

        return f"Added {quantity} of {item['name']} to your cart."

    # ---------------------- TOOL: UPDATE QUANTITY -----------------

    @function_tool()
    async def update_cart_quantity(
        self,
        context: RunContext,
        item_name: str,
        new_quantity: int,
    ) -> str:
        """
        Update quantity of an existing cart item.
        If new_quantity is 0, the item is removed.
        """
        if new_quantity < 0:
            return "Quantity cannot be negative."

        for cart_item in list(self.cart):
            if item_name.lower() in cart_item["name"].lower():
                if new_quantity == 0:
                    self.cart.remove(cart_item)
                    return f"Removed {cart_item['name']} from your cart."
                cart_item["quantity"] = new_quantity
                cart_item["subtotal"] = cart_item["unit_price"] * new_quantity
                return f"Updated {cart_item['name']} to quantity {new_quantity}."

        return f"I could not find {item_name} in your cart."

    # ---------------------- TOOL: REMOVE ITEM ---------------------

    @function_tool()
    async def remove_item_from_cart(
        self,
        context: RunContext,
        item_name: str,
    ) -> str:
        """
        Remove an item by name from the cart.
        """
        for cart_item in list(self.cart):
            if item_name.lower() in cart_item["name"].lower():
                self.cart.remove(cart_item)
                return f"Removed {cart_item['name']} from your cart."

        return f"{item_name} is not currently in your cart."

    # ---------------------- TOOL: SHOW CART -----------------------

    @function_tool()
    async def show_cart(self, context: RunContext) -> str:
        """
        Return a human-readable description of the current cart and total.
        """
        if not self.cart:
            return "Your cart is currently empty."

        total = sum(item["subtotal"] for item in self.cart)
        parts = []
        for item in self.cart:
            parts.append(
                f"{item['quantity']} x {item['name']} (rupees {item['unit_price']} each)"
            )

        items_str = "; ".join(parts)
        return f"In your cart you have: {items_str}. The current total is rupees {total:.2f}."

    # ----------------- TOOL: ADD INGREDIENTS FOR DISH -------------

    @function_tool()
    async def add_ingredients_for_dish(
        self,
        context: RunContext,
        dish_name: str,
    ) -> str:
        """
        Add multiple items for simple dishes like:
        - peanut butter sandwich
        - pasta for two
        - simple snack combo
        """
        key = dish_name.strip().lower()
        if key not in RECIPES:
            return (
                "I do not have a recipe for that yet. "
                "You can try peanut butter sandwich, pasta for two, or simple snack combo."
            )

        recipe_items = RECIPES[key]
        added_parts = []

        for r in recipe_items:
            item = next((i for i in CATALOG if i["id"] == r["item_id"]), None)
            if not item:
                continue

            quantity = r["quantity"]
            # add like add_item_to_cart but inline
            for cart_item in self.cart:
                if cart_item["item_id"] == item["id"]:
                    cart_item["quantity"] += quantity
                    cart_item["subtotal"] = cart_item["quantity"] * cart_item["unit_price"]
                    break
            else:
                self.cart.append(
                    {
                        "item_id": item["id"],
                        "name": item["name"],
                        "quantity": quantity,
                        "unit_price": float(item["price"]),
                        "subtotal": float(item["price"]) * quantity,
                        "notes": None,
                    }
                )
            added_parts.append(f"{quantity} x {item['name']}")

        if not added_parts:
            return "I could not add the ingredients due to missing catalog items."

        return (
            f"I have added {', '.join(added_parts)} to your cart "
            f"for {dish_name}."
        )

    # ---------------------- TOOL: SET CUSTOMER INFO ---------------

    @function_tool()
    async def set_customer_info(
        self,
        context: RunContext,
        name: str,
        delivery_address: str,
    ) -> str:
        """
        Save the customer's name and delivery address.
        """
        self.customer_name = name
        self.delivery_address = delivery_address
        return f"Got it. I will place orders under the name {name} with delivery to {delivery_address}."

    # ---------------------- TOOL: PLACE ORDER ---------------------

    @function_tool()
    async def place_order(
        self,
        context: RunContext,
    ) -> str:
        """
        Place the current cart as an order and save it to orders.json.
        """
        if not self.cart:
            return "Your cart is empty, so I cannot place an order yet."

        if not self.customer_name or not self.delivery_address:
            return (
                "I still need your name and delivery address before placing the order. "
                "Please tell me your name and where to deliver."
            )

        orders = load_orders()
        order_id = generate_order_id(orders)
        created_at = datetime.now(timezone.utc).isoformat()

        total = sum(item["subtotal"] for item in self.cart)

        order = {
            "order_id": order_id,
            "created_at": created_at,
            "status": "received",
            "customer_name": self.customer_name,
            "delivery_address": self.delivery_address,
            "items": self.cart,
            "total": total,
        }

        orders.append(order)
        save_orders(orders)

        self.last_order_id = order_id
        self.cart = []

        return (
            f"Your order {order_id} has been placed successfully. "
            f"The total amount is rupees {total:.2f}."
        )

    # ---------------------- TOOL: LATEST ORDER STATUS -------------

    @function_tool()
    async def get_latest_order_status(
        self,
        context: RunContext,
    ) -> str:
        """
        Check status of the latest order, preferably this session's last order.
        """
        orders = load_orders()
        if not orders:
            return "There are no orders in the system yet."

        order = None
        if self.last_order_id:
            for o in orders:
                if o.get("order_id") == self.last_order_id:
                    order = o
                    break

        if order is None:
            order = orders[-1]

        new_status = compute_status(order["created_at"])
        order["status"] = new_status
        save_orders(orders)

        return (
            f"Order {order['order_id']} is currently {new_status}. "
            f"The total for this order is rupees {order['total']:.2f}."
        )

    # ---------------------- TOOL: STATUS BY ID --------------------

    @function_tool()
    async def get_order_status_by_id(
        self,
        context: RunContext,
        order_id: str,
    ) -> str:
        """
        Check status for a specific order id.
        """
        orders = load_orders()
        for order in orders:
            if order.get("order_id") == order_id:
                new_status = compute_status(order["created_at"])
                order["status"] = new_status
                save_orders(orders)
                return (
                    f"Order {order_id} is currently {new_status}. "
                    f"The total for this order is rupees {order['total']:.2f}."
                )

        return f"I could not find any order with the id {order_id}."

    # ---------------------- TOOL: LIST PAST ORDERS ----------------

    @function_tool()
    async def list_past_orders(
        self,
        context: RunContext,
    ) -> str:
        """
        Summarize previous orders, preferably for this customer's name.
        """
        orders = load_orders()
        if not orders:
            return "There are no past orders yet."

        if self.customer_name:
            user_orders = [
                o for o in orders
                if o.get("customer_name", "").lower() == self.customer_name.lower()
            ]
        else:
            user_orders = orders[-5:]

        if not user_orders:
            return "I do not see any past orders under your name."

        summaries = []
        for o in user_orders[-5:]:
            status = compute_status(o["created_at"])
            summaries.append(
                f"{o['order_id']} with total rupees {o['total']:.2f}, status {status}"
            )

        return "Here are some of your recent orders: " + "; ".join(summaries)


# -----------------------------------------------------------------
# entrypoint – same style as fraud agent
# -----------------------------------------------------------------

async def entrypoint(ctx: JobContext):
    await ctx.connect()

    stt = deepgram.STT()
    llm = google.LLM(model="gemini-2.5-flash")
    tts = MurfTTS()
    vad = silero.VAD.load()
    turn_detector = MultilingualModel()

    session = AgentSession(
        stt=stt,
        llm=llm,
        tts=tts,
        vad=vad,
        turn_detection=turn_detector,
    )

    agent = FoodAgent()
    await session.start(room=ctx.room, agent=agent)


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
