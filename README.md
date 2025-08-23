# ClarkAI-Assistant

ClarkAI is a voice-enabled personal AI assistant inspired by the Iron Man AI persona “Jarvis,” built using the LiveKit Agents framework and leveraging Google’s Realtime generative AI model, web search, weather data, advanced calendar management, home automation control, email handling, and multi-language support.

## Features
- Conversational, sarcastic butler-style AI persona named Clark
- Real-time voice interaction powered by LiveKit and Google Realtime LLM
- Weather queries via asynchronously fetched data
- Web searching via DuckDuckGo integrated through LangChain
- Enhanced calendar management with Google Calendar API (create, view, delete events)
- Home automation control via Home Assistant REST API
- Email reading, sending, replying with Gmail API, including attachments
- Text translation and multi-language voice response support
- Noise cancellation integration for clear voice communication
- Contextual session and persistent memory for natural conversations
- Fully asynchronous implementation for efficient resource use
- Advanced natural language understanding to handle complex multi-intent commands

## Requirements

- Python 3.10+
- LiveKit Agents and plugins
- Google Cloud API Key with Generative Language and Gmail APIs enabled
- Google Calendar API enabled and OAuth 2.0 credentials configured
- Gmail account with App Password configured or OAuth credentials set up for Gmail API
- Home Assistant instance with long-lived access token for IoT device control (optional)
- Environment variables configured in `.env` file

## Setup

1. Clone the repository:

git clone https://github.com/yourusername/ClarkAI-Assistant.git
cd ClarkAI-Assistant

text

2. Create and activate a Python virtual environment:

python3 -m venv venv
source venv/bin/activate

text

3. Install dependencies:

pip install -r requirements.txt

text

4. Configure your `.env` file with necessary credentials:

GOOGLE_API_KEY=your_google_api_key_here
ASSISTANT_MODEL=beta.realtime
ASSISTANT_VOICE=Charon
ASSISTANT_TEMP=0.5

GMAIL_USER=your_email@gmail.com
GMAIL_APP_PASSWORD=your_gmail_app_password

LIVEKIT_URL=wss://your_project_id.livekit.cloud
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret
LIVEKIT_ROOM_NAME=clark-room
LIVEKIT_ENV=cloud

Optional for Home Assistant IoT control
HOME_ASSISTANT_URL=http://your_home_assistant_url:8123/api
HOME_ASSISTANT_TOKEN=your_long_lived_access_token

text

Refer to the project documentation or Google Cloud console to obtain API keys and tokens.

5. Run the assistant:

python3 agent.py console

text

## Project Structure

- `agent.py` – Entrypoint initializing the assistant, managing sessions, agent persona, multi-language handling, memory, and integrating LiveKit
- `tools.py` – Async-enabled tools for weather, search, email sending/reading, calendar management, home automation, translation, and intent extraction
- `prompts.py` – Persona, session instructions, and intent extraction prompt templates
- `memory.py` – SQLite-based persistent memory for user facts and preferences
- `.env` – Environment variables to securely store API keys and configuration
- `requirements.txt` – Project dependencies with pinned versions for reproducibility

## Contribution

Feel free to open issues, suggest improvements, and submit pull requests. Please follow Python code style and maintain documentation for any additions or changes.

## License

MIT License

---