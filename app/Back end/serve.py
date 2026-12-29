"""
LOCAL — Explore Visakhapatnam Backend Server (v4.0)
Stack:
  - LLM + Agent : Gemini 2.5 Flash + LangGraph
  - Voice       : Sarvam AI (STT + TTS)
  - Vector DB   : Supabase (pgvector)
  - Maps        : Google Maps Routes API v2

Endpoints:
  - GET  /api/health
  - POST /api/chat
  - POST /api/stt          (Sarvam AI Saaras speech-to-text)
  - POST /api/tts          (Sarvam AI Bulbul text-to-speech)
  - POST /api/routes       (Google Maps Routes API v2)
  - POST /api/upload-image (Persistent contributor image upload)
  - GET  /api/stories
  - POST /api/stories      (Persists locally + embeds/upserts to Supabase pgvector)

Run: python "Back end/serve.py"
"""
import base64
import functools
import http.server
import json
import os
import re
import socket
import socketserver
import sys
import time
import urllib.parse

PORT = 8080
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BACKEND_DIR, "..", "Front end UI"))
UPLOADS_DIR = os.path.join(ROOT, "uploads")
DATA_DIR = os.path.join(BACKEND_DIR, "data")
STORIES_FILE = os.path.join(DATA_DIR, "community_stories.json")
REVIEWS_FILE = os.path.join(DATA_DIR, "place_reviews.json")

os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

DEFAULT_REVIEWS: list[dict] = [
    {
        "id": "rev-yarada-1",
        "placeId": "yarada-lamp",
        "placeName": "The Coastal Lamp of Yarada Headland",
        "author": "Ananya R.",
        "rating": 5,
        "comment": "Quiet golden hour views and hearing Satyam Naidu's cliff lamp story made the headland feel magical.",
        "createdAt": "2026-12-20T17:40:00Z",
    },
    {
        "id": "rev-yarada-2",
        "placeId": "yarada-lamp",
        "placeName": "The Coastal Lamp of Yarada Headland",
        "author": "Karthik V.",
        "rating": 5,
        "comment": "Best visited early morning or late afternoon before sunset. Clean shoreline and steep scenic road.",
        "createdAt": "2026-12-22T08:15:00Z",
    },
    {
        "id": "rev-kurupam-1",
        "placeId": "kurupam-spice",
        "placeName": "Kurupam Market Spice Ledger",
        "author": "Meera S.",
        "rating": 5,
        "comment": "The aroma of Guntur chillies and turmeric here is unforgettable. Rao garu's ledger history is genuinely fascinating.",
        "createdAt": "2026-12-19T10:30:00Z",
    },
    {
        "id": "rev-kurupam-2",
        "placeId": "kurupam-spice",
        "placeName": "Kurupam Market Spice Ledger",
        "author": "Daniel K.",
        "rating": 4,
        "comment": "Very lively Old Town lanes! Go before 11 AM or after 3:30 PM for a comfortable walk.",
        "createdAt": "2026-12-24T15:50:00Z",
    },
    {
        "id": "rev-etikoppaka-1",
        "placeId": "etikoppaka-craft",
        "placeName": "Etikoppaka Lacquerware & Ankudu Wood",
        "author": "Priya N.",
        "rating": 5,
        "comment": "Watching natural lac dyes polished with pandanus leaves was the highlight of our Andhra trip.",
        "createdAt": "2026-12-21T14:20:00Z",
    },
    {
        "id": "rev-kursura-1",
        "placeId": "ins-kursura",
        "placeName": "Inside INS Kursura: A Submariner's Log",
        "author": "Suresh M.",
        "rating": 5,
        "comment": "Walking through the real submarine compartments gives chills. Tickets are affordable (~₹70).",
        "createdAt": "2026-12-23T16:45:00Z",
    },
    {
        "id": "rev-kursura-2",
        "placeId": "ins-kursura",
        "placeName": "Inside INS Kursura: A Submariner's Log",
        "author": "Neha P.",
        "rating": 4,
        "comment": "Great naval museum right on RK Beach. Pair it with sunset and evening snacks outside.",
        "createdAt": "2026-12-25T17:10:00Z",
    },
    {
        "id": "rev-punugulu-1",
        "placeId": "punugulu-chutney",
        "placeName": "5 PM Punugulu & Monsoon Chutney",
        "author": "Ravi T.",
        "rating": 5,
        "comment": "Crispy outside, fluffy inside, and the fresh roasted peanut chutney hits just right after 5:30 PM.",
        "createdAt": "2026-12-26T18:05:00Z",
    },
    {
        "id": "rev-punugulu-2",
        "placeId": "punugulu-chutney",
        "placeName": "5 PM Punugulu & Monsoon Chutney",
        "author": "Divya G.",
        "rating": 4,
        "comment": "Gets crowded quickly near MVP Colony stalls, so arrive right around 5:15 PM for the hot batch.",
        "createdAt": "2026-12-27T17:30:00Z",
    },
    {
        "id": "rev-rosshill-1",
        "placeId": "ross-hill",
        "placeName": "Ross Hill Church & Harbour Overlook",
        "author": "Arjun B.",
        "rating": 5,
        "comment": "Peaceful harbour panorama with cool sea breeze. Free entry and awesome sunset colors.",
        "createdAt": "2026-12-25T17:00:00Z",
    },
]

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Load Back end/.env automatically if present
try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv(os.path.join(BACKEND_DIR, ".env"))
except Exception:
    pass

