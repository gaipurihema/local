"""
LOCAL — Stateful LangGraph + Gemini 2.5 Flash Voice Travel Agent (v4.0)

Stack orchestration:
  - LLM + Agent : Gemini 2.5 Flash (REST API / gemini-2.5-flash) + LangGraph StateGraph
                  (uses real langgraph.graph.StateGraph when installed, with a drop-in
                   typed runner fallback so the backend always runs cleanly)
  - Vector DB   : Supabase (pgvector) semantic search via Gemini text-embedding-004,
                  falling back to local lexical RAG when Supabase keys aren't set
  - Maps        : Google Maps Routes API v2 for live distances & transit durations
  - Voice       : Sarvam AI (Saaras STT + Bulbul TTS) exposed via /api/stt and /api/tts
  - Web Facts   : Wikipedia & DuckDuckGo Instant Answer strictly for uncovered places
                  or explicit online fact-checks
"""
from __future__ import annotations

import html
import json
import os
import re
import urllib.parse
import urllib.request
from typing import Any, Callable, TypedDict

from services import google_maps_routes, sarvam_voice, supabase_vector

try:
    from langgraph.graph import END as LG_END, StateGraph as LG_StateGraph  # type: ignore
    HAS_LANGGRAPH = True
except Exception:
    LG_END = "__end__"
    LG_StateGraph = None
    HAS_LANGGRAPH = False

USER_AGENT = "LOCAL-Vizag-LangGraphAgent/4.0 (https://localhost; community travel guide)"
HTTP_TIMEOUT = 6

LANGUAGES: list[dict[str, str]] = [
    {"code": "en", "label": "English", "short": "EN", "speech": "en-IN"},
    {"code": "te", "label": "తెలుగు", "short": "తెలుగు", "speech": "te-IN"},
    {"code": "hi", "label": "हिन्दी", "short": "हिन्दी", "speech": "hi-IN"},
    {"code": "ta", "label": "தமிழ்", "short": "தமிழ்", "speech": "ta-IN"},
    {"code": "kn", "label": "ಕನ್ನಡ", "short": "ಕನ್ನಡ", "speech": "kn-IN"},
    {"code": "ml", "label": "മലയാളം", "short": "മലയാളം", "speech": "ml-IN"},
    {"code": "bn", "label": "বাংলা", "short": "বাংলা", "speech": "bn-IN"},
    {"code": "mr", "label": "मराठी", "short": "मराठी", "speech": "mr-IN"},
    {"code": "fr", "label": "Français", "short": "FR", "speech": "fr-FR"},
    {"code": "es", "label": "Español", "short": "ES", "speech": "es-ES"},
    {"code": "de", "label": "Deutsch", "short": "DE", "speech": "de-DE"},
    {"code": "ja", "label": "日本語", "short": "日本語", "speech": "ja-JP"},
]

LANG_BY_CODE = {lang["code"]: lang for lang in LANGUAGES}

TELUGLISH_MAP = {
    "lo": "in",
    "unte": "available",
    "cheppava": "tell me",
    "cheppandi": "tell me",
    "cheppu": "tell me",
    "ekkada": "where",
    "gurinchi": "about",
    "manchi": "best",
    "baguntundi": "good",
    "tinali": "eat food",
    "chudali": "visit see",
    "vellali": "visit go",
    "enti": "what",
    "ela": "how",
    "epudu": "when",
    "eppudu": "when",
    "samayam": "time",
    "bhojanam": "food",
    "daggaralo": "nearby",
    "pradesalu": "places",
    "kathalu": "stories",
    "takkuva": "low budget",
    "kharchu": "budget",
    "dabbu": "budget",
}

NON_PLACE_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being", "am",
    "what", "who", "where", "when", "why", "how", "which", "tell", "me", "us",
    "about", "in", "on", "at", "of", "to", "for", "and", "or", "from", "with",
    "without", "within", "under", "below", "around", "upto", "up",
    "can", "could", "would", "should", "will", "shall", "may", "might", "must",
    "you", "please", "give", "show", "do", "does", "did", "have", "has", "had",
    "my", "i", "we", "our", "your", "it", "its", "this", "that", "these", "those",
    "there", "their", "here", "near", "nearby", "best", "good", "nice", "great",
    "some", "any", "only", "just", "very", "too", "really", "actually", "also",
    "then", "next", "after", "before", "want", "need", "like", "know", "more",
    "info", "information", "details", "help", "find", "plan", "planning", "trip",
    "trips", "tour", "travel", "travelling", "traveling", "itinerary", "route",
    "routes", "schedule", "guide", "day", "days", "hour", "hours", "hr", "hrs",
    "h", "min", "mins", "minute", "minutes", "time", "times", "morning",
    "afternoon", "evening", "night", "today", "tomorrow", "tonight", "weekend",
    "week", "full", "half", "short", "quick", "long", "whole", "entire", "all",
    "trim", "expand", "adjust", "change", "update", "make", "build", "create",
    "suggest", "recommend", "spot", "spots", "place", "places", "visit", "see",
    "go", "going", "stay", "staying", "reach", "get", "spend", "explore",
    "budget", "budgets", "budgeted", "friendly", "cheap", "cheapest", "low",
    "tight", "small", "affordable", "economical", "economy", "cost", "costs",
    "price", "prices", "money", "expense", "expenses", "spending",
    "rs", "rupee", "rupees", "inr", "bucks", "dollar", "dollars", "usd", "per",
    "person", "people", "head", "total", "max", "maximum", "min", "minimum",
    "less", "mid", "range", "luxury", "free", "value", "student", "students",
    "solo", "couple", "couples", "friends", "friend", "family", "families",
    "kids", "kid", "child", "children", "parents", "elderly", "senior", "group",
    "relax", "relaxing", "relaxed", "peaceful", "quiet", "calm", "fun", "chill",
    "easy", "fast", "slow", "covered", "hidden", "famous", "popular", "top",
    "must", "local", "authentic", "traditional", "cultural", "culture",
    "food", "foods", "eat", "eating", "snack", "snacks", "street", "breakfast",
    "lunch", "dinner", "brunch", "tea", "coffee", "veg", "vegetarian", "nonveg",
    "non", "spicy", "seafood", "meal", "meals", "restaurant", "restaurants",
    "cafe", "cafes", "craft", "crafts", "handicraft", "handicrafts", "artisan",
    "artisans", "shop", "shopping", "souvenir", "souvenirs", "toy", "toys",
    "market", "markets", "heritage", "history", "historical", "museum", "museums",
    "beach", "beaches", "coast", "coastal", "sea", "sunset", "sunrise", "view",
    "views", "viewpoint", "nature", "scenic", "hill", "hills", "temple", "temples",
    "church", "spiritual", "religious", "walk", "walking", "auto", "autos", "bus",
    "buses", "public", "transport", "cab", "cabs", "taxi", "car", "drive",
    "bike", "scooty", "scooter", "rental", "rent", "train", "metro", "transit",
    "stop", "stops", "story", "stories", "voice", "voices", "fact", "facts",
    "verified", "verify", "check", "online", "web", "internet", "source",
    "sources", "saved", "save", "bookmark", "bookmarks", "bookmarked", "offline",
    "list", "vizag", "visakhapatnam", "andhra", "pradesh", "india", "city",
    "town", "old", "one", "area", "side", "part", "way", "start", "end",
    "starting", "ending", "something", "anything", "everything", "first",
    "summer", "winter", "monsoon", "rainy", "weather", "hot", "cool", "comfortable",
    "safe", "safety", "photo", "photos", "photography", "available", "possible",
    "worth", "into", "between", "along", "during",
}

APP_KNOWN_PLACES = {
    "yarada", "kurupam", "etikoppaka", "kursura", "rk beach", "ramakrishna beach",
    "ross hill", "punugulu", "one town", "mvp colony", "ankudu", "dolphin's nose",
    "dolphins nose", "submarine museum", "spice ledger", "coastal lamp", "mirchi bajji",
}

GENERIC_BAD_TITLES = {
    "evening", "morning", "afternoon", "night", "food", "street food", "good", "best",
    "plan", "route", "itinerary", "story", "stories", "market", "beach", "craft", "crafts",
    "history", "fact", "place", "places", "trip", "travel", "hour", "hours", "time", "local",
    "budget", "low budget", "cheap", "money", "rupee", "indian rupee", "friends", "family",
}

SCRIPT_RANGES = [
    ("te", 0x0C00, 0x0C7F),
    ("ta", 0x0B80, 0x0BFF),
    ("kn", 0x0C80, 0x0CFF),
    ("ml", 0x0D00, 0x0D7F),
    ("bn", 0x0980, 0x09FF),
    ("hi", 0x0900, 0x097F),
    ("ja", 0x3040, 0x30FF),
]

