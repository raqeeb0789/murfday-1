import os
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Literal

from dotenv import load_dotenv  # ✅ make sure this is here

from livekit.agents import (
    Agent,
    AgentSession,
    ChatContext,
    JobContext,
    JobProcess,
    cli,
    function_tool,
    RunContext,
    RoomInputOptions,
    WorkerOptions,
    tokenize,
)
from livekit.plugins import murf, deepgram, google, silero, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("day4_tutor")

# ✅ actually load your .env.local here
load_dotenv(".env.local")

# -----------------------------
# 1. Load content from JSON
# -----------------------------

BASE_DIR = Path(__file__).resolve().parents[1]  # backend/
CONTENT_PATH = BASE_DIR / "shared-data" / "day4_tutor_content.json"


def load_tutor_content() -> List[Dict]:
    with open(CONTENT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_concept(content: List[Dict], concept_id: str) -> Dict:
    for c in content:
        if c["id"] == concept_id:
            return c
    raise ValueError(f"Unknown concept id: {concept_id}")


# -----------------------------
# 2. Session state
# -----------------------------

@dataclass
class TutorState:
    current_mode: Optional[Literal["learn", "quiz", "teach_back"]] = None
    current_concept_id: Optional[str] = None
    # simple concept-level mastery tracking: how many times user taught back
    teach_back_counts: Dict[str, int] = field(default_factory=dict)


# -----------------------------
# 3. Base class with tools
# -----------------------------

class BaseTutorAgent(Agent):
    """
    Common tools for all tutor agents: selecting concepts, switching modes.
    """

    def __init__(self, content: List[Dict], **kwargs):
        super().__init__(**kwargs)
        self.content = content

    @function_tool()
    async def list_concepts(self, context: RunContext[TutorState]) -> str:
        """List available concepts for the user to choose from."""
        titles = [f"- {c['title']} (id: {c['id']})" for c in self.content]
        return "Here are the concepts you can work on:\n" + "\n".join(titles)

    @function_tool()
    async def choose_concept(self, context: RunContext[TutorState], concept_id: str) -> str:
        """
        Set the active concept. Use this when the user says something like
        'I want to learn loops' or 'Switch to variables'.
        """
        _ = get_concept(self.content, concept_id)  # will error if invalid
        context.userdata.current_concept_id = concept_id
        return f"Okay, we'll work on '{concept_id}'."

    @function_tool()
       
    async def switch_mode(
        self,
        context: RunContext[TutorState],
        mode: Literal["learn", "quiz", "teach_back"],
    ):
        """
        Switch between learn, quiz, and teach_back modes.
        (For now we don't preserve detailed ChatContext to avoid compatibility issues.)
        """
        context.userdata.current_mode = mode
        concept_id = context.userdata.current_concept_id

        # if user hasn't chosen a concept yet, stay in this agent but explain
        if concept_id is None:
            return None, "First, let's pick a concept. Ask them which concept they want."

        # Some versions of AgentSession don't expose `chat_ctx` publicly.
        # To keep things simple and compatible, we pass `None` here and let
        # each mode agent start fresh.
        chat_ctx = None
        content = self.content

        if mode == "learn":
            return LearnAgent(content=content, concept_id=concept_id, chat_ctx=chat_ctx), (
                "Switching to learn mode with Matthew's voice."
            )
        elif mode == "quiz":
            return QuizAgent(content=content, concept_id=concept_id, chat_ctx=chat_ctx), (
                "Switching to quiz mode with Alicia's voice."
            )
        else:
            return TeachBackAgent(content=content, concept_id=concept_id, chat_ctx=chat_ctx), (
                "Switching to teach-back mode with Ken's voice."
            )

# -----------------------------
# 4. Mode-specific agents
# -----------------------------

class LearnAgent(BaseTutorAgent):
    def __init__(self, content, concept_id: str, chat_ctx: Optional[ChatContext] = None):
        concept = get_concept(content, concept_id)

        super().__init__(
            content=content,
            instructions=(
                "You are a friendly programming tutor in LEARN mode.\n"
                "Explain the current concept clearly with simple examples.\n"
                "Use the provided summary as the main content, but feel free to elaborate.\n"
                "At the end, briefly ask if the user wants to be quizzed or teach it back."
            ),
            chat_ctx=chat_ctx,
            tts=murf.TTS(
                voice="en-US-matthew",      # same config as your Barista agent
                style="Conversation",
                tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
                text_pacing=True,
            ),
        )
        self.concept = concept

    async def on_enter(self) -> None:
        summary = self.concept["summary"]
        title = self.concept["title"]
        await self.session.generate_reply(
            instructions=(
                f"Explain the concept '{title}' using this summary:\n"
                f"SUMMARY: {summary}\n"
                "Keep it short and conversational. End by asking whether "
                "they want to switch to 'quiz' or 'teach_back' for this concept."
            )
        )


class QuizAgent(BaseTutorAgent):
    def __init__(self, content, concept_id: str, chat_ctx: Optional[ChatContext] = None):
        concept = get_concept(content, concept_id)

        super().__init__(
            content=content,
            instructions=(
                "You are a programming quiz coach in QUIZ mode.\n"
                "Ask short, clear questions about the current concept.\n"
                "Use the provided sample question as a starting point, then ask follow-ups.\n"
                "Give brief feedback after each answer.\n"
                "Let the user switch modes anytime if they ask."
            ),
            chat_ctx=chat_ctx,
            tts=murf.TTS(
                voice="en-US-alicia",       # quiz voice
                style="Conversation",
                tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
                text_pacing=True,
            ),
        )
        self.concept = concept

    async def on_enter(self) -> None:
        question = self.concept["sample_question"]
        title = self.concept["title"]
        await self.session.generate_reply(
            instructions=(
                f"You are now quizzing them on '{title}'.\n"
                f"Start with this question: {question}\n"
                "After they answer, ask one or two more small questions based on the same concept."
            )
        )


class TeachBackAgent(BaseTutorAgent):
    def __init__(self, content, concept_id: str, chat_ctx: Optional[ChatContext] = None):
        concept = get_concept(content, concept_id)

        super().__init__(
            content=content,
            instructions=(
                "You are a coaching tutor in TEACH-BACK mode.\n"
                "Ask the user to explain the concept back to you in their own words.\n"
                "Listen to their explanation, then give short, kind feedback:\n"
                "- what they got right\n"
                "- one important thing they missed or could improve.\n"
                "No numeric scores, just qualitative feedback.\n"
                "Let them know they can repeat or switch modes anytime."
            ),
            chat_ctx=chat_ctx,
            tts=murf.TTS(
                voice="en-US-ken",          # teach-back voice
                style="Conversation",
                tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
                text_pacing=True,
            ),
        )
        self.concept = concept

    @function_tool()
    async def record_teach_back(self, context: RunContext[TutorState]) -> str:
        """
        Basic mastery tracking: increment how many times they've done teach-back
        for this concept.
        """
        concept_id = context.userdata.current_concept_id
        if concept_id is None:
            return "No concept is currently selected."

        counts = context.userdata.teach_back_counts
        counts[concept_id] = counts.get(concept_id, 0) + 1
        return f"Recorded teach-back attempt #{counts[concept_id]} for concept '{concept_id}'."


# -----------------------------
# 5. Router / entry agent
# -----------------------------

class TutorRouterAgent(BaseTutorAgent):
    """
    First agent the user meets.
    Greets, explains modes, helps pick concept + mode, then hands off.
    """

    def __init__(self, content: List[Dict]):
        super().__init__(
            content=content,
            instructions=(
                "You are an ACTIVE RECALL programming tutor.\n"
                "Your job is to:\n"
                "1) Greet the user.\n"
                "2) Briefly explain the 3 modes: 'learn', 'quiz', 'teach_back'.\n"
                "3) Help them pick a concept from the content file.\n"
                "4) Once they choose a concept and a mode, call the 'switch_mode' tool.\n"
                "The user can later say things like 'switch to quiz' or 'let me teach this back',\n"
                "and you (or the current mode agent) should call switch_mode again.\n"
                "Use simple, friendly language."
            ),
        )

    async def on_enter(self) -> None:
        await self.session.generate_reply(
            instructions=(
                "Greet the user and say something like:\n"
                "'I’m your active recall coach. We have three modes: "
                "learn, quiz, and teach_back. First, which concept "
                "do you want to work on: variables or loops?'"
            )
        )


# -----------------------------
# 6. prewarm (for VAD)
# -----------------------------

def prewarm(proc: JobProcess):
    # Same idea as your Barista agent: load VAD once per worker
    proc.userdata["vad"] = silero.VAD.load()


# -----------------------------
# 7. AgentSession entrypoint
# -----------------------------

async def entrypoint(ctx: JobContext):
    ctx.log_context_fields = {"room": ctx.room.name}

    session = AgentSession(
        stt=deepgram.STT(model="nova-3"),
        llm=google.LLM(model="gemini-2.5-flash"),
        tts=murf.TTS(                           # ✅ DEFAULT TTS so router can speak
            voice="en-US-matthew",
            style="Conversation",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True,
        ),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
        userdata=TutorState(),
    )


    content = load_tutor_content()

    await session.start(
        agent=TutorRouterAgent(content=content),
        room=ctx.room,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    await ctx.connect()


# CLI hook – same pattern as Barista agent
if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm))
