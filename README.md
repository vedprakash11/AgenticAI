# Personal Assistant

A conversational personal assistant that helps you with your calendar, weather, files, time, and everyday tasks. Run the chatbot and ask in natural language—schedule, meetings, weather, file search, or quick calculations.

## What it can do

- **Calendar** — Show upcoming events and meetings from your Google Calendar; add reminders and events
- **Weather** — Current weather and temperature for any city (OpenWeatherMap)
- **Time & date** — Current date, day, time, or year
- **Files** — Search for files in a folder, read file contents (text/code)
- **Calculations** — Compound interest and similar tools

---

## Architecture

The project follows a layered structure for clarity and testability:

```
AgenticAI/
├── app.py                 # Desktop UI (Tkinter); imports from chatbot
├── chatbot.py             # Entry point: builds graph, exposes for CLI/UI
├── core/                  # Assistant logic only (no tools)
│   ├── state.py           # LangGraph state (messages)
│   ├── prompts.py         # System instructions (from config)
│   └── assistant.py       # Graph build + CLI loop
├── tools/                 # All tools (one domain per module)
│   ├── __init__.py        # Registry: get_all_tools()
│   ├── finance.py         # compound_interest
│   ├── file_tools.py      # search_file, read_file
│   ├── weather.py         # get_weather
│   ├── datetime_tool.py   # get_datetime
│   └── calendar_tools.py  # get_calendar_schedule, add_calendar_reminder, get_holidays
├── integrations/         # External services
│   └── google_calendar.py # Calendar API (credentials, token, events, holidays)
├── utils/                 # Shared config, exceptions, logging, scaling
│   ├── config.py          # Env vars, paths, limits (secrets via get_secret)
│   ├── exceptions.py     # AssistantError, ConfigError, ToolError, CalendarError
│   ├── logging_config.py # Structured logging (console + optional file)
│   ├── cache.py           # TTL cache (e.g. weather by location)
│   ├── retry.py           # Exponential backoff for API calls
│   ├── metrics.py         # Tool invocation counts and latency
│   ├── secrets.py         # Pluggable secrets (env or production provider)
│   └── validation.py     # Date/time validation for tool args
├── tests/                 # Unit tests
│   ├── conftest.py        # Path setup
│   ├── test_config.py     # Config and get_env
│   ├── test_core.py       # Prompts, state
│   └── test_tools.py      # compound_interest, get_datetime
├── google_calendar_events.py  # Standalone script to create token.pkl
├── requirements.txt
└── .env                   # API keys (not committed)
```

- **Separation of concerns**: Core (graph, state, prompts) does not implement tools; tools live in `tools/` and integrations in `integrations/`.
- **Single registration**: New tool = add in one module + append to `ALL_TOOLS` in `tools/__init__.py`; no change to core.
- **Config**: All secrets and paths come from `utils.config` (env + `.env`). No hardcoded keys.
- **Errors**: Structured exceptions in `utils.exceptions`; tools return user-safe strings or raise; logging for failures.

---

## Setup

### 1. Environment

Create a `.env` file (see `.env.example`) with:

- `GROQ_API_KEY` — required for the assistant ([console.groq.com](https://console.groq.com))
- `OPENAI_WEATHER_KEY` — for weather ([OpenWeatherMap](https://openweathermap.org/api))
- Optional: `ASSISTANT_NAME` (default `"Assistant"`), `USER_NAME` (for greeting)

### 2. Calendar (optional)

To use calendar features:

- Add `credentials.json` (Google OAuth client) in the project root, or set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `.env`
- Run once: `python google_calendar_events.py` and sign in in the browser; token is cached in `token.pkl`
- If you previously used read-only scope, delete `token.pkl` and run again for write access (reminders)

### 3. Install and run

```bash
pip install -r requirements.txt
```

**Desktop app (recommended):**

```bash
python app.py
```

A window opens with a chat interface. Type your request and press Enter or click Send.

**Command line:**

```bash
python chatbot.py
```

You’ll see a welcome message; ask e.g. “What’s on my calendar?”, “Weather in London”, “What time is it?”. Type `quit` or `exit` to leave.

---

## Example usage

- “What’s on my calendar?” → upcoming events from primary calendar  
- “Weather in New Delhi” → current temperature and conditions  
- “What time is it?” / “Current date” → date/time  
- “Search for *.py in this folder” → file search  
- “Read the content of README.md” → file content (truncated if large)  
- “Calculate compound interest for $1000 at 5% for 2 years” → compound interest  
- “Add a reminder: Team standup tomorrow at 9am” → creates calendar event (after you’ve run `google_calendar_events.py`)  
- “Holidays in India this year” → list of public holidays  

---

## Tests

```bash
pytest tests/ -v
```

Tests cover config, prompts, state, and tools (compound_interest, get_datetime). External APIs and calendar are not called in tests.

---

## Scaling features (implemented)

- **Caching** — Weather results are cached by location for 10 minutes (`utils/cache.py`). Reduces OpenWeatherMap API calls for repeated queries.
- **Retry / backoff** — Weather API calls use exponential backoff (3 attempts, 1s base delay) on failure (`utils/retry.py`). Helps with transient errors and rate limits.
- **Observability** — In-memory metrics record tool call counts and latency (`utils/metrics.py`). Call `utils.metrics.get_metrics()` for a snapshot; `log_metrics_summary()` logs a summary. Tools record via `record_tool_call(name, elapsed_ms)`.
- **Secrets** — API keys are read through `utils/secrets.get_secret()` so production can plug in a secrets manager. Default: `os.getenv`. Set `utils.secrets.set_secrets_provider(provider)` at startup to use e.g. AWS Secrets Manager.
- **Tool schema validation** — Date and time for calendar reminders are validated with `utils/validation.py` (`validate_date_yyyy_mm_dd`, `validate_time_hh_mm`) before calling the calendar API. Returns clear errors for invalid formats.