DEFAULT_ROUTES = {
    "2h": {
        "name": "Quick Old Town Walk",
        "meta": "2 stops · 3.8 km · 14 min transit",
        "badge": "2 hrs · 2 stops",
        "budget": "Under ₹600",
        "transport": "Auto + Walk",
        "allow": ["2h"],
    },
    "4h": {
        "name": "Afternoon Heritage & Coast Loop",
        "meta": "3 stops · 11.4 km · 45 min transit",
        "badge": "4 hrs · 3 stops",
        "budget": "Under ₹1,200",
        "transport": "Auto + Walk",
        "allow": ["2h", "4h"],
    },
    "full": {
        "name": "Full-Day Vizag & Coast Trail",
        "meta": "4 stops · 29.9 km · 1 hr 20 min transit",
        "badge": "8 hrs · 5 stops",
        "budget": "Under ₹2,400",
        "transport": "Car & Walk",
        "allow": ["2h", "4h", "full"],
    },
}

DEFAULT_STOPS = [
    {
        "id": "kurupam-market",
        "minDur": "2h",
        "time": "15:30 – 16:30",
        "title": "Kurupam Market Spice Lanes",
        "transit": "Start · 0 km",
        "cost": "Free walk (optional ₹60 tea/snacks)",
        "description": "Walk Old Town's 1920s spice merchants and hear Rao garu's story on sea-salt trade.",
        "storyId": "kurupam-spice",
        "tags": ["heritage", "market", "spice", "old town", "one town", "history", "walk"],
    },
    {
        "id": "ross-hill",
        "minDur": "2h",
        "time": "16:45 – 17:45",
        "title": "Ross Hill Church & Harbour Overlook",
        "transit": "3.8 km · 14 min auto (~₹90–₹130, or ₹20 bus)",
        "cost": "Free entry",
        "description": "Panoramic harbour view from one of Vizag's three sacred hills; quiet breeze before sunset.",
        "storyId": None,
        "tags": ["view", "sunset", "church", "hill", "heritage", "harbour"],
    },
    {
        "id": "rk-beach",
        "minDur": "4h",
        "time": "18:05 – 19:30",
        "title": "RK Beach & Punugulu Stalls",
        "transit": "7.6 km · 18 min auto (~₹150–₹200, or ₹25 bus)",
        "cost": "Beach free · INS Kursura ~₹70 · Punugulu & bajji ~₹80–₹120",
        "description": "Evening walk past INS Kursura Submarine Museum followed by hot punugulu and coconut chutney.",
        "storyId": "ins-kursura",
        "altStoryId": "punugulu-chutney",
        "tags": ["beach", "evening", "food", "punugulu", "submarine", "kursura", "sunset"],
    },
    {
        "id": "yarada-headland",
        "minDur": "full",
        "time": "10:00 – 12:30",
        "title": "Yarada Headland & Fishing Cove",
        "transit": "18.5 km · Morning drive",
        "cost": "Beach entry ~₹30 · snacks ~₹200",
        "description": "Morning coastal drive to Yarada Beach with Satyam Naidu's oral history of the cliffside lamp.",
        "storyId": "yarada-lamp",
        "tags": ["beach", "coast", "morning", "yarada", "lighthouse", "lamp", "nature"],
    },
]


class AgentState(TypedDict, total=False):
    raw_query: str
    requested_lang: str
    target_lang: dict[str, str]
    query_en: str
    stories: list[dict[str, Any]]
    routes: dict[str, Any]
    stops: list[dict[str, Any]]
    bookmarks: list[str]
    active_duration: str
    history: list[dict[str, Any]]
    reviews_stats: dict[str, Any]
    prefs: dict[str, Any]
    intent: dict[str, Any]
    local_matches: list[dict[str, Any]]
    top_local_score: float
    vector_source: str
    external_dest: str | None
    maps_route: dict[str, Any] | None
    web_facts: list[dict[str, str]]
    route_context: str
    route_action: dict[str, str] | None
    set_trip_duration: str | None
    reply_en: str
    final_reply: str
    mode: str


class _SimpleStateGraph:
    """Drop-in fallback when langgraph package isn't installed yet."""

    def __init__(self) -> None:
        self._nodes: dict[str, Callable[[AgentState], AgentState]] = {}
        self._edges: list[tuple[str, str]] = []
        self._entry: str = ""

    def add_node(self, name: str, fn: Callable[[AgentState], AgentState]) -> None:
        self._nodes[name] = fn

    def set_entry_point(self, name: str) -> None:
        self._entry = name

    def add_edge(self, src: str, dst: str) -> None:
        self._edges.append((src, dst))

    def compile(self):
        edge_map = dict(self._edges)

        class _Compiled:
            def __init__(self, nodes, entry, edges):
                self.nodes = nodes
                self.entry = entry
                self.edges = edges

            def invoke(self, state: AgentState) -> AgentState:
                cur = self.entry
                current = dict(state)
                while cur and cur != LG_END:
                    update = self.nodes[cur](current)
                    if isinstance(update, dict):
                        current.update(update)
                    cur = self.edges.get(cur, LG_END)
                return current

        return _Compiled(self._nodes, self._entry, edge_map)


def detect_script_lang(text: str, fallback: str = "en") -> str:
    counts: dict[str, int] = {}
    for ch in text:
        cp = ord(ch)
        for code, start, end in SCRIPT_RANGES:
            if start <= cp <= end:
                counts[code] = counts.get(code, 0) + 1
                break
        if 0x4E00 <= cp <= 0x9FFF:
            counts["ja"] = counts.get("ja", 0) + 1
    if not counts:
        return fallback if fallback in LANG_BY_CODE else "en"
    best = max(counts, key=counts.get)
    if best == "hi" and fallback == "mr":
        return "mr"
    return best


def normalize_teluglish(text: str) -> str:
    return re.sub(r"\b[a-zA-Z]+\b", lambda m: TELUGLISH_MAP.get(m.group(0).lower(), m.group(0)), text or "")


def _http_get_json(url: str, timeout: int = HTTP_TIMEOUT) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _http_post_json(url: str, payload: dict[str, Any], timeout: int = 12) -> Any:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def translate_text(text: str, target_lang: str, source_lang: str = "auto") -> str:
    clean = (text or "").strip()
    if not clean or target_lang == source_lang:
        return clean
    if target_lang == "en" and source_lang == "en":
        return clean
    try:
        params = urllib.parse.urlencode({"client": "gtx", "sl": source_lang, "tl": target_lang, "dt": "t", "q": clean[:1800]})
        data = _http_get_json(f"https://translate.googleapis.com/translate_a/single?{params}", timeout=5)
        if isinstance(data, list) and data and isinstance(data[0], list):
            out = "".join(p[0] for p in data[0] if p and isinstance(p[0], str)).strip()
            if out:
                return out
    except Exception:
        pass
    try:
        src = source_lang if source_lang != "auto" else "en"
        if src != target_lang:
            params = urllib.parse.urlencode({"q": clean[:480], "langpair": f"{src}|{target_lang}"})
            data = _http_get_json(f"https://api.mymemory.translated.net/get?{params}", timeout=5)
            out = ((data or {}).get("responseData") or {}).get("translatedText", "").strip()
            if out and "MYMEMORY WARNING" not in out.upper():
                return html.unescape(out)
    except Exception:
        pass
    return clean


def _tokenize(text: str, include_city: bool = False) -> set[str]:
    words = re.findall(r"[a-z]+", (text or "").lower())
    drop = NON_PLACE_WORDS - ({"vizag", "visakhapatnam", "andhra", "pradesh", "india"} if include_city else set())
    return {w for w in words if len(w) > 1 and w not in drop}


def _clean_snippet(text: str, max_len: int = 380) -> str:
    cleaned = re.sub(r"<[^>]+>", "", html.unescape(text or ""))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) <= max_len:
        return cleaned
    cut = cleaned[:max_len].rsplit(".", 1)[0]
    return (cut + ".") if len(cut) >= 120 else (cleaned[:max_len].rsplit(" ", 1)[0] + "…")


