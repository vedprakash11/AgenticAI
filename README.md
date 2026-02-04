# Personal Assistant

A conversational personal assistant that helps you with your calendar, weather, files, time, and everyday tasks. Run the chatbot and ask in natural language—schedule, meetings, weather, file search, or quick calculations.

## What it can do

- **Calendar** — Show upcoming events and meetings from your Google Calendar; add reminders and events
- **Weather** — Current weather and temperature for any city
- **Time & date** — Current date, day, time, or year
- **Files** — Search for files in a folder, read file contents
- **Calculations** — Compound interest and similar tools

## Setup

1. **Environment**

   Create a `.env` file (see `.env.example` for reference) and set:

   - `GROQ_API_KEY` — required for the assistant (get one at [console.groq.com](https://console.groq.com))
   - `OPENAI_WEATHER_KEY` — for weather (e.g. [OpenWeatherMap](https://openweathermap.org/api) API key)
   - Optional: `ASSISTANT_NAME` (default: "Assistant"), `USER_NAME` (for a personalized greeting)

2. **Calendar (optional)**

   To use calendar features:

   - Add `credentials.json` (Google OAuth client) or set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `.env`
   - Run once: `python google_calendar_events.py` and sign in in the browser; the token is cached in `token.pkl`
   - If you previously used calendar read-only, delete `token.pkl` and run the script again to re-authorize (write access is needed to add reminders)

3. **Install and run**

   ```bash
   pip install -r requirements.txt
   ```

   **Desktop app (recommended):**

   ```bash
   python app.py
   ```

   A window opens with a chat interface. Type your request and press Enter or click Send. The assistant runs in the background so the UI stays responsive.

   **Command line:**

   ```bash
   python chatbot.py
   ```

   You’ll see a welcome message and can start asking (e.g. “What’s on my calendar?”, “Weather in London”, “What time is it?”). Type `quit` or `exit` to leave.

## Project layout

- `app.py` — Desktop UI (chat window; run this for the app)
- `chatbot.py` — Assistant logic (LangGraph agent with tools); also runnable as CLI
- `google_calendar_events.py` — Google Calendar read-only integration (OAuth + token cache)
- `requirements.txt` — Python dependencies
- `.env` — API keys and optional `ASSISTANT_NAME` / `USER_NAME` (not committed)
