import logging
from dotenv import load_dotenv

from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    WorkerOptions,
    cli,
)

from livekit.plugins import deepgram, silero, google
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

    async def on_enter(self):
        """
        Called at the beginning of the session.
        Similar to your food agent's on_enter.
        """
        await self.session.say(
            "Welcome, traveler, to a world of dragons and magic. "
            "I am your Game Master. "
            "First, tell me your character's name and what kind of hero you want to be. "
            "Are you a warrior, a mage, a rogue, or something else?",
            allow_interruptions=True,
        )

# ---------------------------------------------------------------------
# ENTRYPOINT — MATCHES YOUR DAY 7 STYLE
# ---------------------------------------------------------------------

async def entrypoint(ctx: JobContext):
    await ctx.connect()

    # Same LiveKit plugin setup as your DAY 7 agent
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

    agent = GameMasterAgent()

    await session.start(room=ctx.room, agent=agent)

if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            worker_name="day8-voice-game-master",
        )
    )
