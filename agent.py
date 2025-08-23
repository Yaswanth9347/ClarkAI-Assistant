import os
import asyncio
import logging
import sqlite_utils
from gtts import gTTS
from livekit import agents
from langdetect import detect
from dotenv import load_dotenv
from googletrans import Translator
from livekit.plugins import noise_cancellation, google
from prompts import AGENT_INSTRUCTION, SESSION_INSTRUCTION
from livekit.agents import AgentSession, Agent, RoomInputOptions
from tools import (get_weather, search_web, send_email, manage_calendar, control_iot_device, list_iot_devices, extract_intents)

load_dotenv()


# Helper function for voice synthesis (optional)
def synthesize_voice(text, lang_code, filename="response.mp3"):
    tts = gTTS(text=text, lang=lang_code)
    tts.save(filename)
    os.system(f"play {filename}")  # Requires sox/play installed, or change to your media player


class MemoryStore:
    """
    Persistent memory store using SQLite for user facts/preferences
    """
    def __init__(self, db_path="clark_memory.db"):
        self.db = sqlite_utils.Database(db_path)
        self.db["facts"].create({
            "id": int,
            "user": str,
            "key": str,
            "value": str,
        }, pk="id", if_not_exists=True)

    def save_fact(self, user, key, value):
        self.db["facts"].insert({"user": user, "key": key, "value": value})

    def get_facts(self, user, key=None):
        rows = self.db["facts"].rows_where("user=:user", {"user": user})
        if key:
            rows = (r for r in rows if r["key"] == key)
        return list(rows)

    def clear_facts(self, user, key=None):
        if key:
            self.db["facts"].delete_where("user=:user and key=:key", {"user": user, "key": key})
        else:
            self.db["facts"].delete_where("user=:user", {"user": user})


class Assistant(Agent):
    def __init__(self) -> None:
        # Load environment variables for voice and temperature
        voice = os.getenv("ASSISTANT_VOICE", "Charon")
        temp = float(os.getenv("ASSISTANT_TEMP", 0.5))
        model = os.getenv("ASSISTANT_MODEL", "beta.realtime")

        # Initialize persistent and short-term memory
        self.short_term_memory = []  # Last 10 exchanges
        self.memory_store = MemoryStore()  # Persistent SQLite memory
        self.translator = Translator()  # For multi-language support

        # Initialize the base Agent with instructions, LLM and tools
        super().__init__(
            instructions=AGENT_INSTRUCTION,
            llm=google.beta.realtime.RealtimeModel(
                voice=voice,
                temperature=temp,
            ),
            tools=[
                get_weather,
                search_web,
                send_email,
                manage_calendar,
                control_iot_device,
                list_iot_devices,
                extract_intents,
                # Add other tools as needed
            ],
        )

    def update_memory(self, user_msg: str, clark_response: str):
        """Update short-term conversation memory, max 10 pairs."""
        self.short_term_memory.append({'user': user_msg, 'clark': clark_response})
        if len(self.short_term_memory) > 10:
            self.short_term_memory.pop(0)

    def build_conversation_context(self, user_id: str) -> str:
        """Construct combined context string from short-term and persistent memory."""
        # Short-term context
        st = [f"User: {m['user']}\nClark: {m['clark']}" for m in self.short_term_memory]
        st_context = "\n".join(st)

        # Persistent memory facts for user
        facts = self.memory_store.get_facts(user_id)
        lt_context = "\n".join([f"{f['key']}: {f['value']}" for f in facts])

        context = ""
        if lt_context:
            context += f"Known about user:\n{lt_context}\n"
        if st_context:
            context += f"Recent conversation:\n{st_context}\n"
        return context

    async def handle_message(self, user_msg: str, user_id: str = "default_user") -> str:
        """
        Handle user messages with multi-language detection and translation,
        context memory, and intent-based action handling.
        """
        user_lang = detect(user_msg)
        original_msg = user_msg

        # Translate to English if necessary
        if user_lang != 'en':
            user_msg = self.translator.translate(user_msg, dest='en').text

        # Extract intents
        intents_data = await extract_intents(context=None, user_input=user_msg)
        if "intents" in intents_data:
            results = []
            for intent in intents_data["intents"]:
                name = intent.get("name")
                params = intent.get("parameters", {})

                if name == "book_table":
                    res = await manage_calendar(context=None, action="create",
                                               event_title="Table Booking",
                                               event_time=params.get("datetime"))
                elif name == "set_reminder":
                    # You can build a reminder tool or use calendar tool here
                    res = "Reminder functionality not implemented yet."
                elif name == "turn_on":
                    res = await control_iot_device(context=None, device_id=params.get("device"),
                                                  action="turn_on")
                elif name == "turn_off":
                    res = await control_iot_device(context=None, device_id=params.get("device"),
                                                  action="turn_off")
                else:
                    res = f"Unknown intent: {name}"
                results.append(res)
            clark_response = " | ".join(results)
        else:
            # Fallback: Call LLM with conversation context
            context = self.build_conversation_context(user_id)
            prompt = f"{context}\nUser: {user_msg}\nClark:"
            clark_response = await self.llm.call(prompt)  # Adjust this call per SDK

        # Translate back to original language
        if user_lang != 'en':
            clark_response = self.translator.translate(clark_response, dest=user_lang).text

        # Update memory
        self.update_memory(original_msg, clark_response)

        # Optional: Synthesize voice response (uncomment if desired)
        # synthesize_voice(clark_response, lang_code=user_lang)

        return clark_response


async def entrypoint(ctx: agents.JobContext):
    nc = None
    if os.getenv("LIVEKIT_ENV") == "cloud":
        nc = noise_cancellation.BVC()

    session = AgentSession()

    try:
        await ctx.connect()

        await session.start(
            room=ctx.room,
            agent=Assistant(),  # Pass agent here
            room_input_options=RoomInputOptions(
                video_enabled=True,
                noise_cancellation=nc,
            ),
        )

        logging.info("Assistant session started successfully.")

        # Send initial session instructions
        await session.generate_reply(
            instructions=SESSION_INSTRUCTION
        )

    except Exception as e:
        logging.error(f"Failed to start assistant session: {e}")


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
