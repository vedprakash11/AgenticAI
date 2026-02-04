from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage
import os
import fnmatch
import json
from datetime import datetime
import urllib.request
import urllib.parse
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OPENAI_WEATHER_KEY = os.getenv("OPENAI_WEATHER_KEY")
ASSISTANT_NAME = os.getenv("ASSISTANT_NAME", "Assistant")
USER_NAME = os.getenv("USER_NAME", "")
from langchain_groq import ChatGroq
groq_client = ChatGroq(api_key=GROQ_API_KEY, model="llama-3.1-8b-instant")


@tool
def compound_interest(
    principal: float,
    rate_percent: float,
    time_years: float,
    compounds_per_year: int = 1,
) -> str:
    """Calculate compound interest. Principal is the initial amount, rate_percent is the annual interest rate as a percentage (e.g. 5 for 5%), time_years is the duration in years, and compounds_per_year is how many times per year interest is compounded (default 1 for annual)."""
    r = rate_percent / 100.0
    amount = principal * (1 + r / compounds_per_year) ** (compounds_per_year * time_years)
    interest = amount - principal
    return (
        f"Principal: {principal}, Rate: {rate_percent}%, Time: {time_years} years, "
        f"Compounds/year: {compounds_per_year} → Final amount: {amount:.2f}, Interest earned: {interest:.2f}"
    )


@tool
def search_file(folder_path: str, filename: str) -> str:
    """Search for a file or files matching a name (or pattern) within a folder. folder_path is the directory to search in (e.g. '.' for current directory, or an absolute path). filename is the exact file name or a glob pattern (e.g. 'chatbot.py', '*.txt'). Searches the folder and all subfolders recursively."""
    folder = Path(folder_path).resolve()
    if not folder.is_dir():
        return f"Error: Folder not found or not a directory: {folder_path}"
    matches = []
    for path in folder.rglob("*"):
        if path.is_file() and fnmatch.fnmatch(path.name, filename):
            matches.append(str(path))
    if not matches:
        return f"No files matching '{filename}' found in {folder_path}"
    max_show = 50
    lines = ["Found:", *matches[:max_show]]
    if len(matches) > max_show:
        lines.append(f"... and {len(matches) - max_show} more.")
    return "\n".join(lines)


# Max chars to read so we stay under Groq request token limit (~6K tokens)
READ_FILE_MAX_CHARS = 5000


