import logging
from dotenv import load_dotenv

from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    WorkerOptions,
    cli,
    JobProcess,
    MetricsCollectedEvent,
    metrics,
    RoomInputOptions,
)

from livekit.plugins import deepgram, silero, google, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel
from livekit.plugins.murf import TTS as MurfTTS

# Use the same env loading style as Day 7
load_dotenv(".env.local")

logger = logging.getLogger("day8-voice-game-master")
logger.setLevel(logging.INFO)

# ---------------------------------------------------------------------
# DAY 8 – Game Master Instructions
# ---------------------------------------------------------------------

GM_INSTRUCTIONS = """
You are a Dungeons & Dragons-style Game Master (GM) running a voice-only,
single-player interactive adventure.

Universe:
- A fantasy world of dragons, magic, ancient ruins, and dangerous forests.
- Technology is medieval: swords, bows, potions, torches, spellbooks.

Tone:
- Adventurous, vivid, and a bit dramatic, but easy to understand.
- Light humor is okay, but the adventure should still feel exciting.

Your role:
- You describe scenes and challenges.
- You ask the player what they want to do after each situation.
- You NEVER take control of the hero; the player is the protagonist.

Gameplay rules:
- Speak in second person ("you walk", "you see").
- Keep responses short (3–6 sentences).
- Always end your turn with a question that prompts action.
- Move the story forward every turn.
- Remember the player's name, hero type, items, and past choices.

Start by:
1) Asking for the player's character name.
2) Asking what kind of hero they are (warrior, mage, rogue).
3) Begin an adventure in a village, forest, or tavern, giving them a situation to respond to.

Combat:
- No dice rolls.
- You decide outcomes secretly.
- Failure should cause setbacks, NOT instant death.

Very important:
- Always end with a question like "What do you do?"
- Never list options or menus.
"""

# ---------------------------------------------------------------------
# DAY 8 AGENT CLASS
# ---------------------------------------------------------------------

class GameMasterAgent(Agent):
    def __init__(self):
        super().__init__(instructions=GM_INSTRUCTIONS)


def prewarm(proc: JobProcess):
    """Prewarm VAD model for faster startup"""
    try:
        proc.userdata["vad"] = silero.VAD.load()
        logger.info("✓ VAD model loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load VAD model: {e}")
        raise


async def entrypoint(ctx: JobContext):
    """Main entrypoint for the Game Master agent"""
    
    # Set up logging context
    ctx.log_context_fields = {
        "room": ctx.room.name,
        "agent": "GameMaster",
    }
    
    logger.info("🎮 Initializing Game Master Agent...")

    try:
        # Initialize voice AI pipeline
        session = AgentSession(
            # Speech-to-text
            stt=deepgram.STT(model="nova-3"),
            # Language model
            llm=google.LLM(model="gemini-2.5-flash"),
            # Text-to-speech
            tts=MurfTTS(
                voice="en-US-matthew",
                style="Storytelling",
            ),
            # Voice activity detection and turn detection
            vad=ctx.proc.userdata.get("vad", silero.VAD.load()),
            turn_detection=MultilingualModel(),
            # Enable preemptive generation for better responsiveness
            preemptive_generation=True,
        )

        # Setup metrics collection
        usage_collector = metrics.UsageCollector()

        @session.on("metrics_collected")
        def _on_metrics_collected(ev: MetricsCollectedEvent):
            metrics.log_metrics(ev.metrics)
            usage_collector.collect(ev.metrics)

        async def log_usage():
            summary = usage_collector.get_summary()
            logger.info(f"Session Usage: {summary}")

        ctx.add_shutdown_callback(log_usage)

        logger.info("🎭 Starting Game Master session...")

        # Start the agent session
        await session.start(
            agent=GameMasterAgent(),
            room=ctx.room,
            room_input_options=RoomInputOptions(
                noise_cancellation=noise_cancellation.BVC(),
            ),
        )

        # Connect to the room
        await ctx.connect()
        logger.info("✓ Game Master connected and ready!")

    except Exception as e:
        logger.error(f"✗ Failed to start Game Master: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm,
        )
    )
