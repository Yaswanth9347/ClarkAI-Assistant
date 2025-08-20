import os
import logging
from livekit import agents
from dotenv import load_dotenv
from tools import get_weather, search_web, send_email
from livekit.plugins import noise_cancellation, google
from prompts import AGENT_INSTRUCTION, SESSION_INSTRUCTION
from livekit.agents import AgentSession, Agent, RoomInputOptions

load_dotenv()

class Assistant(Agent):
    def __init__(self) -> None:
        voice = os.getenv("ASSISTANT_VOICE", "Charon")
        temp = float(os.getenv("ASSISTANT_TEMP", 0.5))
        model = os.getenv("ASSISTANT_MODEL", "beta.realtime")  

        super().__init__(
            instructions=AGENT_INSTRUCTION,
            llm=google.beta.realtime.RealtimeModel(
                voice=voice,
                temperature=temp,
            ),
            tools=[
                get_weather,
                search_web,
                send_email
            ],
        )

async def entrypoint(ctx: agents.JobContext):
    nc = None
    if os.getenv("LIVEKIT_ENV") == "cloud":
        nc = noise_cancellation.BVC()

    session = AgentSession()

    try:
        await ctx.connect()

        await session.start(
            room=ctx.room,
            agent=Assistant(),  # Pass agent here, no instructions param
            room_input_options=RoomInputOptions(
                video_enabled=True,
                noise_cancellation=nc,
            ),
        )

        logging.info("Assistant session started successfully.")

        # Send session instructions as initial prompt after start
        await session.generate_reply(
            instructions=SESSION_INSTRUCTION
        )

    except Exception as e:
        logging.error(f"Failed to start assistant session: {e}")


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
