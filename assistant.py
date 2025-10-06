# assistant.py
import re
import time
import math
import requests
from datetime import datetime, timedelta
import spacy
from collections import deque

nlp = spacy.load("en_core_web_sm")

# simple in-memory reminders store (list of dicts)
reminders = []

# safe eval for math expressions: only allow digits, operators, parentheses, decimal point, math functions from math module
ALLOWED_RE = re.compile(r'^[0-9\.\+\-\*\/\^\%\(\) eE,]*$')
MATH_FUNCS = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}

def get_time_text():
    now = datetime.now()
    return now.strftime("The current time is %I:%M %p on %A, %B %d, %Y.")

def safe_eval(expr: str):
    # Replace ^ with ** for exponent
    expr = expr.replace("^", "**")
    # Basic safety check
    if not ALLOWED_RE.match(expr):
        # try to extract digits and basic ops only
        raise ValueError("Expression contains invalid characters.")
    # block __, import, os, sys, etc. (extra safety)
    if "__" in expr or "import" in expr or "os." in expr or "sys." in expr:
        raise ValueError("Unsafe expression.")
    # evaluate using eval with restricted globals
    try:
        result = eval(expr, {"__builtins__": None, **MATH_FUNCS}, {})
    except Exception as e:
        raise ValueError(f"Could not evaluate expression: {e}")
    return result

def duckduckgo_instant_answer(query: str, max_chars=600):
    """Uses DuckDuckGo Instant Answer API (no key) to fetch short summary."""
    params = {"q": query, "format": "json", "no_html": 1, "skip_disambig": 1}
    r = requests.get("https://api.duckduckgo.com/", params=params, timeout=10)
    if r.status_code != 200:
        return None
    data = r.json()
    abstract = data.get("Abstract") or data.get("AbstractText") or ""
    if not abstract:
        # fallback to RelatedTopics brief
        items = data.get("RelatedTopics", [])
        if items:
            # pick first textual snippet
            for it in items:
                if isinstance(it, dict):
                    text = it.get("Text")
                    if text:
                        abstract = text
                        break
    if abstract:
        return abstract[:max_chars] + ("..." if len(abstract) > max_chars else "")
    return None

def extract_intent(text: str):
    doc = nlp(text.lower())
    # keywords simple matching
    if any(tok.lemma_ in ("time", "hour", "minute") for tok in doc):
        return "time"
    if any(tok.lemma_ in ("remind", "reminder", "remember") for tok in doc):
        return "reminder"
    if any(tok.lemma_ in ("search", "find", "look") for tok in doc):
        return "search"
    if any(tok.lemma_ in ("calculate","compute","solve","what") for tok in doc):
        # detect if math expression exists by numbers or operators
        if re.search(r'[\d\+\-\*\/\^%()]', text):
            return "math"
        # else still fallback to search
        return "search"
    # fallback: if contains math-like pattern
    if re.search(r'^[\d\.\s\+\-\*\/\^%()]+$', text.strip()):
        return "math"
    return "chat"

def parse_reminder(text: str):
    # very simple parse: look for "at HH[:MM] [AM/PM]" or "in N minutes/hours"
    text_lower = text.lower()
    m_at = re.search(r'at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', text_lower)
    if m_at:
        hr = int(m_at.group(1))
        mn = int(m_at.group(2) or 0)
        ampm = m_at.group(3)
        if ampm:
            ampm = ampm.lower()
            if ampm == 'pm' and hr != 12:
                hr += 12
            if ampm == 'am' and hr == 12:
                hr = 0
        now = datetime.now()
        dt = now.replace(hour=hr, minute=mn, second=0, microsecond=0)
        if dt < now:
            dt += timedelta(days=1)
        return dt
    m_in = re.search(r'in\s+(\d+)\s+(minute|minutes|hour|hours|day|days)', text_lower)
    if m_in:
        val = int(m_in.group(1))
        unit = m_in.group(2)
        now = datetime.now()
        if "minute" in unit:
            return now + timedelta(minutes=val)
        if "hour" in unit:
            return now + timedelta(hours=val)
        if "day" in unit:
            return now + timedelta(days=val)
    return None

def add_reminder(text: str):
    dt = parse_reminder(text)
    reminder = {"text": text, "when": dt.isoformat() if dt else None, "created_at": datetime.now().isoformat()}
    reminders.append(reminder)
    if dt:
        when_str = dt.strftime("%I:%M %p on %B %d, %Y")
        return f"Reminder set for {when_str}: \"{text}\""
    else:
        return f"Reminder recorded: \"{text}\". (No specific time parsed.)"

def handle_query(text: str):
    intent = extract_intent(text)
    if intent == "time":
        reply = get_time_text()
        return {"intent": "time", "reply": reply}
    if intent == "math":
        # try to extract expression - naive: remove words like "what is"
        expr = text.lower()
        expr = re.sub(r'what is|calculate|compute|solve|answer of|the result of', '', expr)
        expr = expr.strip().rstrip('?')
        # try direct safe_eval
        try:
            result = safe_eval(expr)
            return {"intent": "math", "reply": f"The result is {result}."}
        except Exception:
            # fallback to DuckDuckGo or tell user to provide a clearer math expression
            return {"intent": "math", "reply": "I couldn't evaluate that expression safely. Try a simpler math expression like '7 * 8' or use 'search' for knowledge queries."}
    if intent == "search":
        brief = duckduckgo_instant_answer(text)
        if brief:
            return {"intent": "search", "reply": brief}
        else:
            return {"intent": "search", "reply": "I couldn't find a short summary. Try a different query or check the browser for full results."}
    if intent == "reminder":
        reply = add_reminder(text)
        return {"intent": "reminder", "reply": reply}
    # fallback chat (echo)
    return {"intent": "chat", "reply": "I can tell the time, do math, do quick web summaries, and set a basic reminder. Try: 'What time is it?', 'Calculate 7 * 8', 'Search latest AI news', or 'Remind me at 3 PM to call mom'."}
