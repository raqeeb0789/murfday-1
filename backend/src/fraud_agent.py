import logging
import os
import json
from typing import Dict, Any

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    WorkerOptions,
    cli,
    RunContext,
    function_tool,
)

from livekit.plugins import deepgram, silero, google
from livekit.plugins.turn_detector.multilingual import MultilingualModel
from livekit.plugins.murf import TTS as MurfTTS

from fraud_db import find_pending_case, update_case_status

load_dotenv(".env.local")

logger = logging.getLogger("fraud-agent-day6")
logger.setLevel(logging.INFO)


FRAUD_INSTRUCTIONS = """
You are a calm, professional voice fraud detection assistant for a fictional bank called DemoBank.
You help identify and resolve suspicious card transactions using secure customer verification.

Very important:
- The customer is verified using a FIVE DIGIT security identifier.
- Always call it a "five digit security code" or "five digit security identifier".
- Never say "three digit code", "CVV", "PIN", or "one time password".

System rules:
- All fraud cases are stored in MongoDB.
- A case includes: userName, securityIdentifier, cardEnding, transactionName,
  amount, merchant, location, timestamp, and status.
- You have two tools: load_fraud_case and update_fraud_case.

Tool behavior:
- load_fraud_case returns a JSON STRING describing the fraud case, or an empty string "" if no case was found.
- update_fraud_case returns a JSON STRING describing the updated fraud case.

Output rules:
- Respond ONLY in plain text. No JSON, no lists, no bullet points, no emojis.
- Keep replies short: one to three sentences max.
- Ask only one question at a time.
- Speak clearly, like a trained banking agent.
- Never reveal transaction details until identity is fully verified.

Process:
1. Greet the user politely.
2. Ask for their first name.
3. Ask for their FIVE DIGIT security identifier.
4. Call the load_fraud_case tool.
5. If the tool returns an empty string, inform the user that no active fraud case was found and end the call.
6. If a case is returned, confirm card ending digits.
7. Describe the suspicious transaction.
8. Ask if they made the transaction.
9. Call update_fraud_case with:
   - confirmed_safe
   - confirmed_fraud
   - verification_failed
10. End the call with a short summary.
"""


class FraudAgent(Agent):
    def __init__(self):
        super().__init__(instructions=FRAUD_INSTRUCTIONS)

    async def on_enter(self):
        await self.session.say(
            "Hello, this is the fraud monitoring team at DemoBank. "
            "This call may be recorded. To begin, may I have your first name?",
            allow_interruptions=True,
        )

    # ---------------------- TOOL: LOAD CASE -----------------------

    @function_tool()
    async def load_fraud_case(
        self,
        context: RunContext,
        user_name: str,
        security_identifier: str,
    ) -> str:
        """
        Look up a pending fraud case for the given user and five digit security identifier.

        Returns:
            A JSON string with the fraud case fields if found,
            or an empty string "" if no active case exists.
        """
        logger.info(f"Loading fraud case for {user_name} / {security_identifier}")

        case: Dict[str, Any] = find_pending_case(user_name, security_identifier)

        if not case:
            logger.info("No fraud case found.")
            return ""

        # Return as JSON STRING so the LLM tool interface is always valid
        try:
            return json.dumps(case, default=str)
        except Exception as e:
            logger.error(f"Error serializing fraud case to JSON: {e}")
            return ""

    # ---------------------- TOOL: UPDATE CASE ---------------------

    @function_tool()
    async def update_fraud_case(
        self,
        context: RunContext,
        case_id: str,
        status: str,
        outcome_note: str,
    ) -> str:
        """
        Update a fraud case with the final status and outcome note.

        Returns:
            A JSON string with the updated fraud case fields,
            or an empty string "" if the update failed.
        """
        logger.info(f"Updating fraud case {case_id} status={status}")

        updated: Dict[str, Any] = update_case_status(case_id, status, outcome_note)

        if not updated:
            logger.warning("update_fraud_case: no document updated")
            return ""

        try:
            return json.dumps(updated, default=str)
        except Exception as e:
            logger.error(f"Error serializing updated case to JSON: {e}")
            return ""


async def entrypoint(ctx: JobContext):
    await ctx.connect()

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

    agent = FraudAgent()
    await session.start(room=ctx.room, agent=agent)


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
