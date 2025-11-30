import logging
import traceback
from typing import Optional, List, Dict, Any

from dotenv import load_dotenv

from livekit import agents  # new-style LiveKit CLI

from livekit.agents import (
    Agent,
    AgentSession,
    function_tool,
)
import os

from livekit.plugins import deepgram, silero, google, anthropic
from livekit.plugins.turn_detector.multilingual import MultilingualModel
from livekit.plugins import openai  # OpenAI plugin (works with tools)

_HAS_ANTHROPIC = True  # Anthropic now a required dependency

from livekit.agents._exceptions import APIStatusError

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
) -> List[Dict[str, Any]]:
    """
    Browse the product catalog.

    Args:
        category: e.g. "mug", "tshirt", "hoodie"
        max_price: max price in INR
        color: e.g. "black", "blue"
        size: requested size (echoed back later)
        search: free-text search in name/description

    Returns:
        List of product dicts from the catalog.
    """
    filters = {
        "category": category,
        "max_price": max_price,
        "color": color,
        "size": size,
        "search": search,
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
def tool_get_last_order() -> Optional[Dict[str, Any]]:
    """
    Return the most recent order, or null if none exist.
    """
    return get_last_order()


# ---------------------------------------------------------------------
# SYSTEM PROMPT
# ---------------------------------------------------------------------

SYSTEM_PROMPT = """
You are a voice-based shopping assistant for a tiny e-commerce store.

You MUST:
- Help the user explore a small catalog of mugs, t-shirts, and hoodies.
- Use ONLY the provided tools to access products and orders.
- Never invent products or prices.

TOOLS:
- Use tool_list_products to browse/filter:
    * by category: "mug", "tshirt", "hoodie"
    * by max_price (INR)
    * by color, size, or keyword search.
- Use tool_create_order to create an order once the user clearly picked an item.
- Use tool_get_last_order when the user asks about their most recent purchase
  (e.g. "What did I just buy?").

CONVERSATION:
- Keep answers short, friendly, and clear.
- Always say product NAME and PRICE when you recommend something.
- If the user says "the second hoodie" or "the first mug":
    * Map that to the list you just showed.
    * Confirm the name before creating the order.

No real payment is involved; just simulate the order creation.
Prices are in INR.
"""


# ---------------------------------------------------------------------
# ENTRYPOINT / AGENT SETUP
# ---------------------------------------------------------------------

async def entrypoint(ctx: agents.JobContext):
    logger.info("Starting Day 9 – E-commerce Voice Agent (provider-selecting LLM)")

    # Connect to LiveKit room
    await ctx.connect()

    # Choose LLM provider with fallback chain. Preference order:
    # 1) Local Ollama (free, runs on your machine) - PRIMARY
    # 2) Anthropic (Claude) if ANTHROPIC_API_KEY is set and has credits
    # 3) OpenAI if OPENAI_API_KEY is valid
    # 4) Google Gemini as final fallback
    def get_llm_providers():
        """Return a list of LLM providers in order of preference."""
        providers = []
        
        # Ollama local LLM (FREE - runs on your machine, no API key needed)
        # Make sure Ollama is running: ollama serve
        # And pull a model: ollama pull mistral (or ollama pull llama2)
        providers.append({
            "name": "Ollama (Local)",
            "llm": openai.LLM(
                model=os.getenv("OLLAMA_MODEL", "mistral"),
                base_url="http://localhost:11434/v1",  # Ollama local endpoint
                api_key="ollama",  # Dummy key, Ollama doesn't need it
                temperature=0.4,
            ),
            "model": os.getenv("OLLAMA_MODEL", "mistral"),
        })
        
        # Anthropic / Claude (if available and has credits)
        if _HAS_ANTHROPIC and os.getenv("ANTHROPIC_API_KEY"):
            providers.append({
                "name": "Anthropic",
                "llm": anthropic.LLM(
                    model=os.getenv("ANTHROPIC_MODEL", "claude-2.1"),
                    api_key=os.getenv("ANTHROPIC_API_KEY"),
                    temperature=0.4,
                ),
                "model": os.getenv("ANTHROPIC_MODEL", "claude-2.1"),
            })

        # OpenAI (if OPENAI_API_KEY is set)
        if os.getenv("OPENAI_API_KEY"):
            providers.append({
                "name": "OpenAI",
                "llm": openai.LLM(
                    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                    temperature=0.4,
                ),
                "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            })

        # Google Gemini (fallback)
        if os.getenv("GOOGLE_API_KEY"):
            providers.append({
                "name": "Google",
                "llm": google.LLM(
                    model=os.getenv("GOOGLE_MODEL", "gemini-1.5-mini"),
                    api_key=os.getenv("GOOGLE_API_KEY"),
                    temperature=0.4,
                ),
                "model": os.getenv("GOOGLE_MODEL", "gemini-1.5-mini"),
            })
        
        return providers

    providers = get_llm_providers()
    llm = providers[0]["llm"] if providers else None
    provider_info = providers[0] if providers else {"name": "Unknown", "model": "Unknown"}
    logger.info("Selected LLM provider=%s model=%s (fallback chain has %d providers)", 
                provider_info["name"], provider_info["model"], len(providers))

    # Voice stack (matching your imports)
    session = AgentSession(
        llm=llm,
        stt=deepgram.STT(),         # Deepgram STT
        tts=google.TTS(),           # Google TTS (faster, more stable than Murf)
        vad=silero.VAD.load(),      # Silero VAD (correct new API)
        turn_detection=MultilingualModel(),
    )

    # Agent with tools + instructions
    agent = Agent(
        instructions=SYSTEM_PROMPT,
        tools=[tool_list_products, tool_create_order, tool_get_last_order],
    )

    # Start the session with automatic fallback on provider errors.
    # If the first provider fails with NOT_FOUND (404), try the next provider in the chain.
    last_error = None
    for idx, provider_info in enumerate(providers):
        try:
            logger.info("Attempting to start session with provider %d/%d: %s", 
                       idx + 1, len(providers), provider_info["name"])
            
            # Re-create session with current provider's LLM
            # Using Google TTS (faster, more stable) instead of Murf
            session = AgentSession(
                llm=provider_info["llm"],
                stt=deepgram.STT(),
                tts=google.TTS(),
                vad=silero.VAD.load(),
                turn_detection=MultilingualModel(),
            )
            
            logger.info("Session object created, starting session with provider: %s", provider_info["name"])
            await session.start(room=ctx.room, agent=agent)
            logger.info("Session started successfully with provider: %s", provider_info["name"])
            return  # Success, exit
            
        except Exception as e:
            last_error = e
            error_code = getattr(e, 'status_code', 'unknown')
            error_type = type(e).__name__
            
            logger.error("Provider %s failed with %s (code %s). Traceback:\n%s", 
                        provider_info["name"], error_type, error_code, traceback.format_exc())
            
            # Special handling for DuplexClosed (IPC subprocess issue on Windows)
            if "DuplexClosed" in error_type or "duplex" in str(e).lower():
                logger.warning("IPC/subprocess communication error detected (Windows known issue). "
                              "Inference subprocess may have crashed. Check model downloads and memory.")
            
            # If 404 NOT_FOUND, try next provider
            if error_code == 404:
                logger.warning("Provider %s returned 404 (NOT_FOUND), trying next provider.", 
                              provider_info["name"])
                continue
            
            # For other errors (429, 401, 403), log and try next
            logger.warning("Provider %s error (code %s), trying next provider.", 
                          provider_info["name"], error_code)
            continue
    
    # All providers failed
    logger.error("All LLM providers failed. Last error type: %s, message: %s", 
                type(last_error).__name__, last_error)
    try:
        await ctx.room.send_text("Sorry — all LLM providers are unavailable. Please try again later.")
    except Exception:
        logger.debug("Failed to notify room about provider failure")


# ---------------------------------------------------------------------
# CLI glue (dev / start / console commands)
# ---------------------------------------------------------------------

if __name__ == "__main__":
    agents.cli.run_app(
        agents.WorkerOptions(
        entrypoint_fnc=entrypoint,
    ))
