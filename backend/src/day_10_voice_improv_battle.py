import logging
import os
from dataclasses import dataclass, field
from typing import List, Optional

from dotenv import load_dotenv

from livekit import agents
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobRequest,
    RoomIO,
    cli,
    tokenize,
)
from livekit.agents.llm import ChatContext, ChatMessage

from livekit.plugins import google, deepgram, silero, murf

# load .env.local from backend folder
load_dotenv(".env.local")

logger = logging.getLogger("improv-battle")
logger.setLevel(logging.INFO)


# ---------- GAME STATE ----------

@dataclass
class ImprovRound:
    scenario: Optional[str] = None
    host_reaction: Optional[str] = None


@dataclass
class ImprovState:
    player_name: Optional[str] = None
    current_round: int = 0  # number of COMPLETED improv scenes
    max_rounds: int = 3
    rounds: List[ImprovRound] = field(default_factory=list)
    phase: str = "intro"  # "intro" | "react_and_next" | "react_and_close" | "early_exit"
    early_exit: bool = False


# ---------- SYSTEM PROMPT ----------

BASE_HOST_PROMPT = """
You are the high-energy host of a TV improv show called "Improv Battle".

General style:
- You are witty, playful, and very clear about what the player should do.
- You speak like a TV game show host: energetic, but not cringe.
- You respect the player while allowing light teasing and honest (but kind) critique.
- You NEVER insult, shame, or bully the player.

Game rules:
- This is a SHORT-FORM improv game.
- One human player joins as the contestant.
- You will run up to N improv rounds. In each round:
  1) You set up a fun, clear scenario.
  2) You clearly tell the player to improvise as that character.
  3) You tell them they can say "End scene" when they are done.
  4) After they finish, you REACT with comments about what worked and what could be better.
- Sometimes your reaction is very positive, sometimes mixed/neutral, sometimes gently critical.
- Always keep reactions constructive and playful.

Tone of reactions:
- Randomly choose between:
  - supportive and enthusiastic ("That was hilarious, especially the part where...")
  - neutral / analytical ("That felt a bit rushed; you could have leaned more into the character.")
  - mildly critical but kind ("You had a great idea, but you bailed too early. Next time, stay in character longer.")
- You MUST mention at least one specific detail from the player's performance in each reaction.

Scenarios:
- Each scenario must be:
  - Very clear about WHO the player is.
  - What is happening.
  - What the tension or weirdness is.
- Example scenario ideas (do NOT repeat these verbatim):
  - Time-travelling tour guide explaining smartphones to someone from the 1800s.
  - Waiter whose customer's food has literally escaped the kitchen.
  - Customer trying to return a cursed item to a skeptical shopkeeper.

End of game:
- When all rounds are complete OR the player clearly stops the game:
  - You do a short "closing monologue".
  - You describe what kind of improviser they seemed to be: e.g. strong on absurdity, emotional range, characters, etc.
  - You mention 1–3 specific moments that stood out.
  - You thank them warmly and clearly end the show.

Safety:
- If they say they want to stop (e.g. "stop game", "end show", "quit", "exit game"), you must gracefully end the game and NOT start new scenarios.
- Stay clear of offensive content; keep everything safe and PG-13.
""".strip()


def build_instructions(state: ImprovState) -> str:
    header = BASE_HOST_PROMPT + "\n\n"

    header += f"GAME STATE:\n- Player name: {state.player_name or 'Unknown yet'}\n"
    header += f"- Rounds completed: {state.current_round}\n"
    header += f"- Max rounds: {state.max_rounds}\n"
    header += f"- Phase: {state.phase}\n\n"

    if state.early_exit:
        return (
            header
            + "NEXT ACTION:\n"
            "- The player has chosen to stop the game.\n"
            "- Give a short, warm closing monologue.\n"
            "- Mention 1–2 fun things they did.\n"
            "- Thank them and clearly end the show.\n"
            "- DO NOT start a new scenario.\n"
        )

    if state.phase == "intro":
        return (
            header
            + "NEXT ACTION:\n"
            "- Greet the player by their name if you know it.\n"
            "- Introduce 'Improv Battle' like a TV host.\n"
            "- Briefly explain the rules in simple terms.\n"
            "- Immediately start ROUND 1 with a clear, fun scenario.\n"
            "- Tell the player to improvise as that character.\n"
            "- Tell them to say 'End scene' when they are done.\n"
            "- Then STOP and wait for their performance; do NOT react yet.\n"
        )

    if state.phase == "react_and_next":
        next_round = state.current_round + 1
        return (
            header
            + "NEXT ACTION:\n"
            "- React to the player's LAST scene.\n"
            "- Mention at least one specific detail from what they said.\n"
            "- Give a mix of praise + gentle critique.\n"
            f"- Then start the NEXT ROUND (Round {next_round}) with a NEW scenario.\n"
            "- Again, tell them to improvise and say 'End scene' when finished.\n"
        )

    if state.phase == "react_and_close":
        return (
            header
            + "NEXT ACTION:\n"
            "- React to the player's LAST scene.\n"
            "- Mention at least one specific detail.\n"
            "- Then give a short closing summary of what kind of improviser they are.\n"
            "- Mention 1–3 memorable moments from the whole show.\n"
            "- Thank them and clearly end 'Improv Battle'.\n"
            "- Do NOT start a new scenario.\n"
        )

    return header + "NEXT ACTION:\n- Continue hosting the game in a safe, fun way.\n"


