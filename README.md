# ClarkAI-Assistant

ClarkAI is a voice-enabled personal AI assistant inspired by the Iron Man AI persona “Jarvis,” built using LiveKit Agents framework and leveraging Google’s Realtime generative AI model, web search, weather data, and email capabilities.

## Features
- Conversational, sarcastic butler-style AI persona named Clark
- Real-time voice interaction powered by LiveKit and Google Realtime LLM
- Weather queries via asynchronously fetched data
- Web searching via DuckDuckGo integrated through LangChain
- Email sending through Gmail with support for CC, BCC, HTML, and attachments
- Noise cancellation integration for clear voice communication
- Fully asynchronous implementation for efficient resource use

## Requirements

- Python 3.10+
- LiveKit Agents and plugins
- Google Cloud API Key with Generative Language enabled
- Gmail account with App Password configured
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

text

Refer to the documentation for how to obtain these keys.

5. Run the assistant:

python3 agent.py console

text

## Project Structure

- `agent.py` - Entrypoint initializing the assistant, session, and LiveKit integration
- `tools.py` - Async-enabled tools for weather, search, and email functionalities
- `prompts.py` - Contains persona and session instructions for Clark AI
- `.env` - Environment variables to store API credentials and config
- `requirements.txt` - Project dependencies

## Contribution

Feel free to open issues and submit pull requests. Please follow Python code style and document your changes.

## License

MIT License

---