import agent  # noqa: E402
from services import google_maps_routes, sarvam_voice, supabase_vector  # noqa: E402


def get_lan_ip() -> str:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except OSError:
        return "127.0.0.1"


def load_community_stories() -> list:
    if not os.path.exists(STORIES_FILE):
        return []
    try:
        with open(STORIES_FILE, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_community_stories(stories: list) -> None:
    with open(STORIES_FILE, "w", encoding="utf-8") as f:
        json.dump(stories, f, ensure_ascii=False, indent=2)


def load_reviews() -> list[dict]:
    if not os.path.exists(REVIEWS_FILE):
        save_reviews(DEFAULT_REVIEWS)
        return list(DEFAULT_REVIEWS)
    try:
        with open(REVIEWS_FILE, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else list(DEFAULT_REVIEWS)
    except Exception:
        return list(DEFAULT_REVIEWS)


def save_reviews(reviews: list[dict]) -> None:
    with open(REVIEWS_FILE, "w", encoding="utf-8") as f:
        json.dump(reviews, f, ensure_ascii=False, indent=2)


def compute_stats_for_list(items: list[dict]) -> dict:
    dist = {"5": 0, "4": 0, "3": 0, "2": 0, "1": 0}
    total = 0
    rating_sum = 0
    recommend = 0
    for r in items:
        try:
            stars = int(r.get("rating", 0))
        except (TypeError, ValueError):
            continue
        if 1 <= stars <= 5:
            dist[str(stars)] += 1
            total += 1
            rating_sum += stars
            if stars >= 4:
                recommend += 1
    avg = round(rating_sum / total, 1) if total > 0 else 0.0
    rec_pct = round((recommend / total) * 100) if total > 0 else 0
    latest = sorted(items, key=lambda x: str(x.get("createdAt", "")), reverse=True)[:5]
    return {
        "count": total,
        "avgRating": avg,
        "recommendPercent": rec_pct,
        "distribution": dist,
        "latestComments": [
            {
                "author": str(x.get("author", "Traveller")),
                "rating": int(x.get("rating", 5)),
                "comment": str(x.get("comment", "")),
                "createdAt": str(x.get("createdAt", "")),
            }
            for x in latest
            if str(x.get("comment", "")).strip()
        ],
    }


def get_reviews_summary(place_id: str | None = None) -> dict:
    all_reviews = load_reviews()
    if place_id:
        filtered = [r for r in all_reviews if str(r.get("placeId", "")) == place_id]
        filtered.sort(key=lambda x: str(x.get("createdAt", "")), reverse=True)
        return {
            "placeId": place_id,
            "reviews": filtered,
            "stats": compute_stats_for_list(filtered),
        }

    by_place: dict[str, list[dict]] = {}
    for r in all_reviews:
        pid = str(r.get("placeId", "")).strip()
        if not pid:
            continue
        by_place.setdefault(pid, []).append(r)

    stats_by_place: dict[str, dict] = {}
    for pid, items in by_place.items():
        st = compute_stats_for_list(items)
        st["placeName"] = str(items[0].get("placeName", pid))
        stats_by_place[pid] = st

    overall = compute_stats_for_list(all_reviews)
    overall["placesReviewed"] = len(stats_by_place)
    return {
        "stats": stats_by_place,
        "overall": overall,
        "totalReviews": len(all_reviews),
    }


def save_data_url_image(data_url: str, filename_hint: str = "story") -> str:
    match = re.match(r"^data:image/(png|jpeg|jpg|webp|gif);base64,(.+)$", (data_url or "").strip(), flags=re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError("Invalid image format. Please upload PNG, JPG, WebP, or GIF.")
    ext = match.group(1).lower()
    if ext == "jpeg":
        ext = "jpg"
    raw_bytes = base64.b64decode(match.group(2))
    if len(raw_bytes) > 6 * 1024 * 1024:
        raise ValueError("Image is larger than 6 MB.")
    safe_hint = re.sub(r"[^a-zA-Z0-9_-]+", "-", filename_hint or "story").strip("-")[:32] or "story"
    fname = f"{safe_hint}-{int(time.time() * 1000)}.{ext}"
    with open(os.path.join(UPLOADS_DIR, fname), "wb") as f:
        f.write(raw_bytes)
    return f"./uploads/{fname}"


def save_data_url_audio(data_url: str, filename_hint: str = "voice") -> str:
    match = re.match(
        r"^data:audio/(webm|wav|ogg|mp4|m4a|mpeg|mp3)(?:;[^;]*)?;base64,(.+)$",
        (data_url or "").strip(),
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not match:
        raise ValueError("Invalid audio format.")
    ext = match.group(1).lower()
    if ext == "mpeg":
        ext = "mp3"
    elif ext == "mp4":
        ext = "m4a"
    raw_bytes = base64.b64decode(match.group(2))
    if len(raw_bytes) > 8 * 1024 * 1024:
        raise ValueError("Audio is larger than 8 MB.")
    safe_hint = re.sub(r"[^a-zA-Z0-9_-]+", "-", filename_hint or "voice").strip("-")[:32] or "voice"
    fname = f"{safe_hint}-{int(time.time() * 1000)}.{ext}"
    with open(os.path.join(UPLOADS_DIR, fname), "wb") as f:
        f.write(raw_bytes)
    return f"./uploads/{fname}"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".json": "application/manifest+json; charset=utf-8",
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
        ".webm": "audio/webm",
        ".wav": "audio/wav",
        ".ogg": "audio/ogg",
        ".mp3": "audio/mpeg",
        ".m4a": "audio/mp4",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def _send_json(self, code: int, payload: dict | list):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self, limit: int = 12_000_000) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length > limit:
            raise ValueError("Payload too large.")
        raw = self.rfile.read(max(0, length))
        return json.loads(raw.decode("utf-8") or "{}")

    def do_OPTIONS(self):
        if self.path.startswith("/api/"):
            self._send_json(200, {"ok": True})
            return
        self.send_response(404)
        self.end_headers()

    def do_GET(self):
        clean_path = self.path.split("?", 1)[0]
        if clean_path == "/api/health":
            self._send_json(200, agent.get_health())
            return
        if clean_path == "/api/stories":
            self._send_json(200, {"stories": load_community_stories()})
            return
        if clean_path == "/api/reviews":
            qs = urllib.parse.parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
            place_id = (qs.get("placeId") or [None])[0]
            self._send_json(200, get_reviews_summary(place_id))
            return
        super().do_GET()

    def do_POST(self):
        clean_path = self.path.split("?", 1)[0]

        if clean_path == "/api/chat":
            try:
                payload = self._read_json_body(limit=2_500_000)
                # Always merge persisted community stories so the Voice & Travel Agents stay up to date
                server_stories = load_community_stories()
                client_stories = payload.get("stories") or []
                seen_ids = set()
                merged_stories = []
                for s in list(server_stories) + list(client_stories):
                    if isinstance(s, dict) and s.get("id") and s["id"] not in seen_ids:
                        seen_ids.add(s["id"])
                        merged_stories.append(s)
                payload["stories"] = merged_stories
                # Always inject live place ratings, review counts & comments into the agents
                payload["reviewsStats"] = get_reviews_summary()
                result = agent.answer_query(payload)
                self._send_json(200, result)
            except json.JSONDecodeError:
                self._send_json(400, {"error": "Invalid JSON payload."})
            except Exception as exc:
                self._send_json(500, {"error": f"Agent error: {exc}"})
            return

        if clean_path == "/api/stt":
            try:
                payload = self._read_json_body(limit=12_000_000)
                result = sarvam_voice.transcribe_audio(
                    audio_data_url=payload.get("audioDataUrl", ""),
                    lang=payload.get("lang", "te-IN"),
                    mode=payload.get("mode", "transcribe"),
                    mime_type=payload.get("mimeType", "audio/webm"),
                )
                self._send_json(200 if result.get("ok") else 503 if not result.get("configured") else 502, result)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if clean_path == "/api/tts":
            try:
                payload = self._read_json_body(limit=500_000)
                result = sarvam_voice.synthesize_speech(
                    text=payload.get("text", ""),
                    lang=payload.get("lang", "te-IN"),
                    speaker=payload.get("speaker"),
                )
                self._send_json(200 if result.get("ok") else 503 if not result.get("configured") else 502, result)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if clean_path == "/api/routes":
            try:
                payload = self._read_json_body(limit=500_000)
                result = google_maps_routes.compute_route(
                    stop_ids=payload.get("stopIds"),
                    duration_key=payload.get("duration", "4h"),
                    travel_mode=payload.get("travelMode", "DRIVE"),
                    stops=payload.get("stops"),
                )
                self._send_json(200, result)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if clean_path == "/api/translate":
            try:
                payload = self._read_json_body(limit=500_000)
                target = str(payload.get("targetLang", "te")).strip().lower()
                source = str(payload.get("sourceLang", "auto")).strip().lower()
                texts = payload.get("texts")
                if isinstance(texts, list):
                    translated_list = [agent.translate_text(str(t), target, source) for t in texts[:20]]
                    self._send_json(200, {"ok": True, "targetLang": target, "translations": translated_list})
                    return
                text = str(payload.get("text", ""))
                self._send_json(200, {"ok": True, "targetLang": target, "translated": agent.translate_text(text, target, source)})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if clean_path == "/api/reviews":
            try:
                payload = self._read_json_body(limit=250_000)
                place_id = str(payload.get("placeId", "")).strip()
                comment = str(payload.get("comment", "")).strip()
                author = str(payload.get("author", "")).strip() or "Traveller"
                place_name = str(payload.get("placeName", "")).strip() or place_id
                try:
                    rating = int(payload.get("rating", 0))
                except (TypeError, ValueError):
                    rating = 0
                if not place_id:
                    self._send_json(400, {"error": "placeId is required."})
                    return
                if not (1 <= rating <= 5):
                    self._send_json(400, {"error": "rating must be between 1 and 5."})
                    return
                if not comment:
                    self._send_json(400, {"error": "comment is required."})
                    return
                review = {
                    "id": f"rev-{int(time.time() * 1000)}",
                    "placeId": place_id,
                    "placeName": place_name,
                    "author": author[:60],
                    "rating": rating,
                    "comment": comment[:600],
                    "createdAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
                reviews = load_reviews()
                reviews.insert(0, review)
                save_reviews(reviews)
                updated = get_reviews_summary(place_id)
                self._send_json(201, {"ok": True, "review": review, "stats": updated["stats"], "reviews": updated["reviews"]})
            except json.JSONDecodeError:
                self._send_json(400, {"error": "Invalid JSON payload."})
            except Exception as exc:
                self._send_json(500, {"error": f"Save review failed: {exc}"})
            return

        if clean_path == "/api/upload-image":
            try:
                payload = self._read_json_body(limit=10_000_000)
                url = save_data_url_image(payload.get("dataUrl", ""), payload.get("filename", "story"))
                self._send_json(200, {"url": url})
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"error": f"Upload failed: {exc}"})
            return

        if clean_path == "/api/stories":
            try:
                payload = self._read_json_body(limit=10_000_000)
                story = payload.get("story")
                if not isinstance(story, dict) or not story.get("title"):
                    self._send_json(400, {"error": "Story object with title is required."})
                    return
                img = str(story.get("image", ""))
                if img.startswith("data:image/"):
                    story["image"] = save_data_url_image(img, story.get("title", "story"))
                    story["fallbackImage"] = story["image"]
                rec_audio = str(story.get("recordedAudio", ""))
                if rec_audio.startswith("data:audio/"):
                    story["recordedAudio"] = save_data_url_audio(rec_audio, story.get("title", "voice"))
                story = agent.enrich_story_translations(story)
                stories = load_community_stories()
                stories.insert(0, story)
                save_community_stories(stories)
                vec_sync = supabase_vector.upsert_story(story)
                self._send_json(201, {"story": story, "count": len(stories), "vectorSync": vec_sync})
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"error": f"Save story failed: {exc}"})
            return

        self._send_json(404, {"error": "Not found"})


class ReusableTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    handler = functools.partial(QuietHandler, directory=ROOT)
    with ReusableTCPServer(("0.0.0.0", PORT), handler) as httpd:
        lan_ip = get_lan_ip()
        health = agent.get_health()["stack"]
        print("LOCAL v4.0 web, mobile & Voice AI server running:")
        print(f"  Desktop:  http://localhost:{PORT}")
        print(f"  Mobile:   http://{lan_ip}:{PORT}")
        print(f"  LLM:      {health['llm']['model']} ({'live' if health['llm']['configured'] else 'key not set — grounded fallback'})")
        print(f"  Agent:    LangGraph ({'native' if health['orchestrator']['nativePackageInstalled'] else 'built-in state graph fallback'})")
        print(f"  Voice:    Sarvam AI STT+TTS ({'live' if health['voice']['configured'] else 'key not set — browser Speech API fallback'})")
        print(f"  VectorDB: Supabase pgvector ({'live' if health['vectorDb']['configured'] else 'not set — local RAG fallback'})")
        print(f"  Maps:     Google Maps Routes v2 ({'live' if health['maps']['configured'] else 'key not set — baseline distances'})")
        print("Press Ctrl+C to stop.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")
