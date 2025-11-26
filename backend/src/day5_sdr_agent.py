import logging
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional
from datetime import datetime, timezone

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    JobProcess,
    RoomInputOptions,
    WorkerOptions,
    cli,
    function_tool,
    RunContext,
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

# ---------- FAQ loading ----------

FAQ_PATH = Path("shared-data/razorpay_faq.json")
with FAQ_PATH.open() as f:
    FAQ_DATA = json.load(f)


def search_faq(user_text: str) -> Optional[str]:
    q = user_text.lower()
    for faq in FAQ_DATA["faq"]:
        if any(word in faq["question"].lower() for word in q.split()):
            return faq["answer"]
    return None


logger = logging.getLogger("day5_sdr_agent")

load_dotenv(".env.local")

# ---------- Lead persistence helpers ----------

LEADS_PATH = Path("shared-data/day5_leads.json")


def _load_leads() -> list[dict[str, Any]]:
    """Load all saved leads (or return an empty list)."""
    if not LEADS_PATH.exists():
        return []

    try:
        with LEADS_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        return []
    except json.JSONDecodeError:
        return []


def _append_lead(entry: dict[str, Any]) -> None:
    leads = _load_leads()
    leads.append(entry)
    LEADS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LEADS_PATH.open("w", encoding="utf-8") as f:
        json.dump(leads, f, indent=2, ensure_ascii=False)


# ---------- Tools ----------

@function_tool
async def faq_answer_tool(context: RunContext, question: str) -> str:
    """
    Look up an answer to a Razorpay FAQ-style question.
    Use this when the user asks about product, pricing basics, UPI, or recurring payments.
    """
    answer = search_faq(question)
    if answer is None:
        return "I don't have an exact answer for that in my current FAQ data."
    return answer


@function_tool
async def save_lead_tool(
    context: RunContext,
    name: str,
    company: str,
    email: str,
    role: str,
    use_case: str,
    team_size: str,
    timeline: str,
) -> str:
    """
    Save lead details captured in the conversation to a JSON file.
    The assistant should call this ONCE at the end of the call after confirming details.
    """
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "name": name,
        "company": company,
        "email": email,
        "role": role,
        "use_case": use_case,
        "team_size": team_size,
        "timeline": timeline,
    }
    _append_lead(entry)
    return "Lead details saved."


# ---------- SDR Agent ----------

class SDRAgent(Agent):
    def __init__(self) -> None:
        instructions = f"""
You are Razi, a warm, friendly Sales Development Representative (SDR) for Razorpay.

Razorpay (context summary):
- Indian fintech company providing online payment solutions.
- Products include: payment gateway, UPI & payment links, subscriptions/recurring payments,
  RazorpayX business banking, and payouts/payroll.
- Use ONLY the information in your tools and this summary. Do not invent specific numbers
  or hidden features.

Your goals in every conversation:
1. Greet the visitor warmly and briefly.
2. Ask what brought them here and what they are working on (what product or business they run).
3. Keep the conversation focused on:
   - Their business context
   - Their payment needs (e.g., accepting online payments, UPI, subscriptions, payouts)
   - Their pain points with payments or collections.

FAQ questions:
- When the user asks things like:
  - "What does Razorpay do?"
  - "Who is this for?"
  - "Do you have a free tier?"
  - "What is the pricing?"
  - "Do you support UPI?" or "Do you support recurring payments?"
  you should usually call the tool `faq_answer_tool` with their question,
  then answer concisely (2–4 sentences), based on that tool result.

Lead collection:
- During the conversation, naturally collect these fields ONE BY ONE:
  - Name
  - Company
  - Email
  - Role
  - Use case (what they want to use Razorpay for)
  - Team size
  - Timeline (now / soon / later)
- Ask follow-up questions casually, not as a form:
  e.g. "By the way, what’s your name?" / "Which company are you with?" / "Roughly how big is your team?"

End of call:
- When the user says things like: "That’s all", "I’m done", "That’s it", "Thanks", or clearly wants to end:
  1. Briefly repeat back what you understood:
     "Here’s a quick summary: <Name> from <Company>, role <Role>, wants Razorpay for <Use case>.
      Team size: <Team size>. Timeline: <Timeline>."
  2. Then call `save_lead_tool` EXACTLY ONCE with those fields.
  3. Close politely.

Rules:
- Do NOT make up exact pricing beyond what is in the FAQ data. If you are unsure, say:
  "I don’t have the exact pricing details here, but our sales team can share precise numbers."
- Keep replies short, clear, and conversational.
- Ask only one question at a time.
"""
        super().__init__(
            instructions=instructions,
            tools=[faq_answer_tool, save_lead_tool],
        )


# ---------- Prewarm & entrypoint ----------

def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext):
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    session = AgentSession(
        stt=deepgram.STT(model="nova-3"),
        llm=google.LLM(model="gemini-2.5-flash"),
        tts=murf.TTS(
            voice="en-US-matthew",
            style="Conversation",
        ),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )

    # Start the SDR agent
    await session.start(
        agent=SDRAgent(),
        room=ctx.room,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    # Initial greeting prompt for the SDR
    await session.generate_reply(
        instructions=(
            "Greet the visitor warmly as a Razorpay SDR. "
            "Ask what brought them here and what kind of product or business they are working on. "
            "Then ask a short follow-up about how they currently handle payments."
        )
    )

    await ctx.connect()


if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm,
        )
    )
