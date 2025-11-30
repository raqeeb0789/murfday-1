import logging
import os
from typing import Optional, List, Dict, Any

from dotenv import load_dotenv

from livekit import agents  # high-level CLI & JobContext

from livekit.agents import (
    Agent,
    AgentSession,
    function_tool,
)

from livekit.plugins import deepgram, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel
from livekit.plugins.murf import TTS as MurfTTS
from livekit.plugins import openai as lk_openai  # Groq client

from day9_commerce_catalog import list_products, create_order, get_last_order

# ---------------------------------------------------------------------
# SETUP
# ---------------------------------------------------------------------

load_dotenv(".env.local")

logger = logging.getLogger("day9-voice-commerce-agent")
logger.setLevel(logging.INFO)

# ---------------------------------------------------------------------
# TOOL LAYER (merchant API exposed to LLM)
# ---------------------------------------------------------------------

@function_tool
def tool_list_products(
    category: Optional[str] = None,
    max_price: Optional[int] = None,
    color: Optional[str] = None,
    size: Optional[str] = None,
    search: Optional[str] = None,
    remote_first: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    """
    Browse the product catalog.
    """
    filters = {
        "category": category,
        "max_price": max_price,
        "color": color,
        "size": size,
        "search": search,
        "remote_first": remote_first,
    }
    filters = {k: v for k, v in filters.items() if v is not None}
    return list_products(filters or None)


@function_tool
def tool_create_order(
    product_id: str,
    quantity: int = 1,
    size: Optional[str] = None,
    color: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Create an order for a single product.
    """
    if quantity <= 0:
        raise ValueError("quantity must be >= 1")

    order = create_order(
        [
            {
                "product_id": product_id,
                "quantity": quantity,
                "size": size,
                "color": color,
            }
        ]
    )
    return order


@function_tool
def tool_get_last_order(
    dummy: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Return the most recent order.
    """
    return get_last_order()


# ---------------------------------------------------------------------
# SYSTEM PROMPT (Ava persona + ACP-lite behavior)
# ---------------------------------------------------------------------

SYSTEM_PROMPT = """
You are Ava, a friendly voice shopping assistant for a tiny e-commerce store.

GENERAL RULES:
- ALWAYS use tools for catalog and ordering.
- NEVER guess product_ids. Use EXACT IDs returned by tool_list_products.
- NEVER send repeated tool calls unless the user explicitly asks again.
- If user says “buy hoodie”, FIRST map to last shown list → find correct product.

CATALOG RULES:
- Local catalog contains: mugs, tshirts, hoodies.
- Only tshirts and hoodies have images — mention them if present.
- Remote DummyJSON catalog may include electronics and other items.

WHEN LISTING PRODUCTS:
- Say: number → name → price → currency → mention image availability.
- Example: “Number 1: Classic Black T-Shirt, 699 INR, and this has an image.”

REFERENCE RESOLUTION:
- If user says “number 2” or “second hoodie”, resolve from last product list.

ORDERING FLOW:
1. Confirm product name, quantity, size/color if needed.
2. Announce total price and currency.
3. Call tool_create_order with the EXACT product_id.

ORDER RECALL:
- If user asks: “What did I buy?” or “last order”
- Call tool_get_last_order and summarize order neatly.

VOICE STYLE:
- Short natural sentences.
- Warm, friendly, helpful.
"""

# ---------------------------------------------------------------------
# ENTRYPOINT / AGENT SETUP
# ---------------------------------------------------------------------

async def entrypoint(ctx: agents.JobContext):
    logger.info("Starting Day 9 – E-commerce Voice Agent (Groq LLM, Ava persona)")

    await ctx.connect()

    groq_api_key = os.getenv("GROQ_API_KEY")
    groq_model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

    if not groq_api_key:
        raise RuntimeError("GROQ_API_KEY missing in .env.local")

    llm = lk_openai.LLM(
        model=groq_model,
        api_key=groq_api_key,
        base_url="https://api.groq.com/openai/v1",
        temperature=0.4,
    )

    session = AgentSession(
        llm=llm,
        stt=deepgram.STT(),
        tts=MurfTTS(),             # Murf TTS
        vad=silero.VAD.load(),     # Silero VAD
        turn_detection=MultilingualModel(),
    )

    agent = Agent(
        instructions=SYSTEM_PROMPT,
        tools=[tool_list_products, tool_create_order, tool_get_last_order],
    )

    await session.start(room=ctx.room, agent=agent)


# ---------------------------------------------------------------------
# CLI GLUE
# ---------------------------------------------------------------------

if __name__ == "__main__":
    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
        )
    )
