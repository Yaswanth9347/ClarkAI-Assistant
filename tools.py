import os
import httpx
import smtplib
import logging
import requests
import aiosmtplib
from email import encoders
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from typing import Optional, List, Dict
from email.mime.multipart import MIMEMultipart
from livekit.agents import function_tool, RunContext
from langchain_community.tools import DuckDuckGoSearchRun

# -------------------------------
# WEATHER LOOKUP
# -------------------------------
@function_tool()
async def get_weather(
    context: RunContext,  # type: ignore
    city: str
) -> Dict:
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
                "weather_description": current["weatherDesc"]["value"],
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
async def search_web(
    context: RunContext,  # type: ignore,
    query: str,
    max_results: int = 3
) -> Dict:
    """
    Search the web using DuckDuckGo via LangChain.
    Returns structured results.
    """
    try:
        # DuckDuckGoSearchRun is not natively async, so run in thread executor if large.
        # For small queries it's fine.
        results_text = DuckDuckGoSearchRun().run(tool_input=query)

        # Mock structured response (since DuckDuckGoSearchRun usually returns text blob)
        # In real case you'd use SerpAPI or Tavily for rich results.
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
# EMAIL SENDING
# -------------------------------
@function_tool()
async def send_email(
    context: RunContext,  # type: ignore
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
    Gmail credentials must be configured in environment variables:
        - GMAIL_USER
        - GMAIL_APP_PASSWORD
    """

    smtp_server = "smtp.gmail.com"
    smtp_port = 587

    gmail_user = os.getenv("GMAIL_USER")
    gmail_password = os.getenv("GMAIL_APP_PASSWORD")  # App Password, not regular password

    if not gmail_user or not gmail_password:
        logging.error("Gmail credentials missing")
        return {"error": "Email sending failed: Gmail credentials not configured."}

    try:
        # Message setup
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

        # Attach plain and HTML versions
        msg.attach(MIMEText(message, "plain"))
        if html_message:
            msg.attach(MIMEText(html_message, "html"))

        # Attach files if provided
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

        # Send email via aiosmtplib
        async with aiosmtplib.SMTP(hostname=smtp_server, port=smtp_port, start_tls=True) as server:
            await server.login(gmail_user, gmail_password)
            await server.send_message(msg, recipients=recipients)

        logging.info(f"Email sent to {recipients}")
        return {"status": "success", "recipients": recipients}

    except aiosmtplib.SMTPException as e:
        logging.error(f"SMTP error: {e}")
        return {"error": f"SMTP error - {str(e)}"}
    except Exception as e:
        logging.error(f"General error sending email: {e}")
        return {"error": str(e)}