def _extract_budget(query_en: str) -> dict[str, Any]:
    q = (query_en or "").lower().replace(",", "")
    amount: int | None = None
    patterns = [
        r"(?:₹|rs\.?|inr)\s*(\d+(?:\.\d+)?)\s*(k)?\b",
        r"\b(\d+(?:\.\d+)?)\s*(k)?\s*(?:rs\.?|rupees?|inr|bucks)\b",
        r"\b(?:budget|under|within|below|upto|up\s+to|max|maximum)\s+(?:of|is|around|₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(k)?\b",
        r"\b(?:in|for|with|have)\s+(?:a\s+)?(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(k)?\b(?!\s*(?:h|hr|hrs|hour|hours|day|days|min|mins|people|person|persons|friends|kids|stops?)\b)",
    ]
    for pat in patterns:
        m = re.search(pat, q)
        if m:
            val = float(m.group(1)) * (1000 if m.group(2) == "k" else 1)
            if 50 <= val <= 100000:
                amount = int(round(val))
                break

    tier: str | None = None
    if amount is not None:
        tier = "low" if amount <= 600 else ("mid" if amount <= 1500 else "full")
    elif any(k in q for k in ["free", "no money", "zero budget"]):
        tier = "free"
    elif any(k in q for k in ["budget", "cheap", "cheapest", "low budget", "tight budget", "affordable", "economical", "student", "save money", "less money", "inexpensive"]):
        tier = "low"
    elif any(k in q for k in ["luxury", "premium", "splurge"]):
        tier = "full"

    return {"amount": amount, "tier": tier, "mentioned": amount is not None or tier is not None}


def _extract_preferences(query_en: str) -> dict[str, Any]:
    q = (query_en or "").lower()
    budget = _extract_budget(q)

    dur: str | None = None
    if re.search(r"\b(1|2|one|two)\s*(h|hr|hrs|hour|hours)\b", q) or any(k in q for k in ["trim", "shorter", "quick walk", "quick route", "short plan", "short trip"]):
        dur = "2h"
    elif re.search(r"\b(full|whole|entire|all|1|one|2|two)\s*day(s)?\b|\b(6|7|8|9|10)\s*(h|hr|hrs|hour|hours)\b", q) or "expand" in q or "weekend" in q:
        dur = "full"
    elif re.search(r"\b(3|4|5|three|four|five|half)\s*(h|hr|hrs|hour|hours|day)\b", q):
        dur = "4h"

    group = next(
        (label for label, kws in [
            ("friends", ["friends", "friend", "gang", "squad"]),
            ("family", ["family", "kids", "children", "parents", "elderly"]),
            ("couple", ["couple", "partner", "date", "romantic"]),
            ("solo", ["solo", "alone", "myself"]),
            ("student", ["student", "students", "college"]),
        ] if any(k in q for k in kws)),
        None,
    )

    interests = [
        label for label, kws in [
            ("food", ["food", "eat", "snack", "snacks", "street food", "punugulu", "bajji", "veg", "vegetarian", "breakfast", "lunch", "dinner", "meal"]),
            ("crafts", ["craft", "crafts", "etikoppaka", "toy", "toys", "artisan", "handicraft", "shopping", "souvenir"]),
            ("heritage", ["heritage", "history", "historical", "market", "kurupam", "spice", "museum", "submarine", "kursura"]),
            ("beach", ["beach", "coast", "sunset", "sea", "yarada", "rk beach", "relax", "relaxing", "chill"]),
            ("views", ["hill", "ross hill", "view", "viewpoint", "harbour", "church", "peaceful", "quiet"]),
        ] if any(k in q for k in kws)
    ]

    transport = None
    if any(k in q for k in ["bus", "public transport"]):
        transport = "Public bus + Walk"
    elif any(k in q for k in ["walk", "walking", "on foot"]):
        transport = "Walking"
    elif any(k in q for k in ["bike", "scooty", "scooter"]):
        transport = "Bike/Scooty"
    elif any(k in q for k in ["cab", "taxi", "car", "drive"]):
        transport = "Cab/Car"
    elif "auto" in q:
        transport = "Auto + Walk"

    return {"budget": budget, "dur": dur, "group": group, "interests": interests, "transport": transport}


def _detect_intent(query_en: str, prefs: dict[str, Any]) -> dict[str, Any]:
    q = (query_en or "").lower().strip()
    words = set(re.findall(r"[a-z]+", q))

    is_greeting = bool(words & {"hi", "hello", "hey", "namaste", "vanakkam", "namaskaram"}) and len(words) <= 4
    is_help = any(k in q for k in ("what can you do", "who are you", "how do you work", "help me")) and not prefs["budget"]["mentioned"] and not prefs["dur"]
    is_timings = any(k in q for k in ("stop timings", "timings", "timing", "what time", "schedule", "opening hours"))
    is_budget_tips = any(k in q for k in ("budget tips", "cheaper", "bus option", "bus options", "how to save", "public bus", "auto fare", "transport"))
    is_stories_list = any(k in q for k in ("local stories", "any stories", "stories nearby", "show stories", "tell me a story", "local voices"))
    is_food_only = any(k in q for k in ("where to eat", "local food", "food spots", "food nearby", "street food", "punugulu", "snacks", "dinner", "lunch", "breakfast")) and not prefs["dur"] and not prefs["budget"]["mentioned"] and "itinerary" not in q and "route" not in q
    is_directions = any(k in q for k in ("how to reach", "how do i reach", "how to go", "directions to", "distance to", "how far"))
    is_reviews = any(k in q for k in ("review", "reviews", "rating", "ratings", "rated", "top rated", "best rated", "highest rated", "statistics", "stats", "comments", "feedback", "what do people say", "how good is", "popular places", "most liked"))
    is_saved = any(k in q for k in ("saved", "save", "bookmark", "bookmarked", "offline", "my list"))
    is_fact_check = any(k in q for k in ("fact check", "verify", "is it true", "really true", "verified", "check online", "web source"))

    has_plan_words = any(k in q for k in (
        "plan", "itinerary", "route", "how to spend", "how should i spend",
        "where to go", "where should i go", "where can i go",
        "places to visit", "trip", "tour", "day out", "trim", "expand",
    ))
    is_plan = (bool(prefs["dur"]) or prefs["budget"]["mentioned"] or has_plan_words) and not (is_timings or is_budget_tips or is_directions or is_reviews)

    if (
        any(k in q for k in ("what is ", "who is ", "who built ", "when was ", "tell me about ", "history of ", "where is "))
        and not prefs["dur"]
        and not prefs["budget"]["mentioned"]
        and not any(k in q for k in ("plan", "itinerary", "route"))
    ):
        is_plan = False

    return {
        "is_greeting": is_greeting,
        "is_help": is_help,
        "is_timings": is_timings,
        "is_budget_tips": is_budget_tips,
        "is_stories_list": is_stories_list,
        "is_food_only": is_food_only,
        "is_directions": is_directions,
        "is_reviews": is_reviews,
        "is_saved": is_saved,
        "is_fact_check": is_fact_check,
        "is_plan": is_plan,
    }


def _extract_explicit_external_destination(query_en: str, matched_stories: list[dict[str, Any]], stops: list[dict[str, Any]]) -> str | None:
    q = re.sub(r"\s+", " ", re.sub(r"[?!.,;:\"'()]+", " ", (query_en or "").strip())).strip()
    candidate = ""
    for pat in [
        r"\b(?:tell\s+me\s+about|what\s+is|who\s+is|who\s+built|where\s+is|when\s+was|history\s+of|how\s+to\s+reach|how\s+to\s+visit|facts\s+about|guide\s+to)\s+(.+)$",
        r"\b(?:plan\s+(?:a\s+)?(?:trip|visit|tour|itinerary|day)?\s*(?:to|for|at|around))\s+(.+)$",
        r"\b(?:trip|visit|tour|itinerary|travel)\s+(?:to|for|around)\s+(.+)$",
        r"\b(?:places\s+to\s+visit|things\s+to\s+do|best\s+places)\s+(?:in|near|around)\s+(.+)$",
    ]:
        m = re.search(pat, q, flags=re.IGNORECASE)
        if m:
            candidate = m.group(1).strip()
            break
    if not candidate:
        return None
    candidate = re.split(
        r"\b(?:under|within|below|for|with|in\s+a\s+budget|in\s+budget|on\s+a\s+budget|in\s+\d|rs\.?|rupees?|inr|₹|next|this|tomorrow|today|weekend)\b",
        candidate, maxsplit=1, flags=re.IGNORECASE,
    )[0].strip()
    place_words = [w for w in re.findall(r"[a-zA-Z]+", candidate) if len(w) > 1 and w.lower() not in NON_PLACE_WORDS]
    if not place_words:
        return None

    covered_text = " ".join(APP_KNOWN_PLACES)
    for s in matched_stories:
        covered_text += " " + " ".join(str(s.get(k, "")) for k in ("title", "summary", "location", "category", "noteBody"))
    for st in stops:
        covered_text += " " + str(st.get("title", "")) + " " + " ".join(st.get("tags", []))
    covered_tokens = _tokenize(covered_text, include_city=True)
    return " ".join(place_words[:4]) if any(w.lower() not in covered_tokens for w in place_words) else None


