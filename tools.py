import os
import httpx
import pickle
import base64
import logging
import asyncio
import dateparser
from email import encoders
from langdetect import detect
from googletrans import Translator
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from typing import Optional, List, Dict
from datetime import timedelta, datetime
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from email.mime.multipart import MIMEMultipart
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from livekit.agents import function_tool, RunContext
from google_auth_oauthlib.flow import InstalledAppFlow
from langchain_community.tools import DuckDuckGoSearchRun

translator = Translator()

# -------------------------------
# WEATHER LOOKUP
# -------------------------------
@function_tool()
async def get_weather(context: RunContext, city: str) -> Dict:
    """
    Get the current weather for a given city (Structured JSON).
    """
    url = f"https://wttr.in/{city}?format=j1"  # JSON response
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)

        if response.status_code == 200:
            data = response.json()
            current = data['current_condition'][0]

            result = {
                "city": city,
                "temperature_C": current.get("temp_C"),
                "temperature_F": current.get("temp_F"),
                "humidity": current.get("humidity"),
                "weather_description": current["weatherDesc"][0]["value"],
                "feels_like_C": current.get("FeelsLikeC"),
                "feels_like_F": current.get("FeelsLikeF"),
            }

            logging.info(f"Weather for {city}: {result}")
            return result
        else:
            logging.error(f"Failed to fetch weather: {response.status_code}")
            return {"error": f"Could not retrieve weather for {city}."}

    except Exception as e:
        logging.error(f"Error retrieving weather for {city}: {e}")
        return {"error": str(e)}


# -------------------------------
# WEB SEARCH
# -------------------------------
@function_tool()
async def search_web(context: RunContext, query: str, max_results: int = 3) -> Dict:
    """
    Search the web using DuckDuckGo via LangChain.
    Returns structured results.
    """
    try:
        results_text = DuckDuckGoSearchRun().run(tool_input=query)
        results = results_text.split("\n")[:max_results]
        structured = [{"snippet": r.strip()} for r in results if r.strip()]

        response = {
            "query": query,
            "results": structured
        }

        logging.info(f"Search results for {query}: {structured}")
        return response

    except Exception as e:
        logging.error(f"Error searching the web for '{query}': {e}")
        return {"error": str(e)}


# -------------------------------
# EMAIL SENDING (SMTP fallback)
# -------------------------------
@function_tool()
async def send_email(
    context: RunContext,
    to_email: List[str],
    subject: str,
    message: str,
    cc_email: Optional[List[str]] = None,
    bcc_email: Optional[List[str]] = None,
    html_message: Optional[str] = None,
    attachments: Optional[List[str]] = None
) -> Dict:
    """
    Send an email with support for CC, BCC, HTML, and attachments.
    Gmail credentials must be configured in environment variables.
    """
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    gmail_user = os.getenv("GMAIL_USER")
    gmail_password = os.getenv("GMAIL_APP_PASSWORD")

    if not gmail_user or not gmail_password:
        logging.error("Gmail credentials missing")
        return {"error": "Email sending failed: Gmail credentials not configured."}

    try:
        msg = MIMEMultipart()
        msg["From"] = gmail_user
        msg["To"] = ", ".join(to_email)
        msg["Subject"] = subject

        recipients = list(to_email)
        if cc_email:
            msg["Cc"] = ", ".join(cc_email)
            recipients.extend(cc_email)
        if bcc_email:
            recipients.extend(bcc_email)

        msg.attach(MIMEText(message, "plain"))
        if html_message:
            msg.attach(MIMEText(html_message, "html"))

        if attachments:
            for file_path in attachments:
                try:
                    with open(file_path, "rb") as f:
                        mime_base = MIMEBase("application", "octet-stream")
                        mime_base.set_payload(f.read())
                        encoders.encode_base64(mime_base)
                        mime_base.add_header("Content-Disposition", f"attachment; filename={os.path.basename(file_path)}")
                        msg.attach(mime_base)
                except Exception as e:
                    logging.warning(f"Could not attach file {file_path}: {e}")

        import aiosmtplib
        async with aiosmtplib.SMTP(hostname=smtp_server, port=smtp_port, start_tls=True) as server:
            await server.login(gmail_user, gmail_password)
            await server.send_message(msg, recipients=recipients)

        logging.info(f"Email sent to {recipients}")
        return {"status": "success", "recipients": recipients}

    except Exception as e:
        logging.error(f"Error sending email: {e}")
        return {"error": str(e)}


# -------------------------------
# TRANSLATION TOOL
# -------------------------------
@function_tool()
async def translate_text(context: RunContext, text: str, dest_language: Optional[str] = "en") -> str:
    """
    Translate input text to the destination language (default English).
    """
    try:
        detected_language = detect(text)
        result = translator.translate(text, dest=dest_language)
        return f"Original language: {detected_language}. Translated: {result.text}"
    except Exception as e:
        return f"Translation error: {e}"


# -------------------------------
# CALENDAR TOOL (Google Calendar API)
# -------------------------------
SCOPES = ['https://www.googleapis.com/auth/calendar']