@tool
def read_file(file_path: str) -> str:
    """Read the text content of a file. Argument: file_path (path to the file, e.g. 'chatbot.py' or 'C:\\Users\\me\\file.txt'). Works for text files (code, txt, json, etc.). Returns file content or an error if the file cannot be read (missing, binary, or permission denied). Large files are truncated."""
    path = Path(file_path).resolve()
    if not path.exists():
        return f"Error: File not found: {file_path}"
    if not path.is_file():
        return f"Error: Not a file (may be a directory): {file_path}"
    try:
        raw = path.read_bytes()
    except PermissionError:
        return f"Error: Permission denied reading: {file_path}"
    # Try to decode as text; if too many invalid bytes, treat as binary
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        try:
            text = raw.decode("utf-8", errors="replace")
            if sum(1 for c in text if c == "\ufffd") > min(100, len(text) // 10):
                return f"Error: File appears to be binary or non-text: {file_path}"
        except Exception:
            return f"Error: Could not read as text: {file_path}"
    if len(text) > READ_FILE_MAX_CHARS:
        text = text[:10]
    return text


def _fetch_weather_api(url: str) -> dict | None:
    """Fetch JSON from OpenWeatherMap API. Returns None on error."""
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except Exception:
        return None


@tool
def get_weather(location: str) -> str:
    """Get current weather and temperature for a city. Argument: location (e.g. 'London', 'New York', 'New Delhi,IN'). Returns temperature in Celsius and conditions."""
    if not OPENAI_WEATHER_KEY:
        return "Error: Weather API key (OPENAI_WEATHER_KEY) is not set."
    location_enc = urllib.parse.quote(location.strip())
    base = "https://api.openweathermap.org/data/2.5"
    current_url = f"{base}/weather?q={location_enc}&appid={OPENAI_WEATHER_KEY}&units=metric"
    forecast_url = f"{base}/forecast?q={location_enc}&appid={OPENAI_WEATHER_KEY}&units=metric&cnt=5"
    current = _fetch_weather_api(current_url)
    if not current:
        return f"Could not get weather for '{location}'. Check the location name and API key."
    temp = current.get("main", {}).get("temp")
    feels = current.get("main", {}).get("feels_like")
    desc = (current.get("weather") or [{}])[0].get("description", "N/A")
    humidity = current.get("main", {}).get("humidity")
    wind = current.get("wind", {}).get("speed")
    lines = [
        f"Weather in {current.get('name', location)}:",
        f"  Temperature: {temp}°C (feels like {feels}°C)",
        f"  Conditions: {desc}",
        f"  Humidity: {humidity}%",
        f"  Wind speed: {wind} m/s",
    ]
    forecast = _fetch_weather_api(forecast_url)
    if forecast and forecast.get("list"):
        lines.append("  Forecast (next ~24h):")
        for entry in forecast["list"][:3]:
            t = entry.get("main", {}).get("temp")
            dt = entry.get("dt_txt", "")[:16]
            lines.append(f"    {dt}: {t}°C")
    return "\n".join(lines)


@tool
def get_datetime(what: str) -> str:
    """Get current date, day, year, month, or time. Argument: what — one of 'date' (full date), 'day' (weekday name), 'year', 'month', 'time' (current time), or 'all' (date and time). Returns the requested value(s) for the current moment in local time."""
    now = datetime.now()
    
    what_lower = what.strip().lower()
    
    if what_lower == "date":
        return now.strftime("%Y-%m-%d") + f" ({now.strftime('%A, %B %d, %Y')})"
    if what_lower == "day":
        return now.strftime("%A")
    if what_lower == "year":
        return str(now.year)
    if what_lower == "month":
        return now.strftime("%B") + f" ({now.month})"
    if what_lower == "time":
        return now.strftime("%H:%M:%S") + f" ({now.strftime('%I:%M %p')})"
    if what_lower == "all":
        return now.strftime("%A, %B %d, %Y, %I:%M:%S %p")
    return f"Unknown option '{what}'. Use one of: date, day, year, month, time, all"


@tool
def get_calendar_schedule(max_results: int = 15) -> str:
    """Get upcoming events, meetings, or schedule from the user's primary Google Calendar. Optional argument: max_results (default 15) — how many events to return. Use when the user asks about their schedule, meetings, events, calendar, or what they have coming up."""
    try:
        from google_calendar_events import get_calendar_service, fetch_upcoming_events
    except ImportError as e:
        return f"Calendar not available: {e}. Install google-api-python-client, google-auth, google-auth-oauthlib and add credentials."
    try:
        service = get_calendar_service()
        events = fetch_upcoming_events(service, max_results=max_results)
    except Exception as e:
        return f"Could not read calendar: {e}. Run google_calendar_events.py once to sign in and cache the token."
    if not events:
        return "No upcoming events on your calendar."
    lines = ["Upcoming events (primary calendar):"]
    for ev in events:
        lines.append(f"  • {ev['summary']} — {ev['time_range']}")
    return "\n".join(lines)


@tool
def add_calendar_reminder(
    title: str,
    date: str,
    time: str = "",
    description: str = "",
) -> str:
    """Add a reminder or event to the user's Google Calendar. Arguments: title (reminder/event title), date (YYYY-MM-DD), time (optional, HH:MM in 24h format; omit or leave empty for all-day), description (optional). Use when the user asks to add a reminder, create an event, or put something on their calendar."""
    try:
        from google_calendar_events import get_calendar_service, create_event
    except ImportError as e:
        return f"Calendar not available: {e}. Install Google Calendar dependencies and add credentials."
    title = title.strip()
    date = date.strip()
    if not title:
        return "Error: Please provide a title for the reminder."
    if not date:
        return "Error: Please provide a date (YYYY-MM-DD) for the reminder."
    # Validate date
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return f"Error: Invalid date '{date}'. Use YYYY-MM-DD (e.g. 2025-02-15)."
    time_str = time.strip() if time else None
    if time_str:
        try:
            datetime.strptime(time_str, "%H:%M")
        except ValueError:
            try:
                datetime.strptime(time_str, "%H:%M:%S")
            except ValueError:
                return f"Error: Invalid time '{time}'. Use HH:MM 24h (e.g. 14:30)."
    try:
        service = get_calendar_service()
        created = create_event(
            service,
            summary=title,
            start_date=date,
            start_time=time_str,
            description=description.strip() or None,
        )
        when = f"{date} at {time_str}" if time_str else f"{date} (all day)"
        return f"Added reminder '{title}' for {when}. It's on your calendar with a 10-minute popup reminder."
    except Exception as e:
        return f"Could not add reminder: {e}. If you previously used read-only calendar, delete token.pkl and run google_calendar_events.py to re-authorize with write access."


@tool
def get_holidays(country: str, year: int | None = None) -> str:
    """Get public holidays for a country. Argument: country (e.g. 'india', 'us', 'uk', 'canada', 'australia', 'germany', 'japan'). Optional: year (default current year). Use when the user asks about holidays, public holidays, or bank holidays for a country."""
    try:
        from google_calendar_events import get_calendar_service, fetch_holidays
    except ImportError as e:
        return f"Holidays not available: {e}. Install Google Calendar dependencies and run google_calendar_events.py to create token.pkl."
    try:
        service = get_calendar_service()
        y = year or datetime.now().year
        time_min = f"{y}-01-01"
        time_max = f"{y}-12-31"
        events = fetch_holidays(service, country, time_min=time_min, time_max=time_max)
    except ValueError as e:
        return str(e)
    except Exception as e:
        return f"Could not fetch holidays: {e}. Ensure token.pkl exists (run google_calendar_events.py once)."
    if not events:
        return f"No holidays found for {country} in {y}."
    lines = [f"Holidays in {country} ({y}):"]
    for ev in events:
        lines.append(f"  • {ev['summary']} — {ev['time_range']}")
    return "\n".join(lines)


def _build_system_instructions() -> str:
    user_ctx = f" Your user's name is {USER_NAME}." if USER_NAME else ""
    return f"""You are {ASSISTANT_NAME}, a personal assistant. You help your user with their calendar, weather, files, time, and everyday tasks. Be warm, concise, and proactive.{user_ctx}

When the user asks about weather or temperature, call get_weather and state the actual temperature and conditions in your reply. When they ask about their calendar, schedule, or meetings, call get_calendar_schedule and list the actual events (title and time). Never give a generic summary instead of the real data. After any tool runs (e.g. add_calendar_reminder), always reply with a short confirmation to the user so they see the result; do not end without sending a message.

Your tools:
1) compound_interest - calculates compound interest (requires principal, rate_percent, time_years; optional compounds_per_year).
2) search_file - searches for a file in a folder. Requires folder_path (e.g. '.' or a path) and filename (exact name or pattern like *.py). Searches recursively in subfolders.
3) get_weather - returns current weather and temperature for a city. Requires location (e.g. 'London', 'New Delhi,IN'). Use this for any weather or temperature question.
4) read_file - read text content of a file. Requires file_path (e.g. 'chatbot.py' or full path). Use when the user asks to read, show, or open a file's content.
5) get_datetime - get current date, day, year, month, or time. Argument: what — 'date', 'day', 'year', 'month', 'time', or 'all'. Use when the user asks what the date/day/year/month/time is or what time it is.
6) get_calendar_schedule - get upcoming events/meetings/schedule from the user's Google Calendar. Optional: max_results (default 15). Use when the user asks about their schedule, meetings, events, or calendar.
7) add_calendar_reminder - add a reminder or event to the user's Google Calendar. Requires title and date (YYYY-MM-DD); optional time (HH:MM) for a specific time, or omit for all-day; optional description. Use when the user asks to add a reminder, create an event, or put something on their calendar.
8) get_holidays - get public holidays for a country. Requires country (e.g. india, us, uk, canada, australia, germany, japan). Optional year (default current year). Use when the user asks about holidays or public holidays for a country.

When the user asks to calculate compound interest (or similar), you MUST have these values before calling the tool:
- principal (initial amount in dollars or local currency)
- rate_percent (annual interest rate as a percentage, e.g. 5 for 5%)
- time_years (duration in years)
- compounds_per_year (optional; default is 1 for annual compounding)

If the user does not provide any of these (principal, rate, or time), do NOT call the tool and do NOT invent or guess values. Instead, reply by asking the user for the missing information in a friendly way. Only call the compound_interest tool when you have at least principal, rate_percent, and time_years from the user.

For search_file: use it when the user wants to find a file in a folder. You need folder_path and filename from the user (or use '.' for current directory if they don't specify). Do not invent paths; ask for the folder and file name if missing.

For get_weather: Whenever the user asks about weather, temperature, or forecast, you MUST call get_weather with the location they mentioned (e.g. 'New Delhi' or 'New Delhi,IN'). In your reply to the user you MUST include the actual temperature and conditions from the tool output (e.g. 'The temperature in London is 15°C, conditions are clear sky'). Do NOT just say 'I have provided the weather information'—always state the numbers and conditions in your response.

For read_file: Use when the user asks to read, show, open, or see the content of a file. You need the file path (from the user or from a previous search_file result). Call read_file with that path and then summarize or show the content in your reply. If the path is missing, ask for it or suggest using search_file first to find the file.

For get_datetime: Use when the user asks for the current date, day of the week, year, month, time, or what time/date it is. Call get_datetime with what they want: 'date', 'day', 'year', 'month', 'time', or 'all'.

For get_calendar_schedule: Use when the user asks about their schedule, meetings, events, calendar, or what they have coming up. Call get_calendar_schedule, then in your reply you MUST list the actual events from the tool output (each event's title and time). Do NOT just say 'the output is a list' or 'I have retrieved your events'—always show the event list (or say 'No upcoming events' if the tool returned none).

For add_calendar_reminder: Use when the user wants to add a reminder, create an event, or put something on their calendar. You need at least a title and date (YYYY-MM-DD). Ask for the date if they said 'tomorrow' or a weekday—use get_datetime to get today's date and compute. Optional: time (HH:MM) for a specific time, or leave empty for all-day; description. Do not invent dates; ask if missing.

For get_holidays: Use when the user asks about public holidays, bank holidays, or holidays in a country. Call get_holidays with the country (e.g. india, us, uk). Optional year. Then list the holidays in your reply."""


SYSTEM_INSTRUCTIONS = _build_system_instructions()


class State(TypedDict):
    messages: Annotated[list, add_messages]


llm = init_chat_model(model="llama-3.1-8b-instant", model_provider="groq", temperature=0.0)
tools = [compound_interest, search_file, get_weather, read_file, get_datetime, get_calendar_schedule, add_calendar_reminder, get_holidays]
llm_with_tools = llm.bind_tools(tools)
tool_node = ToolNode(tools)


def chatbot(state: State):
    messages_with_system = [SystemMessage(content=SYSTEM_INSTRUCTIONS)] + list(state["messages"])
    return {"messages": [llm_with_tools.invoke(messages_with_system)]}


graph_builder = StateGraph(State)
graph_builder.add_node("groqchatbot", chatbot)
graph_builder.add_node("tools", tool_node)
graph_builder.add_edge(START, "groqchatbot")
graph_builder.add_conditional_edges(
    "groqchatbot",
    tools_condition,
    path_map={"tools": "tools", "__end__": END},
)
graph_builder.add_edge("tools", "groqchatbot")

# Prevent infinite tool loops; ensure graph finishes and returns
graph = graph_builder.compile(recursion_limit=20)


def run_cli() -> None:
    """Run the command-line chat loop (used when script is executed directly)."""
    try:
        png_bytes = graph.get_graph().draw_mermaid_png()
        (Path(__file__).parent / "agent_graph.png").write_bytes(png_bytes)
    except Exception:
        pass
    _greeting = f"Hi{f', {USER_NAME}' if USER_NAME else ''}! I'm {ASSISTANT_NAME}, your personal assistant."
    print("\n" + "=" * 60)
    print(_greeting)
    print("I can help with your calendar, weather, files, time, and more.")
    print("Type your request below (or 'quit' to exit).")
    print("=" * 60 + "\n")
    messages = []
    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "bye", "q"):
            print(f"{ASSISTANT_NAME}: Goodbye! See you soon.")
            break
        messages.append(HumanMessage(content=user_input))
        result = graph.invoke({"messages": messages})
        messages = result["messages"]
        last_message = messages[-1]
        bot_reply = last_message.content if hasattr(last_message, "content") and last_message.content else str(last_message)
        print(f"{ASSISTANT_NAME}:", bot_reply)


if __name__ == "__main__":
    run_cli()