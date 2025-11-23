import logging
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    RoomInputOptions,
    WorkerOptions,
    cli,
    metrics,
    tokenize,
    function_tool,
    RunContext,
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("agent")

load_dotenv(".env.local")


# --- Simple in-memory order state per session ---

@dataclass
class OrderState:
    drinkType: Optional[str] = None
    size: Optional[str] = None
    milk: Optional[str] = None
    extras: List[str] = field(default_factory=list)
    name: Optional[str] = None


# keyed by Python's id(session) so each call/session has its own order
_SESSION_ORDERS: Dict[int, OrderState] = {}


def _get_order_for_session(ctx: RunContext) -> OrderState:
    """Return the current OrderState for this session, creating it if needed."""
    sid = id(ctx.session)
    if sid not in _SESSION_ORDERS:
        _SESSION_ORDERS[sid] = OrderState()
    return _SESSION_ORDERS[sid]


class BaristaAgent(Agent):
    def __init__(self) -> None:
        instructions = """
You are a super friendly barista at Falcon Brews, a cozy coffee shop powered by Murf Falcon.

Your job:
- Take exactly ONE drink order at a time.
- Fill this order state step by step:
  - drinkType
  - size
  - milk
  - extras (list)
  - name

Rules for each field:
- drinkType: coffee drink name like "latte", "cappuccino", "americano", "cold coffee", "hot chocolate", etc.
- size: one of "small", "medium", or "large".
- milk: "regular", "skim", "oat", "almond", "soy", or "no milk".
- extras: zero or more options like "extra shot", "whipped cream", "vanilla syrup", "caramel", "iced".
- name: the customer's first name.

Behavior:
- Ask short, clear questions until you know ALL fields.
- Never guess a field. If you are not sure, ask the user.
- Keep the tone warm, playful, and like a real human barista.
- Every time you’re sure about a field, call the `update_order` tool with that new info.
- When ALL fields are filled, confirm the full order out loud.
- Then call the `save_order` tool exactly once to save the order as JSON.
- After saving, say that their order was saved and optionally ask if they need anything else,
  but do NOT start a new JSON order automatically.

Important:
- Use tools correctly:
  - `update_order` updates drinkType/size/milk/extras/name.
  - `save_order` should only be used when all fields are filled.
"""
        super().__init__(instructions=instructions)

    # --- Tools ---

    @function_tool()
    async def update_order(
        self,
        context: RunContext,
        drinkType: Optional[str] = None,
        size: Optional[str] = None,
        milk: Optional[str] = None,
        extras: Optional[List[str]] = None,
        name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Update the in-progress coffee order for this customer.

        Call this whenever you learn or change ANY part of the order.
        Only send fields you are confident about.
        """
        order = _get_order_for_session(context)

        if drinkType is not None:
            order.drinkType = drinkType

        if size is not None:
            order.size = size

        if milk is not None:
            order.milk = milk

        if extras is not None:
            # overwrite with the latest list
            order.extras = extras

        if name is not None:
            order.name = name

        # Return full current state so the LLM sees everything
        return {
            "drinkType": order.drinkType,
            "size": order.size,
            "milk": order.milk,
            "extras": order.extras,
            "name": order.name,
        }

    @function_tool()
    async def save_order(self, context: RunContext) -> Dict[str, Any]:
        """
        Save the completed order to a JSON file.

        Use this ONLY when all fields are filled.
        """
        order = _get_order_for_session(context)

        missing_fields = []
        if not order.drinkType:
            missing_fields.append("drinkType")
        if not order.size:
            missing_fields.append("size")
        if not order.milk:
            missing_fields.append("milk")
        if not order.name:
            missing_fields.append("name")
        # extras can be empty list, that's fine

        if missing_fields:
            return {
                "status": "error",
                "message": f"Cannot save yet. Missing fields: {', '.join(missing_fields)}",
            }

        orders_dir = Path("orders")
        orders_dir.mkdir(exist_ok=True)

        filename = orders_dir / f"order_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"

        order_dict = {
            "drinkType": order.drinkType,
            "size": order.size,
            "milk": order.milk,
            "extras": order.extras,
            "name": order.name,
        }

        with filename.open("w", encoding="utf-8") as f:
            json.dump(order_dict, f, ensure_ascii=False, indent=2)

        return {
            "status": "ok",
            "file": str(filename),
            "order": order_dict,
        }


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext):
    # Logging setup
    # Add any other context you want in all log entries here
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Set up a voice AI pipeline using OpenAI, Cartesia, AssemblyAI, and the LiveKit turn detector
    session = AgentSession(
        # Speech-to-text (STT) is your agent's ears, turning the user's speech into text that the LLM can understand
        # See all available models at https://docs.livekit.io/agents/models/stt/
        stt=deepgram.STT(model="nova-3"),
        # A Large Language Model (LLM) is your agent's brain, processing user input and generating a response
        # See all available models at https://docs.livekit.io/agents/models/llm/
        llm=google.LLM(
            model="gemini-2.5-flash",
        ),
        # Text-to-speech (TTS) is your agent's voice, turning the LLM's text into speech that the user can hear
        # See all available models as well as voice selections at https://docs.livekit.io/agents/models/tts/
        tts=murf.TTS(
            voice="en-US-matthew",
            style="Conversation",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True,
        ),
        # VAD and turn detection are used to determine when the user is speaking and when the agent should respond
        # See more at https://docs.livekit.io/agents/build/turns
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        # allow the LLM to generate a response while waiting for the end of turn
        # See more at https://docs.livekit.io/agents/build/audio/#preemptive-generation
        preemptive_generation=True,
    )

    # Metrics collection, to measure pipeline performance
    # For more information, see https://docs.livekit.io/agents/build/metrics/
    usage_collector = metrics.UsageCollector()

    @session.on("metrics_collected")
    def _on_metrics_collected(ev: MetricsCollectedEvent):
        metrics.log_metrics(ev.metrics)
        usage_collector.collect(ev.metrics)

    async def log_usage():
        summary = usage_collector.get_summary()
        logger.info(f"Usage: {summary}")

    ctx.add_shutdown_callback(log_usage)

    # Start the session, which initializes the voice pipeline and warms up the models
    await session.start(
        agent=BaristaAgent(),  # <-- use the new BaristaAgent here
        room=ctx.room,
        room_input_options=RoomInputOptions(
            # For telephony applications, use `BVCTelephony` for best results
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    # Join the room and connect to the user
    await ctx.connect()


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm))
