import asyncio
from livekit.plugins import openai
from livekit.agents.llm import ChatContext

async def main():
    print("Calling Ollama via LiveKit OpenAI plugin...\n")

    # Use Ollama
    llm = openai.LLM.with_ollama(
        model="llama3.2:3b",
        # base_url="http://localhost:11434/v1"  # optional
    )

    # Create chat context
    ctx = ChatContext()
    ctx.add_message(
        role="user",
        content="Just say exactly: Improv Battle LLM OK."
    )

    # Stream response
    stream = llm.chat(chat_ctx=ctx)

    async for chunk in stream:
        # In your version, chunk.delta contains the actual text piece
        delta = getattr(chunk, "delta", None)

        if delta:
            # delta.content may be string OR list
            content = getattr(delta, "content", "")

            if isinstance(content, list):
                print("".join(content), end="", flush=True)
            elif isinstance(content, str):
                print(content, end="", flush=True)

    print("\n\n--- Done ---")

if __name__ == "__main__":
    asyncio.run(main())