def get_calendar_service():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    service = build('calendar', 'v3', credentials=creds)
    return service

@function_tool()
async def manage_calendar(
    context: RunContext,
    action: str,
    event_title: Optional[str] = None,
    event_time: Optional[str] = None,
    event_id: Optional[str] = None
) -> Dict:
    service = await asyncio.to_thread(get_calendar_service)

    if action == "create":
        start = dateparser.parse(event_time)
        if not start:
            return {"error": "Could not parse the event time."}
        end = start + timedelta(hours=1)

        event = {
            'summary': event_title,
            'start': {'dateTime': start.isoformat(), 'timeZone': 'UTC'},
            'end': {'dateTime': end.isoformat(), 'timeZone': 'UTC'},
        }
        event = await asyncio.to_thread(service.events().insert(calendarId='primary', body=event).execute)
        return {"status": "created", "id": event['id'], "summary": event['summary']}

    elif action == "view":
        now = datetime.utcnow().isoformat() + 'Z'
        events_result = await asyncio.to_thread(
            service.events().list(calendarId='primary', timeMin=now, maxResults=5, singleEvents=True, orderBy='startTime').execute
        )
        events = events_result.get('items', [])
        return {
            "events": [
                {
                    "id": e["id"],
                    "summary": e["summary"],
                    "start": e["start"].get("dateTime", e["start"].get("date", ""))
                }
                for e in events
            ]
        }

    elif action == "delete":
        if not event_id:
            return {"error": "event_id is required to delete an event."}
        await asyncio.to_thread(service.events().delete(calendarId='primary', eventId=event_id).execute)
        return {"status": "deleted", "id": event_id}

    else:
        return {"error": "Invalid action. Use 'create', 'view', or 'delete'."}


# -------------------------------
# HOME AUTOMATION (Home Assistant API)
# -------------------------------
HOME_ASSISTANT_URL = os.getenv("HOME_ASSISTANT_URL")
HOME_ASSISTANT_TOKEN = os.getenv("HOME_ASSISTANT_TOKEN")

headers = {
    "Authorization": f"Bearer {HOME_ASSISTANT_TOKEN}",
    "Content-Type": "application/json",
}

@function_tool()
async def control_iot_device(
    context: RunContext,
    device_id: str,
    action: str,
    value: Optional[str] = None
) -> str:
    if not HOME_ASSISTANT_URL or not HOME_ASSISTANT_TOKEN:
        return "Home Assistant API credentials are not configured."

    url = f"{HOME_ASSISTANT_URL}/services/{get_service_from_action(action)}"
    payload = get_payload(device_id, action, value)

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                return f"Device {device_id} successfully performed {action}."
            else:
                return f"Failed to perform action: {response.text}"
        except Exception as e:
            return f"Error controlling device: {str(e)}"

def get_service_from_action(action: str) -> str:
    mapping = {
        "turn_on": "homeassistant/turn_on",
        "turn_off": "homeassistant/turn_off",
        "set_temperature": "climate/set_temperature",
    }
    return mapping.get(action, "homeassistant/turn_on")

def get_payload(device_id: str, action: str, value: Optional[str]):
    if action in ["turn_on", "turn_off"]:
        return {"entity_id": device_id}
    elif action == "set_temperature" and value:
        return {"entity_id": device_id, "temperature": float(value)}
    else:
        return {"entity_id": device_id}

@function_tool()
async def list_iot_devices(context: RunContext) -> dict:
    if not HOME_ASSISTANT_URL or not HOME_ASSISTANT_TOKEN:
        return {"error": "Home Assistant API credentials are not configured."}
    url = f"{HOME_ASSISTANT_URL}/states"
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                devices = resp.json()
                simple_devices = [{"entity_id": d["entity_id"], "name": d["attributes"].get("friendly_name", "")} for d in devices]
                return {"devices": simple_devices}
            else:
                return {"error": resp.text}
        except Exception as e:
            return {"error": str(e)}


# -------------------------------
# INTENT EXTRACTION TOOL
# -------------------------------
INTENT_EXTRACTION_PROMPT = """
You are a smart assistant that extracts intents and parameters from user's commands.

Input: "Book a table tomorrow at 7pm and remind me to buy flowers."
Output:
{
  "intents": [
    {
      "name": "book_table",
      "parameters": {
        "datetime": "tomorrow 7pm"
      }
    },
    {
      "name": "set_reminder",
      "parameters": {
        "task": "buy flowers"
      }
    }
  ]
}

Input: "{user_input}"
Output:
"""

@function_tool()
async def extract_intents(context: RunContext, user_input: str) -> dict:
    prompt = INTENT_EXTRACTION_PROMPT.replace("{user_input}", user_input)
    # Pseudocode: Call Google Realtime LLM with prompt for intent extraction
    response = await context.llm.call(prompt=prompt)  # Adjust per your SDK usage
    try:
        import json
        data = json.loads(response)
        return data
    except Exception:
        return {"raw": response}
