# Personal Assistant

A conversational AI assistant that helps with calendar, weather, files, time, and everyday tasks. Uses a LangGraph agent with Groq (Llama) and pluggable tools. Run via **desktop UI** or **CLI**.

---

## What it can do

| Area | Capabilities |
|------|--------------|
| **Calendar** | Show upcoming events from Google Calendar; add reminders and events; list public holidays by country |
| **Weather** | Current weather and temperature for any city (OpenWeatherMap) |
| **Time & date** | Current date, day, year, month, time (local) |
| **Files** | Search for files in a folder (glob); read text file contents (with truncation for large files) |
| **Finance** | Compound interest calculator |

---

## Architecture

```
AgenticAI/
├── app.py                 # Desktop UI (Tkinter); imports from chatbot
├── chatbot.py             # Entry point: sets up logging, builds graph, exposes graph + ASSISTANT_NAME, USER_NAME
├── core/                  # Assistant logic (no tools)
│   ├── state.py           # Conversation state (TypedDict)
│   ├── prompts.py        # System instructions (from config)
│   └── assistant.py      # build_graph(), run_cli()
├── tools/                 # LangChain @tool functions (one module per domain)
│   ├── finance.py        # compound_interest
│   ├── file_tools.py     # search_file, read_file
│   ├── weather.py        # get_weather
│   ├── datetime_tool.py  # get_datetime
│   └── calendar_tools.py # get_calendar_schedule, add_calendar_reminder, get_holidays
├── integrations/         # External services
│   └── google_calendar.py # Calendar API: credentials, token, fetch_upcoming_events, fetch_holidays, create_event
├── utils/                 # Shared cross-cutting concerns
│   ├── config.py         # Env and paths (no hardcoded secrets)
│   ├── exceptions.py     # AssistantError, ConfigError, ToolError, CalendarError
│   └── logging_config.py # Structured logging (console + optional file)
├── google_calendar_events.py  # Standalone script to OAuth and cache token (delegates to integrations)
├── tests/                 # Unit tests (pytest)
└── requirements.txt
```

- **Separation of concerns**: Config in `utils`; business rules in `core` and `tools`; external APIs in `integrations`. Entry point (`chatbot.py`) only composes and runs.
- **Testability**: Tools are pure functions (or return strings on error); config and prompts are injectable; graph is built in one place.
- **Security**: No hardcoded secrets; paths and API keys from `utils.config` (env + `.env`).

---

## Setup

### 1. Environment

Create a `.env` file in the project root (see `.env.example`):

- `GROQ_API_KEY` — **required** for the assistant ([Groq Console](https://console.groq.com))
- `OPENAI_WEATHER_KEY` — for weather ([OpenWeatherMap](https://openweathermap.org/api))
- Optional: `ASSISTANT_NAME` (default `"Assistant"`), `USER_NAME` (for greeting)

### 2. Calendar (optional)

To use calendar features:

1. Add `credentials.json` (Google OAuth client) in the project root, or set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `.env`.
2. Run once: `python google_calendar_events.py` and complete the browser sign-in. Token is cached in `token.pkl`.
3. If you previously used read-only calendar, delete `token.pkl` and run the script again for write access (reminders).

### 3. Install and run

```bash
pip install -r requirements.txt
```

**Desktop app (recommended):**

```bash
python app.py
```

**CLI:**

```bash
python chatbot.py
```

Type your request (e.g. “What’s on my calendar?”, “Weather in London”, “What time is it?”). Type `quit` or `exit` to leave.

---

## Example usage

- “What’s on my calendar?”
- “What’s the weather in New Delhi?”
- “What time is it?” / “What’s the date?”
- “Search for *.py in this folder.”
- “Read the content of README.md.”
- “Calculate compound interest for $1000 at 5% for 2 years.”
- “Add a reminder: Team standup tomorrow at 9am.”
- “List holidays in India this year.”

---

## Testing

```bash
pytest tests/ -v
```

- `tests/test_config.py` — config and env
- `tests/test_tools.py` — compound_interest, get_datetime (no mocks for these)
- `tests/test_core.py` — state, prompts; optional smoke test for `build_graph` when `GROQ_API_KEY` is set

---

## Before vs after (refactor summary)

| Before | After |
|--------|--------|
| Single 350+ line `chatbot.py` with all tools and config inline | `core/`, `tools/`, `integrations/`, `utils/` with clear boundaries |
| Hardcoded paths and env reads | `utils.config`: single source for PROJECT_ROOT, paths, API keys |
| `print` and ad-hoc error strings | Structured logging + `utils.exceptions` (user-safe messages) |
| read_file truncated to 10 chars (bug) | Truncation at `READ_FILE_MAX_CHARS` with trailing note |
| No tests | Pytest suite for config, tools, core |
| Minimal README | README with architecture, setup, usage, testing |

---

## Suggested next steps for scaling

1. **Config**: Move to a config file (e.g. YAML) or env schema validation (e.g. Pydantic) for deployment variants.
2. **Observability**: Add request IDs and tool-call metrics (e.g. latency, success rate) to logging.
3. **Caching**: Cache calendar events or weather for a short TTL to reduce API calls and latency.
4. **Rate limits**: Respect Groq/OpenWeather rate limits with backoff or queue.
5. **Tests**: Add integration tests with a mock LLM and more tool tests (file_tools, calendar_tools with mocks).