def retrieve_local_stories(query_en: str, stories: list[dict[str, Any]], limit: int = 3) -> tuple[list[dict[str, Any]], float]:
    q_low = (query_en or "").lower()
    q_tokens = _tokenize(query_en)
    scored: list[tuple[float, dict[str, Any]]] = []
    for story in stories or []:
        title = str(story.get("title", ""))
        body = " ".join([
            str(story.get("summary", "")),
            str(story.get("location", "")),
            str(story.get("category", "")),
            str(story.get("speakerName", "")),
            str(story.get("noteBody", "")),
            " ".join(story.get("transcriptEn", []) if isinstance(story.get("transcriptEn"), list) else []),
        ])
        title_tokens = _tokenize(title)
        body_tokens = _tokenize(body)
        full_low = f"{title} {body}".lower()
        score = len(q_tokens & title_tokens) * 3.8 + len(q_tokens & body_tokens) * 1.4
        for phrase in ("ins kursura", "kursura", "rk beach", "kurupam market", "kurupam", "ross hill", "yarada", "etikoppaka", "punugulu", "mirchi bajji", "submarine", "dolphin's nose", "dolphins nose", "lighthouse", "ankudu", "lacquerware", "spice ledger", "coastal lamp"):
            if phrase in q_low and phrase in full_low:
                score += 4.5
        all_story_tokens = title_tokens | body_tokens
        words_low = set(re.findall(r"[a-z]+", q_low))
        for q_syn, s_syn in [
            ({"food", "eat", "snack", "snacks", "chutney", "bajji", "punugulu", "dinner", "lunch", "breakfast", "veg"}, {"food", "punugulu", "chutney"}),
            ({"craft", "crafts", "toy", "toys", "wood", "wooden", "artisan", "gi", "handicraft"}, {"crafts", "etikoppaka", "ankudu", "lacquerware"}),
            ({"navy", "ship", "submarine", "museum", "naval"}, {"kursura", "submarine", "naval"}),
            ({"lamp", "light", "lighthouse", "cliff", "fisherman", "fishermen", "boat", "catamaran"}, {"yarada", "lamp", "catamaran"}),
            ({"market", "trade", "spice", "spices", "chilli", "salt", "ledger"}, {"kurupam", "spice", "ledger"}),
        ]:
            if (words_low & q_syn) and (all_story_tokens & s_syn):
                score += 2.6
        if score >= 2.6:
            scored.append((score, story))
    scored.sort(key=lambda item: item[0], reverse=True)
    return ([item[1] for item in scored[:limit]], scored[0][0]) if scored else ([], 0.0)


def _is_relevant_web_result(subject: str, title: str, extract: str) -> float:
    title_low = (title or "").strip().lower()
    extract_low = (extract or "").strip().lower()
    core_tokens = _tokenize(subject, include_city=False) or _tokenize(subject, include_city=True)
    if not core_tokens or title_low in GENERIC_BAD_TITLES:
        return 0.0
    title_tokens = _tokenize(title, include_city=True)
    extract_tokens = _tokenize(extract, include_city=True)
    title_hits = len(core_tokens & title_tokens)
    extract_hits = len(core_tokens & extract_tokens)
    exact_title = len(subject) >= 4 and subject.lower() in title_low
    exact_extract = len(subject) >= 4 and subject.lower() in extract_low
    if title_hits == 0 and not exact_title and (extract_hits < len(core_tokens) or not exact_extract):
        return 0.0
    score = title_hits * 4.0 + extract_hits * 1.2 + (5.0 if exact_title else 0.0) + (2.0 if exact_extract else 0.0)
    if any(k in extract_low for k in ("visakhapatnam", "vizag", "andhra pradesh", "bay of bengal", "india", "temple", "beach", "valley", "hill", "museum", "fort")):
        score += 1.0
    return score


def fetch_verified_web_facts(subject: str) -> list[dict[str, str]]:
    subject = (subject or "").strip()
    if not subject or len(subject) < 3:
        return []
    candidates: list[tuple[float, dict[str, str]]] = []
    seen_urls: set[str] = set()
    search_queries = [subject]
    if not any(c in subject.lower() for c in ("visakhapatnam", "vizag", "hyderabad", "chennai", "delhi", "mumbai", "bengaluru", "bangalore", "kolkata", "goa", "jaipur", "kerala", "araku", "tirupati", "paris", "tokyo", "london")):
        search_queries.append(f"{subject} Visakhapatnam")

    for sq in search_queries[:2]:
        if candidates:
            break
        try:
            params = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": sq, "srlimit": 4, "format": "json", "utf8": 1})
            search_data = _http_get_json(f"https://en.wikipedia.org/w/api.php?{params}", timeout=HTTP_TIMEOUT)
            for hit in (((search_data or {}).get("query") or {}).get("search") or [])[:4]:
                title = str(hit.get("title", "")).strip()
                if not title:
                    continue
                encoded = urllib.parse.quote(title.replace(" ", "_"), safe="")
                try:
                    summary = _http_get_json(f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}", timeout=HTTP_TIMEOUT)
                    if (summary or {}).get("type") == "disambiguation":
                        continue
                    extract = _clean_snippet(str((summary or {}).get("extract", "")), 400)
                    page_url = (((summary or {}).get("content_urls") or {}).get("desktop") or {}).get("page") or f"https://en.wikipedia.org/wiki/{encoded}"
                except Exception:
                    extract = _clean_snippet(str(hit.get("snippet", "")), 280)
                    page_url = f"https://en.wikipedia.org/wiki/{encoded}"
                if extract and page_url not in seen_urls:
                    rel = _is_relevant_web_result(subject, title, extract)
                    if rel >= 4.0:
                        seen_urls.add(page_url)
                        candidates.append((rel, {"title": title, "snippet": extract, "url": page_url, "source": "Wikipedia"}))
        except Exception:
            pass

    if not candidates:
        try:
            params = urllib.parse.urlencode({"q": subject, "format": "json", "no_html": 1, "skip_disambig": 1})
            ddg = _http_get_json(f"https://api.duckduckgo.com/?{params}", timeout=HTTP_TIMEOUT)
            abstract = _clean_snippet(str((ddg or {}).get("AbstractText", "")), 380)
            url = str((ddg or {}).get("AbstractURL", "")).strip()
            heading = str((ddg or {}).get("Heading", "")).strip() or subject
            if abstract and url and _is_relevant_web_result(subject, heading, abstract) >= 4.0:
                candidates.append((5.0, {"title": heading, "snippet": abstract, "url": url, "source": str((ddg or {}).get("AbstractSource", "")).strip() or "Web Reference"}))
        except Exception:
            pass

    candidates.sort(key=lambda i: i[0], reverse=True)
    return [i[1] for i in candidates[:2]]