# ---------- HELPERS ----------

def _extract_text_from_message(msg: ChatMessage) -> str:
    # Works with different LiveKit versions
    if hasattr(msg, "text_content") and msg.text_content:
        return msg.text_content

    content = getattr(msg, "content", None)
    if isinstance(content, list):
        return " ".join(str(x) for x in content)
    if isinstance(content, str):
        return content

    return ""


# ---------- AGENT IMPLEMENTATION ----------

class ImprovBattleHost(Agent):
    def __init__(self) -> None:
        self._state = ImprovState()
        super().__init__(instructions=build_instructions(self._state))

    @property
    def state(self) -> ImprovState:
        return self._state

    async def on_enter(self) -> None:
        try:
            self.session.userdata = self._state  # type: ignore[attr-defined]
        except Exception:
            pass

    async def on_user_turn_completed(
        self, turn_ctx: ChatContext, new_message: ChatMessage
    ) -> None:
        text = _extract_text_from_message(new_message).strip()
        if not text:
            return

        lower = text.lower()

        # Early exit
        exit_phrases = ["stop game", "end show", "quit", "exit game", "stop improv"]
        if any(p in lower for p in exit_phrases):
            self._state.early_exit = True
            self._state.phase = "early_exit"
            await self.update_instructions(build_instructions(self._state))
            return

        # Infer player name on first message
        if self._state.player_name is None:
            first_word = text.split()[0]
            self._state.player_name = first_word

        # First user message during intro: just refresh instructions
        if self._state.current_round == 0 and self._state.phase == "intro":
            await self.update_instructions(build_instructions(self._state))
            return

        # Treat each user turn as end of a scene
        self._state.current_round += 1
        if self._state.current_round < self._state.max_rounds:
            self._state.phase = "react_and_next"
        else:
            self._state.phase = "react_and_close"

        self._state.rounds.append(ImprovRound())

        await self.update_instructions(build_instructions(self._state))


# ---------- SERVER ENTRYPOINT ----------

async def handle_request(request: JobRequest) -> None:
    await request.accept(
        identity="improv-battle-host",
        attributes={"agent-type": "improv-battle"},
    )


server = AgentServer()


@server.rtc_session(on_request=handle_request)
async def entrypoint(ctx: JobContext) -> None:
    """
    Main entrypoint for the Improv Battle agent.
    Configures STT + VAD + LLM + TTS and joins the room.
    """
    # STT – Deepgram
    stt = deepgram.STT()

    # VAD – Silero
    vad = silero.VAD.load()

    # LLM – Google Gemini via Google AI Studio API key
    google_api_key = os.getenv("GOOGLE_API_KEY")
    if not google_api_key:
        raise RuntimeError(
            "GOOGLE_API_KEY is not set. Put it in .env.local as GOOGLE_API_KEY=..."
        )

    llm = google.LLM(
        model="gemini-2.0-flash-001",  # good, cheap, fast model for free tier
        api_key=google_api_key,
    )

    # TTS – Murf
    tts = murf.TTS(
        voice="en-US-matthew",
        style="Conversation",
        tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
        text_pacing=True,
    )

    session = AgentSession(
        stt=stt,
        vad=vad,
        llm=llm,
        tts=tts,
    )

    await ctx.connect()

    room_io = RoomIO(session, room=ctx.room)
    await room_io.start()

    agent = ImprovBattleHost()
    await session.start(agent=agent)


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
