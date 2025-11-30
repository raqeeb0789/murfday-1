from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from day9_commerce_catalog import list_products, create_order, get_last_order
import re
import uuid

app = FastAPI(title="Voice ACP API")

# In-memory session state to remember last product list per session
SESSION_STATE: Dict[str, Dict[str, Any]] = {}

class VoiceQuery(BaseModel):
    sessionId: Optional[str] = None
    transcript: str


def parse_max_price(text: str) -> Optional[int]:
    m = re.search(r"under\s*(\d{2,6})", text)
    if m:
        try:
            return int(m.group(1))
        except ValueError:
            return None
    return None


def parse_category(text: str) -> Optional[str]:
    text = text.lower()
    if "hoodie" in text:
        return "hoodie"
    if "t-shirt" in text or "tshirt" in text or "tee" in text or "t shirt" in text:
        return "tshirt"
    if "mug" in text or "cup" in text:
        return "mug"
    return None


def parse_ordinal(text: str) -> Optional[int]:
    # look for "first", "second", or explicit number
    text = text.lower()
    if "first" in text:
        return 1
    if "second" in text:
        return 2
    if "third" in text:
        return 3
    m = re.search(r"number\s*(\d+)", text)
    if m:
        try:
            return int(m.group(1))
        except ValueError:
            return None
    m2 = re.search(r"(\d+)(?:st|nd|rd|th)?\b", text)
    if m2:
        try:
            return int(m2.group(1))
        except ValueError:
            return None
    return None


@app.post("/voice-query")
async def voice_query(q: VoiceQuery):
    session_id = q.sessionId or str(uuid.uuid4())
    text = q.transcript.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Empty transcript")

    # Normalize
    t = text.lower()

    # Intent: list products
    if any(w in t for w in ["show", "have", "do you have", "looking for", "list", "any"])):
        category = parse_category(t)
        max_price = parse_max_price(t)
        filters = {}
        if category:
            filters["category"] = category
        if max_price:
            filters["max_price"] = max_price
        results = list_products(filters or None)
        # Save results to session state for referential ordering
        SESSION_STATE[session_id] = {"last_list": results}
        if not results:
            reply = "I couldn't find any matching products."
            return {"sessionId": session_id, "reply": reply, "action": "list", "results": []}
        # Format a short spoken reply summarizing top 3
        top = results[:3]
        lines = []
        for i, p in enumerate(top, start=1):
            img_note = "has an image" if p.get("image") else "no image"
            lines.append(f"Number {i}: {p.get('name')}, {p.get('price')} {p.get('currency')}, and this {img_note}.")
        reply = " ".join(lines)
        return {"sessionId": session_id, "reply": reply, "action": "list", "results": top}

    # Intent: last order
    if any(w in t for w in ["last order", "what did i buy", "what did i just buy", "recent order"])):
        last = get_last_order()
        if not last:
            return {"sessionId": session_id, "reply": "You have no orders yet.", "action": "last_order", "order": None}
        # Summarize
        items = last.get("items", [])
        lines = [f"{it.get('quantity')} × {it.get('name')}" for it in items]
        reply = f"Your last order {last.get('id')} contained: {', '.join(lines)}. Total {last.get('total')} {last.get('currency')}."
        return {"sessionId": session_id, "reply": reply, "action": "last_order", "order": last}

    # Intent: buy / create order
    if any(w in t for w in ["buy", "i'll buy", "i will buy", "purchase", "add to cart", "order"])):
        # determine which product from session last_list
        state = SESSION_STATE.get(session_id, {})
        last_list = state.get("last_list", [])
        ordinal = parse_ordinal(t)
        chosen = None
        if ordinal and last_list and 1 <= ordinal <= len(last_list):
            chosen = last_list[ordinal - 1]
        else:
            # try to match by name fragment
            for p in last_list:
                if p.get("name") and p.get("name").lower() in t:
                    chosen = p
                    break
        # fallback: search catalog by category/name
        if not chosen:
            category = parse_category(t)
            results = list_products({"category": category} if category else None)
            if results:
                chosen = results[0]

        if not chosen:
            return {"sessionId": session_id, "reply": "I couldn't determine which product you want to buy. Please say the number or name.", "action": "clarify"}

        # quantity parse
        qty = 1
        m = re.search(r"(\d+)\s*(?:pieces|pcs|items|quantity|qty)?", t)
        if m:
            try:
                qty = int(m.group(1))
            except ValueError:
                qty = 1

        # size/color parsing could be added; skip for now
        line_items = [{"product_id": chosen.get("id"), "quantity": qty}]
        order = create_order(line_items)
        reply = f"Order placed: {order.get('id')}. {qty} × {chosen.get('name')}. Total {order.get('total')} {order.get('currency')}."
        return {"sessionId": session_id, "reply": reply, "action": "order", "order": order}

    # Default fallback
    return {"sessionId": session_id, "reply": "Sorry, I didn't understand. You can ask me to show products or say 'I'll buy the second hoodie'.", "action": "unknown"}
