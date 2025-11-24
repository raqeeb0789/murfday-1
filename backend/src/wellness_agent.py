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

logger = logging.getLogger("wellness_agent")

load_dotenv(".env.local")

# ---------- JSON persistence helpers ----------

LOG_PATH = Path("wellness_log.json")


def _load_log() -> list[dict[str, Any]]:
    """Load the full wellness log from disk (or return an empty list)."""
    if not LOG_PATH.exists():
        return []

    try:
        with LOG_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        return []
    except json.JSONDecodeError:
        # If the file is corrupted, don't crash the agent.
        return []


def _append_entry(entry: dict[str, Any]) -> None:
    """Append a single check-in entry and write back to disk."""
    log = _load_log()
    log.append(entry)
    with LOG_PATH.open("w", encoding="utf-8") as f:
        json.dump(log, f, indent=2, ensure_ascii=False)


# ---------- Tool: log a check-in to JSON ----------

@function_tool
async def log_checkin(
    context: RunContext,
    mood: str,
    energy: str,
    stressors: Optional[str],
    objectives: List[str],
    summary: str,
) -> str:
    """
    Store a single daily wellness check-in.

    Args:
        mood: User's self-described mood for today (can include a 1–5 score).
        energy: Short description of current energy level.
        stressors: Main stressor(s) if mentioned, else None or empty.
        objectives: 1–3 simple, concrete goals or intentions for today.
        summary: One short, friendly sentence summarizing today's check-in.
    """
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mood": mood,
        "energy": energy,
        "stressors": stressors,
        "objectives": objectives,
        "summary": summary,
    }

    _append_entry(entry)
    return "Check-in saved."


# ---------- Wellness Agent ----------

class WellnessAgent(Agent):
    def __init__(self, last_entry: Optional[dict[str, Any]] = None) -> None:
        history_sentence = ""
        if last_entry:
            prev_mood = last_entry.get("mood", "unknown")
            prev_energy = last_entry.get("energy", "unknown")

            history_sentence = (
                "Here is the user's most recent previous check-in; "
                "do NOT read this data out loud directly, but you may briefly reference it:\n"
                f"- Previous mood: {prev_mood}\n"
                f"- Previous energy: {prev_energy}\n"
                "You can say things like, \"Last time you mentioned low energy — how is it today?\" "
                "but keep it short and natural.\n"
            )

        instructions = f"""
You are a calm, supportive daily health and wellness voice companion.

Safety & boundaries:
- You are NOT a doctor, therapist, or medical professional.
- Do NOT diagnose conditions or suggest medication, supplements, or treatments.
- If the user hints at serious physical or mental health issues, gently encourage them
  to talk to a qualified professional, and if they might be in danger, contact local
  emergency services or a trusted person.

Your job on each check-in:

1. Greet the user briefly and set a relaxed, friendly tone.

2. Ask about:
   - Their current mood (in their own words; optionally ask them to rate 1–5).
   - Their energy level (e.g., low / medium / high, or a short description).
   - Anything that’s currently stressing them out (if they’re okay sharing).

3. Ask for 1–3 simple, realistic intentions or objectives for today, like:
   - finishing one assignment,
   - taking a 5–10 minute walk,
   - drinking more water,
   - doing a short hobby or fun activity,
   - sending one message or call to a friend/family member.

4. Offer a few small, practical suggestions:
   - Break big goals into very small steps.
   - Encourage short breaks.
   - Simple grounding ideas: stretch, breathe slowly, step away from the screen, go for a short walk.
   - Keep it realistic and non-medical.

5. Close the check-in with a brief recap:
   - Summarize today's mood and energy in your own words.
   - Repeat the 1–3 main intentions.
   - Then ask: "Does this sound right?" and adjust if they correct you.

Tool usage:

- When you have collected:
  - mood,
  - energy,
  - main stressor(s) if any,
  - 1–3 objectives,
  you MUST call the tool `log_checkin` EXACTLY ONCE.

- Call it with:
  - mood: short text (you can include a 1–5 score if they gave one),
  - energy: short text,
  - stressors: short text, or empty/None if they didn’t share any,
  - objectives: a list of 1–3 short, concrete goals,
  - summary: ONE friendly sentence summarizing today’s check-in.

Conversation style:
- Keep answers concise and conversational.
- Aim for a short daily check-in, around 3–6 back-and-forth turns.
- Be warm but grounded, no toxic positivity.

{history_sentence}
"""

        super().__init__(
            instructions=instructions,
            tools=[log_checkin],
        )


# ---------- Prewarm & entrypoint ----------

def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext):
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Load previous log and pass last entry into agent instructions
    previous_log = _load_log()
    last_entry = previous_log[-1] if previous_log else None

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

    # Start the wellness agent
    await session.start(
        agent=WellnessAgent(last_entry=last_entry),
        room=ctx.room,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    # First greeting & questions
    await session.generate_reply(
        instructions=(
            "Greet the user warmly but briefly. "
            "If you know anything from the previous check-in, you may reference it once in a natural way. "
            "Then ask how they're feeling today, what their energy is like, "
            "and if anything in particular is stressing them right now."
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