def _merge_community_stops(base_stops: list[dict[str, Any]], stories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Include newly added community story locations as real itinerary stops."""
    merged = list(base_stops or DEFAULT_STOPS)
    existing_titles = {str(st.get("title", "")).lower() for st in merged}
    existing_locs = {str(st.get("location", "")).lower() for st in merged if st.get("location")}

    for s in stories or []:
        if not s.get("isCommunity"):
            continue
        loc = str(s.get("location", "")).strip()
        title = str(s.get("title", "")).strip()
        if not loc or loc.lower() in existing_locs or title.lower() in existing_titles:
            continue
        existing_locs.add(loc.lower())
        existing_titles.add(title.lower())
        merged.append({
            "id": f"stop-{s.get('id', 'community')}",
            "minDur": s.get("routeCtaDur") or "4h",
            "time": "17:15 – 17:55",
            "title": loc,
            "location": loc,
            "address": loc,
            "transit": "Community stop",
            "cost": "Free / local spend",
            "description": f"{title} — {s.get('summary', '')}",
            "storyId": s.get("id"),
            "isCommunityStop": True,
            "tags": [str(s.get("category", "oral")).lower(), "community"],
        })
    return merged


def _choose_duration(prefs: dict[str, Any], active_duration: str) -> str:
    if prefs["dur"]:
        return prefs["dur"]
    tier = prefs["budget"]["tier"]
    if tier in ("free", "low"):
        return "2h"
    if tier == "full":
        return "full"
    if tier == "mid":
        return "4h"
    return active_duration if active_duration in DEFAULT_ROUTES else "4h"


def _build_budget_itinerary(
    prefs: dict[str, Any],
    dur: str,
    routes: dict[str, Any],
    stops: list[dict[str, Any]],
    stories: list[dict[str, Any]],
    maps_route: dict[str, Any] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    route = routes.get(dur) or DEFAULT_ROUTES.get(dur) or DEFAULT_ROUTES["4h"]
    use_stops = _merge_community_stops(stops if stops else DEFAULT_STOPS, stories)
    allowed = set(route.get("allow", ["2h", "4h"]))
    chosen_stops = [st for st in use_stops if st.get("minDur") in allowed]

    story_by_id = {str(s.get("id", "")): s for s in stories}
    linked_stories: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    budget_info = prefs["budget"]
    amount = budget_info["amount"]
    tier = budget_info["tier"]
    transport = prefs["transport"]
    live_meta = maps_route["meta"] if maps_route and maps_route.get("live") else route.get("meta", "")

    if amount is not None and amount <= 350:
        t_note = transport or "Walk + Bus (~₹40–₹60)"
        cost_summary = f"Est. ₹150–₹320 total (under ₹{amount}) via {t_note}."
    elif amount is not None and amount <= 600:
        t_note = transport or "Auto + Walk"
        cost_summary = f"Est. ₹300–₹480 total (under ₹{amount}) via {t_note}."
    elif amount is not None and amount <= 1500:
        t_note = transport or "Auto + Walk"
        cost_summary = f"Est. ₹600–₹1,100 total (under ₹{amount}) via {t_note}."
    elif amount is not None:
        t_note = transport or route.get("transport", "Car & Walk")
        cost_summary = f"Est. ₹1,400–₹2,300 total (under ₹{amount}) via {t_note}."
    elif tier in ("free", "low"):
        t_note = transport or "Walk + Bus"
        cost_summary = f"Est. ₹150–₹400 using {t_note} with free heritage & beach stops."
    else:
        t_note = transport or route.get("transport", "Auto + Walk")
        cost_summary = f"Est. {route.get('budget', 'Under ₹1,200')} via {t_note}."

    stop_names = [str(st.get("title", "")).split(" & ")[0] for st in chosen_stops[:4]]
    stops_preview = " → ".join(stop_names)
    group_note = f" for {prefs['group']}" if prefs["group"] else ""

    for st in chosen_stops:
        for key in ("storyId", "altStoryId"):
            sid = st.get(key)
            if sid and sid in story_by_id and sid not in seen_ids:
                seen_ids.add(sid)
                linked_stories.append(story_by_id[sid])

    if "crafts" in prefs["interests"] and "etikoppaka-craft" in story_by_id and "etikoppaka-craft" not in seen_ids:
        seen_ids.add("etikoppaka-craft")
        linked_stories.append(story_by_id["etikoppaka-craft"])

    extra = ""
    if "food" in prefs["interests"]:
        extra = " Grab hot punugulu & mirchi bajji (~₹90) near RK Beach."
    elif "crafts" in prefs["interests"]:
        extra = " You can also add Etikoppaka lacquerware crafts."

    reply = (
        f"Here’s a {route.get('name')}{group_note} ({live_meta}): {stops_preview}. "
        f"{cost_summary}{extra} Want stop-by-stop timings or cheaper bus options?"
    )
    return reply, linked_stories[:3]


def _resolve_followup_query(raw_query: str, history: list[dict[str, Any]]) -> str:
    q_low = (raw_query or "").lower()
    if history and len(raw_query.split()) <= 6 and any(p in q_low for p in ("there", "that place", "this place", "more about it", "tell me more", "verified", "is it true")):
        last = history[-1]
        if last.get("localMatches"):
            return f"{raw_query} {last['localMatches'][0].get('title', '')}"
        if last.get("webSources"):
            return f"{raw_query} {last['webSources'][0].get('title', '')}"
    return raw_query


def _synthesize_with_gemini_25_flash(state: AgentState) -> str | None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    target_lang = state["target_lang"]
    blocks = []
    if state.get("route_context"):
        blocks.append("APP ITINERARY / GOOGLE MAPS ROUTE:\n" + state["route_context"])
    if state.get("local_matches"):
        lines = []
        for s in state["local_matches"]:
            t_en = " ".join(s.get("transcriptEn", [])) if isinstance(s.get("transcriptEn"), list) else ""
            lines.append(
                f"- {s.get('title')} [{s.get('badgeLabel')}] by {s.get('speakerName')} ({s.get('location')}): "
                f"{s.get('summary')} Note: {s.get('noteBody')} Quote: {t_en[:240]}"
            )
        blocks.append("LOCAL COMMUNITY STORIES (SUPABASE PGVECTOR / LOCAL):\n" + "\n".join(lines))
    if state.get("web_facts"):
        lines = [f"- {w['title']} ({w['source']}): {w['snippet']} [{w['url']}]" for w in state["web_facts"]]
        blocks.append("VERIFIED WEB REFERENCE:\n" + "\n".join(lines))

    rev_data = state.get("reviews_stats") or {}
    stats_map = rev_data.get("stats") or {}
    if stats_map:
        rev_lines = []
        for pid, st in list(stats_map.items())[:8]:
            latest = (st.get("latestComments") or [])[:2]
            cmt = " | ".join(f"{c.get('author', 'Traveller')} ({c.get('rating')}★): {c.get('comment', '')[:120]}" for c in latest)
            rev_lines.append(
                f"- {st.get('placeName', pid)}: {st.get('avgRating', 0)}/5 ({st.get('count', 0)} reviews, "
                f"{st.get('recommendPercent', 0)}% recommend){(' · Comments: ' + cmt) if cmt else ''}"
            )
        blocks.append("PLACE RATINGS, REVIEWS & STATISTICS:\n" + "\n".join(rev_lines))

    hist_lines = []
    for h in (state.get("history") or [])[-4:]:
        if h.get("q"):
            hist_lines.append(f"Traveller: {h['q']}")
        if h.get("reply"):
            hist_lines.append(f"LOCAL Agent: {str(h['reply'])[:220]}")

    system_prompt = (
        f"You are LOCAL, a warm, concise, interactive travel chatbot for Visakhapatnam. "
        f"Respond strictly in {target_lang['label']} ({target_lang['code']}). "
        f"Use APP ITINERARY / GOOGLE MAPS ROUTE and LOCAL COMMUNITY STORIES first "
        f"(clearly noting Verified Fact vs Oral Tradition), and only cite VERIFIED WEB REFERENCE "
        f"facts when local stories don't cover the place. "
        f"Keep every reply SHORT (2-3 crisp sentences max, like a real chat assistant) and end with a short interactive follow-up question."
    )
    user_prompt = (
        ("Conversation so far:\n" + "\n".join(hist_lines) + "\n\n" if hist_lines else "")
        + ("\n\n".join(blocks) + "\n\n" if blocks else "")
        + f"Traveller asked: {state['raw_query']}"
    )

    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(api_key)}"
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.35, "maxOutputTokens": 400},
    }
    try:
        res = _http_post_json(url, payload, timeout=14)
        candidates = (res or {}).get("candidates") or []
        if candidates:
            parts = ((candidates[0].get("content") or {}).get("parts")) or []
            text = "".join(p.get("text", "") for p in parts).strip()
            if text:
                return text
    except Exception:
        pass
    return None


# ---------------- LangGraph Nodes ---------------- #

def node_parse_intent(state: AgentState) -> AgentState:
    detected = detect_script_lang(state["raw_query"], fallback=state["requested_lang"])
    target_lang = LANG_BY_CODE[detected if detected in LANG_BY_CODE else state["requested_lang"]]
    contextual = _resolve_followup_query(state["raw_query"], state.get("history") or [])
    query_en = normalize_teluglish(contextual) if target_lang["code"] == "en" else normalize_teluglish(translate_text(contextual, "en", "auto"))
    prefs = _extract_preferences(query_en)
    intent = _detect_intent(query_en, prefs)
    return {"target_lang": target_lang, "query_en": query_en, "prefs": prefs, "intent": intent}


def node_retrieve_local_vectors(state: AgentState) -> AgentState:
    query_en = state["query_en"]
    stories = state.get("stories") or []

    # 1. Try Supabase pgvector semantic search first when configured
    vec_matches: list[dict[str, Any]] = []
    vector_source = "local_lexical"
    if supabase_vector.is_configured():
        vec_matches = supabase_vector.search_stories(query_en, match_threshold=0.40, match_count=3)
        if vec_matches:
            vector_source = "supabase_pgvector"

    # 2. Local lexical RAG over built-in + newly uploaded stories
    lex_matches, lex_score = retrieve_local_stories(query_en, stories, limit=3)

    if vec_matches:
        seen = {str(s.get("id", "")) for s in vec_matches}
        merged = vec_matches + [s for s in lex_matches if str(s.get("id", "")) not in seen]
        top_score = max(lex_score, float(vec_matches[0].get("similarity", 0.0)) * 8.0)
        return {"local_matches": merged[:3], "top_local_score": top_score, "vector_source": vector_source}

    return {"local_matches": lex_matches, "top_local_score": lex_score, "vector_source": vector_source}


def node_compute_maps_route(state: AgentState) -> AgentState:
    prefs = state["prefs"]
    intent = state["intent"]
    stories = state.get("stories") or []
    stops = _merge_community_stops(state.get("stops") or DEFAULT_STOPS, stories)
    routes = state.get("routes") or DEFAULT_ROUTES
    local_matches = state.get("local_matches") or []
    external_dest = _extract_explicit_external_destination(state["query_en"], local_matches, stops)

    maps_route = None
    set_dur = None
    if intent["is_plan"] and not external_dest:
        dur = _choose_duration(prefs, state.get("active_duration", "4h"))
        if dur not in routes:
            dur = "4h"
        set_dur = dur
        allowed = set((routes.get(dur) or DEFAULT_ROUTES["4h"]).get("allow", ["2h", "4h"]))
        chosen_stops = [st for st in stops if st.get("minDur") in allowed]
        travel_mode = "WALK" if prefs.get("transport") == "Walking" else "DRIVE"
        maps_route = google_maps_routes.compute_route(duration_key=dur, travel_mode=travel_mode, stops=chosen_stops)

    return {"external_dest": external_dest, "maps_route": maps_route, "set_trip_duration": set_dur, "stops": stops}


def node_fetch_web_if_needed(state: AgentState) -> AgentState:
    intent = state["intent"]
    local_matches = state.get("local_matches") or []
    external_dest = state.get("external_dest")
    top_score = state.get("top_local_score", 0.0)
    web_facts: list[dict[str, str]] = []

    if external_dest:
        web_facts = fetch_verified_web_facts(external_dest)
    elif intent["is_fact_check"] and local_matches and top_score >= 2.6:
        web_facts = fetch_verified_web_facts(str(local_matches[0].get("title", "")).split(":")[0])
    return {"web_facts": web_facts}


def node_synthesize_reply(state: AgentState) -> AgentState:
    stories = state.get("stories") or []
    routes = state.get("routes") or DEFAULT_ROUTES
    stops = state.get("stops") or DEFAULT_STOPS
    bookmarks = state.get("bookmarks") or []
    active_dur = state.get("active_duration", "4h")
    if active_dur not in routes:
        active_dur = "4h"

    intent = state["intent"]
    prefs = state["prefs"]
    local_matches = list(state.get("local_matches") or [])
    top_score = state.get("top_local_score", 0.0)
    external_dest = state.get("external_dest")
    web_facts = state.get("web_facts") or []
    maps_route = state.get("maps_route")

    route_context = ""
    route_action = None
    set_trip_duration = state.get("set_trip_duration")
    reply_en = ""
    mode = "local"

    if intent["is_greeting"] or intent["is_help"]:
        local_matches = []
        set_trip_duration = None
        reply_en = (
            "Hi! I’m LOCAL, your Visakhapatnam travel chat guide. "
            "Ask me to plan a trip on your budget, check ratings & reviews, hear local stories, or look up any place!"
        )
        mode = "chat"

    elif intent.get("is_reviews"):
        rev_data = state.get("reviews_stats") or {}
        stats_map = rev_data.get("stats") or {}
        overall = rev_data.get("overall") or {}
        set_trip_duration = None
        q_low = state["query_en"].lower()

        matched_pid = None
        if local_matches:
            top_id = str(local_matches[0].get("id", ""))
            if top_id in stats_map:
                matched_pid = top_id
        if not matched_pid:
            for pid, st in stats_map.items():
                pname = str(st.get("placeName", pid)).lower()
                if pid.lower() in q_low or any(w in q_low for w in pname.split() if len(w) > 3 and w not in {"market", "beach", "story", "coast", "local"}):
                    matched_pid = pid
                    break

        if matched_pid and matched_pid in stats_map:
            st = stats_map[matched_pid]
            comments = st.get("latestComments") or []
            quote = f' {comments[0]["author"]} says: "{comments[0]["comment"]}"' if comments else ""
            reply_en = (
                f"{st.get('placeName', matched_pid)} is rated {st.get('avgRating', 0)}/5 "
                f"from {st.get('count', 0)} review{'s' if st.get('count', 0) != 1 else ''} "
                f"({st.get('recommendPercent', 0)}% recommend).{quote} Want to add it to your route?"
            )
            local_matches = [s for s in stories if str(s.get("id", "")) == matched_pid][:1]
            route_action = {"label": "Open Trip Agent", "href": f"./travel-agent.html?dur={active_dur}", "icon": "route"}
        elif stats_map:
            ranked = sorted(
                stats_map.items(),
                key=lambda kv: (float(kv[1].get("avgRating", 0)), int(kv[1].get("count", 0))),
                reverse=True,
            )[:3]
            top_text = ", ".join(
                f"{st.get('placeName', pid).split(':')[0]} ({st.get('avgRating', 0)}★, {st.get('count', 0)})"
                for pid, st in ranked
            )
            total_rev = overall.get("count", 0)
            avg_all = overall.get("avgRating", 0)
            reply_en = (
                f"Across {overall.get('placesReviewed', len(stats_map))} reviewed places ({total_rev} reviews, {avg_all}/5 avg), "
                f"top rated are: {top_text}. Want reviews for a specific place?"
            )
            local_matches = [s for pid, _ in ranked for s in stories if str(s.get("id", "")) == pid][:2]
            route_action = {"label": "Explore Voices", "href": "./local-voices.html", "icon": "record_voice_over"}
        else:
            reply_en = "No traveller reviews are recorded yet. Open any story in Local Voices to leave the first rating and comment!"
        mode = "reviews"

    elif intent["is_timings"]:
        dur = _choose_duration(prefs, active_dur)
        route = routes.get(dur) or DEFAULT_ROUTES["4h"]
        allowed = set(route.get("allow", ["2h", "4h"]))
        chosen = [st for st in _merge_community_stops(stops, stories) if st.get("minDur") in allowed]
        timing_bits = [f"{st.get('time', '')} {st.get('title', '').split(' & ')[0]}" for st in chosen[:4]]
        reply_en = (
            f"Timings for {route.get('name')}: " + " → ".join(timing_bits) + ". "
            "Want me to trim this to 2 hours or switch to bus tips?"
        )
        route_action = {"label": "Open Trip Agent", "href": f"./travel-agent.html?dur={dur}", "icon": "route"}
        set_trip_duration = None
        mode = "timings"

    elif intent["is_budget_tips"]:
        local_matches = []
        set_trip_duration = None
        reply_en = (
            "To keep costs low in Vizag: Kurupam Market, Ross Hill Church, and RK Beach are all free to enter. "
            "Use RTC city buses (₹15–₹25) or shared autos instead of private cabs, and try evening punugulu (~₹80–₹100). "
            "Want a 2-hour route under ₹500?"
        )
        route_action = {"label": "Open 2-Hr Budget Route", "href": "./travel-agent.html?dur=2h", "icon": "route"}
        mode = "tips"

    elif intent["is_stories_list"]:
        if stories:
            top_list = stories[:3]
            local_matches = top_list
            names = ", ".join(f"{s.get('title')} ({s.get('location', 'Vizag')})" for s in top_list)
            reply_en = f"Here are local stories nearby: {names}. Tap any story below to listen, or ask me about one!"
        else:
            reply_en = "Explore stories from Yarada Headland, Kurupam Market, INS Kursura, Etikoppaka crafts, and MVP Colony in Local Voices!"
        set_trip_duration = None
        mode = "stories"

    elif intent["is_food_only"]:
        food_stories = [s for s in stories if s.get("category") == "food"]
        local_matches = food_stories[:2] if food_stories else local_matches[:2]
        reply_en = (
            "For authentic local food, visit RK Beach Road or MVP Colony after 5:30 PM for hot punugulu and mirchi bajji (~₹80–₹120). "
            "One Town near Kurupam Market is also great for spiced snacks. Want me to add a food stop to your route?"
        )
        route_action = {"label": "Open 4-Hr Coast & Food Loop", "href": "./travel-agent.html?dur=4h", "icon": "route"}
        set_trip_duration = None
        mode = "food"

    elif intent["is_directions"] and not external_dest:
        q_low = state["query_en"].lower()
        set_trip_duration = None
        if "yarada" in q_low:
            reply_en = "Yarada Beach is ~18.5 km south of Old Town (about 35–45 min by auto/cab via Scindia & Dolphin's Nose road, or RTC bus towards Yarada). Want to add it to a full-day plan?"
        elif "kurupam" in q_low:
            reply_en = "Kurupam Market is right in One Town (Old Town), easily reached by any city bus to Town Kotha Road or a short auto ride. Want a 2-hour walking loop starting there?"
        elif "rk beach" in q_low or "kursura" in q_low:
            reply_en = "RK Beach and INS Kursura sit on Beach Road (~7.6 km from Ross Hill, 15–20 min by auto or ₹20 city bus). Best visited around 5:00 PM!"
        elif "etikoppaka" in q_low:
            reply_en = "Etikoppaka craft village is ~65 km southwest of Visakhapatnam (about 1.5 hrs by car or train/bus via Anakapalli). Want to see Lakshmi Devi's craft story?"
        else:
            reply_en = "Most central Vizag stops (Kurupam Market, Ross Hill, RK Beach) are 10–20 min apart by auto (₹80–₹180) or city bus (₹15–₹25). Which place are you heading to?"
        mode = "directions"

    elif intent["is_saved"]:
        by_id = {str(s.get("id", "")): s for s in stories}
        saved_stories = [by_id[bid] for bid in bookmarks if bid in by_id]
        local_matches = saved_stories[:3]
        active_route = routes.get(active_dur) or DEFAULT_ROUTES["4h"]
        route_action = {"label": f"Open {active_route.get('badge', 'Route')}", "href": f"./travel-agent.html?dur={active_dur}", "icon": "route"}
        if saved_stories:
            names = ", ".join(s.get("title", "") for s in saved_stories[:3])
            reply_en = f"You have {len(saved_stories)} saved local voice{'s' if len(saved_stories) != 1 else ''}: {names}. Your active itinerary is {active_route.get('name')} ({active_route.get('meta')}, {active_route.get('budget', '')})."
        else:
            reply_en = f"You have no bookmarked stories yet. Your active itinerary is {active_route.get('name')} ({active_route.get('meta')}). Open any story in Local Voices and tap Save to keep it offline."
        mode = "app"
        set_trip_duration = None

    elif intent["is_plan"] and not external_dest:
        dur = set_trip_duration or _choose_duration(prefs, active_dur)
        route = routes.get(dur) or DEFAULT_ROUTES["4h"]
        route_context, planned = _build_budget_itinerary(prefs, dur, routes, stops, stories, maps_route=maps_route)
        seen = {str(s.get("id", "")) for s in planned}
        local_matches = (planned + [s for s in local_matches if str(s.get("id", "")) not in seen])[:3]
        route_action = {"label": f"Open {route.get('badge', 'Route').split('·')[0].strip()} Route", "href": f"./travel-agent.html?dur={dur}", "icon": "route"}
        reply_en = route_context
        mode = "planner+local"

    elif local_matches and top_score >= 2.6 and not external_dest:
        top = local_matches[0]
        summary = (top.get("summary") or "").strip()
        rev_stats = ((state.get("reviews_stats") or {}).get("stats") or {}).get(str(top.get("id", "")))
        rating_note = f" Rated {rev_stats['avgRating']}/5 ({rev_stats['count']} reviews)." if rev_stats and rev_stats.get("count") else ""
        reply_en = (
            f"From {top.get('badgeLabel', 'Local Story')} ({top.get('title')}): {summary}{rating_note} "
            f"Want to hear the full story or see reviews?"
        )
        route_action = {"label": top.get("routeCtaLabel") or "Open Route", "href": f"./travel-agent.html?dur={top.get('routeCtaDur') or active_dur}", "icon": "route"}
        mode = "local+web" if web_facts else "local"
        if web_facts:
            wf = web_facts[0]
            reply_en = (
                f"{top.get('badgeLabel', 'Local Story')}: {summary} "
                f"Verified ({wf['source']}): {wf['snippet'][:180]} Want to add this to your plan?"
            )
        set_trip_duration = None

    elif external_dest:
        local_matches = []
        set_trip_duration = None
        if web_facts:
            wf = web_facts[0]
            short_snip = _clean_snippet(wf["snippet"], max_len=210)
            if intent["is_plan"]:
                b_note = f" On a ₹{prefs['budget']['amount']} budget, use local buses or shared autos." if prefs["budget"]["amount"] else ""
                reply_en = f"We don't have a local story on {wf['title']} yet. {short_snip}{b_note} Want to pair it with a Vizag route?"
                route_action = {"label": "Open Trip Agent", "href": f"./travel-agent.html?dur={active_dur}", "icon": "route"}
            else:
                reply_en = f"We don't have a local story on {wf['title']} yet. Verified ({wf['source']}): {short_snip} Want to plan a visit?"
            mode = "web"
        else:
            reply_en = f"I couldn't find a local story or verified web match for \"{external_dest}\". Try asking about Yarada, Kurupam Market, RK Beach, Araku Valley, or Simhachalam!"
            route_action = {"label": "Open Trip Agent", "href": f"./travel-agent.html?dur={active_dur}", "icon": "route"}
            mode = "fallback"

    else:
        # Match built-in stops when stories array wasn't passed or didn't score high enough
        q_low = state["query_en"].lower()
        matched_stop = next((st for st in _merge_community_stops(stops, stories) if any(w in q_low for w in st.get("title", "").lower().split() if len(w) > 3)), None)
        if matched_stop:
            local_matches = [s for s in stories if s.get("id") == matched_stop.get("storyId")][:1]
            reply_en = f"{matched_stop.get('title')} ({matched_stop.get('time')}): {matched_stop.get('description')} ({matched_stop.get('cost', matched_stop.get('transit'))}). Want directions or to add it to your route?"
            set_trip_duration = None
            mode = "stop"
        else:
            web_try = fetch_verified_web_facts(state["query_en"])
            if web_try:
                wf = web_try[0]
                local_matches = []
                set_trip_duration = None
                reply_en = f"{_clean_snippet(wf['snippet'], max_len=210)} ({wf['source']}). Want to ask anything else or plan a Vizag route?"
                mode = "web"
            else:
                local_matches = []
                set_trip_duration = None
                reply_en = (
                    f"I’m not sure about \"{state['raw_query']}\" yet. "
                    "You can ask me to plan a Vizag trip on a budget, check stop timings, find local food, or ask about places like Yarada, RK Beach, or Araku Valley!"
                )
                mode = "chat"

    updated: AgentState = {
        **state,
        "local_matches": local_matches,
        "route_context": route_context,
        "route_action": route_action,
        "set_trip_duration": set_trip_duration,
        "reply_en": reply_en,
    }
    gemini_reply = _synthesize_with_gemini_25_flash(updated)
    target_lang = state["target_lang"]
    if gemini_reply:
        final_reply = gemini_reply
        mode = f"gemini-2.5-flash+{mode}"
    else:
        final_reply = reply_en if target_lang["code"] == "en" else translate_text(reply_en, target_lang["code"], "en")

    # Interactive follow-up chips tailored to this reply
    if mode == "chat":
        raw_suggestions = ["Top rated places", "Plan a trip under ₹500", "Local food spots"]
    elif mode == "reviews":
        raw_suggestions = ["Plan a 4-hour trip", "Show stop timings", "Local food nearby"]
    elif mode == "timings":
        raw_suggestions = ["Top rated places", "Cheaper bus options", "Trim to 2 hours"]
    elif mode == "tips":
        raw_suggestions = ["Plan under ₹500", "Top rated places", "Where to eat in Vizag?"]
    elif mode == "food":
        raw_suggestions = ["Reviews for punugulu", "Plan a 4-hour trip", "Under ₹500 plan"]
    elif "planner" in mode:
        raw_suggestions = ["Show stop timings", "Top rated places", "Cheaper bus options"]
    elif "web" in mode:
        raw_suggestions = ["Plan a 4-hour Vizag trip", "Top rated places", "Budget tips"]
    elif "app" in mode:
        raw_suggestions = ["Plan a 4-hour trip", "Top rated places"]
    else:
        raw_suggestions = ["Show reviews", "Plan a trip around this", "Budget tips"]

    if target_lang["code"] == "te":
        te_map = {
            "Top rated places": "టాప్ రేటింగ్ ఉన్న ప్రదేశాలు",
            "Show reviews": "రివ్యూలు చూపించు",
            "Reviews for punugulu": "పునుగుల రివ్యూలు",
            "Show stop timings": "స్టాప్ సమయాలు చూపించు",
            "Add local food stops": "స్థానిక ఫుడ్ స్టాప్స్ యాడ్ చేయి",
            "Plan under ₹500": "₹500 లోపు ట్రిప్ ప్లాన్ చేయి",
            "Plan a 4-hour Vizag trip": "4 గంటల వైజాగ్ ట్రిప్ ప్లాన్ చేయి",
            "Any local stories nearby?": "దగ్గరలో ఉన్న స్థానిక కథలు ఏంటి?",
            "Local food spots": "స్థానిక ఫుడ్ స్పాట్స్",
            "Budget tips": "బడ్జెట్ చిట్కాలు చెప్పు",
            "Cheaper bus options": "బస్సు ఆప్షన్లు చెప్పు",
            "Where to eat in Vizag?": "వైజాగ్ లో ఎక్కడ తినాలి?",
            "Plan a 4-hour trip": "4 గంటల ట్రిప్ ప్లాన్ చేయి",
            "Under ₹500 plan": "₹500 లోపు ప్లాన్",
            "Trim to 2 hours": "2 గంటలకు తగ్గించు",
            "Plan a trip under ₹500": "₹500 లోపు ట్రిప్ ప్లాన్ చేయి",
            "Plan a trip around this": "దీని చుట్టూ ట్రిప్ ప్లాన్ చేయి",
            "Verify online": "ఆన్‌లైన్‌లో ధృవీకరించు",
            "Local food nearby": "దగ్గరలో మంచి ఫుడ్ ఎక్కడ?",
        }
        suggestions = [te_map.get(s, s) for s in raw_suggestions]
    else:
        suggestions = raw_suggestions

    return {
        "local_matches": local_matches,
        "route_context": route_context,
        "route_action": route_action,
        "set_trip_duration": set_trip_duration,
        "final_reply": final_reply,
        "suggestions": suggestions,
        "mode": mode,
    }


def _compile_agent_graph():
    builder = LG_StateGraph(AgentState) if HAS_LANGGRAPH and LG_StateGraph is not None else _SimpleStateGraph()
    builder.add_node("parse_intent", node_parse_intent)
    builder.add_node("retrieve_local_vectors", node_retrieve_local_vectors)
    builder.add_node("compute_maps_route", node_compute_maps_route)
    builder.add_node("fetch_web_if_needed", node_fetch_web_if_needed)
    builder.add_node("synthesize_reply", node_synthesize_reply)

    builder.set_entry_point("parse_intent")
    builder.add_edge("parse_intent", "retrieve_local_vectors")
    builder.add_edge("retrieve_local_vectors", "compute_maps_route")
    builder.add_edge("compute_maps_route", "fetch_web_if_needed")
    builder.add_edge("fetch_web_if_needed", "synthesize_reply")
    builder.add_edge("synthesize_reply", LG_END)
    return builder.compile()


AGENT_GRAPH = _compile_agent_graph()


def answer_query(payload: dict[str, Any]) -> dict[str, Any]:
    raw_query = str(payload.get("query", "")).strip()
    requested_lang = str(payload.get("lang", "en")).strip().lower()
    if requested_lang not in LANG_BY_CODE:
        requested_lang = "en"

    if not raw_query:
        lang_meta = LANG_BY_CODE[requested_lang]
        return {
            "reply": translate_text("Ask me to plan a budget, 2-hour, 4-hour, or full-day Visakhapatnam itinerary, hear local stories, or learn about any place.", requested_lang, "en"),
            "lang": lang_meta["code"],
            "langLabel": lang_meta["label"],
            "speechLang": lang_meta["speech"],
            "localMatches": [],
            "webSources": [],
            "routeAction": None,
            "setTripDuration": None,
            "mapsRoute": None,
            "vectorSource": "none",
            "orchestrator": "langgraph" if HAS_LANGGRAPH else "state_graph_fallback",
            "mode": "ready",
        }

    result = AGENT_GRAPH.invoke({
        "raw_query": raw_query,
        "requested_lang": requested_lang,
        "stories": payload.get("stories") or [],
        "routes": payload.get("routes") or DEFAULT_ROUTES,
        "stops": payload.get("stops") or DEFAULT_STOPS,
        "bookmarks": payload.get("bookmarks") or [],
        "active_duration": str(payload.get("activeDuration", "4h")),
        "history": payload.get("history") or [],
        "reviews_stats": payload.get("reviewsStats") or {},
    })

    target_lang = result["target_lang"]
    local_matches = result.get("local_matches") or []
    web_facts = result.get("web_facts") or []

    return {
        "reply": result.get("final_reply", ""),
        "suggestions": result.get("suggestions", []),
        "lang": target_lang["code"],
        "langLabel": target_lang["label"],
        "speechLang": target_lang["speech"],
        "localMatches": [
            {
                "id": str(s.get("id", "")),
                "title": str(s.get("title", "Local Story")),
                "badge": str(s.get("badgeLabel", "Local Voice")),
                "url": f"./story-detail.html?id={urllib.parse.quote(str(s.get('id', '')))}&from=voice-assistant.html",
            }
            for s in local_matches
        ],
        "webSources": [{"title": w["title"], "url": w["url"], "source": w["source"]} for w in web_facts],
        "routeAction": result.get("route_action"),
        "setTripDuration": result.get("set_trip_duration"),
        "mapsRoute": result.get("maps_route"),
        "vectorSource": result.get("vector_source", "local_lexical"),
        "orchestrator": "langgraph" if HAS_LANGGRAPH else "state_graph_fallback",
        "mode": result.get("mode", "planner+local"),
    }


def enrich_story_translations(story: dict[str, Any]) -> dict[str, Any]:
    """Ensure a contributed story has both English and Telugu titles & transcripts."""
    if not isinstance(story, dict):
        return story

    raw_title = str(story.get("title", "")).strip()
    raw_summary = str(story.get("summary", "")).strip()
    if not raw_summary and isinstance(story.get("transcriptEn"), list) and story["transcriptEn"]:
        raw_summary = str(story["transcriptEn"][0]).strip(' "')

    src_lang = detect_script_lang(f"{raw_title} {raw_summary}", fallback="en")
    if not story.get("originalLang"):
        story["originalLang"] = src_lang

    if src_lang == "te":
        title_te = raw_title
        title_en = translate_text(raw_title, "en", "te") if raw_title else raw_title
        summary_te = raw_summary
        summary_en = translate_text(raw_summary, "en", "te") if raw_summary else raw_summary
    elif src_lang == "en":
        title_en = raw_title
        title_te = translate_text(raw_title, "te", "en") if raw_title else raw_title
        summary_en = raw_summary
        summary_te = translate_text(raw_summary, "te", "en") if raw_summary else raw_summary
    else:
        title_en = translate_text(raw_title, "en", src_lang) if raw_title else raw_title
        title_te = translate_text(raw_title, "te", src_lang) if raw_title else raw_title
        summary_en = translate_text(raw_summary, "en", src_lang) if raw_summary else raw_summary
        summary_te = translate_text(raw_summary, "te", src_lang) if raw_summary else raw_summary

    story["title"] = title_en or raw_title
    story["titleTe"] = title_te or raw_title
    story["summary"] = summary_en or raw_summary
    story["shortSummary"] = summary_en or raw_summary
    story["summaryTe"] = summary_te or raw_summary
    story["transcriptEn"] = [f'"{summary_en or raw_summary}"'] if (summary_en or raw_summary) else []
    story["transcriptTe"] = [f'"{summary_te or raw_summary}"'] if (summary_te or raw_summary) else []
    return story


def get_health() -> dict[str, Any]:
    return {
        "status": "ok",
        "version": "4.0",
        "stack": {
            "llm": {
                "provider": "Google Gemini",
                "model": os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
                "configured": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
            },
            "orchestrator": {
                "framework": "LangGraph",
                "nativePackageInstalled": HAS_LANGGRAPH,
            },
            "voice": {
                "provider": "Sarvam AI (STT + TTS)",
                "sttModel": os.environ.get("SARVAM_STT_MODEL", "saaras:v4"),
                "ttsModel": os.environ.get("SARVAM_TTS_MODEL", "bulbul:v4-flash"),
                "configured": sarvam_voice.is_configured(),
            },
            "vectorDb": {
                "provider": "Supabase (pgvector)",
                "embedModel": os.environ.get("GEMINI_EMBED_MODEL", "text-embedding-004"),
                "configured": supabase_vector.is_configured(),
            },
            "maps": {
                "provider": "Google Maps Routes API v2",
                "configured": google_maps_routes.is_configured(),
            },
        },
        "languages": LANGUAGES,
    }
