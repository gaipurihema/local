"""
Google Maps Routes API v2 Integration
Endpoint: POST https://routes.googleapis.com/directions/v2:computeRoutes
Computes live road/walk distances and durations across BOTH built-in Visakhapatnam stops
and any newly contributed community story places, with coordinate/Haversine fallback when
GOOGLE_MAPS_API_KEY is not set.
"""
from __future__ import annotations

import math
import os
from typing import Any

import requests

ROUTES_ENDPOINT = "https://routes.googleapis.com/directions/v2:computeRoutes"

# Known Visakhapatnam & nearby coordinates for fast offline distance/time estimation
KNOWN_PLACE_COORDS: dict[str, tuple[float, float]] = {
    "kurupam-market": (17.7007, 83.2981),
    "kurupam": (17.7007, 83.2981),
    "one town": (17.6995, 83.2965),
    "ross-hill": (17.6948, 83.2855),
    "ross hill": (17.6948, 83.2855),
    "rk-beach": (17.7176, 83.3302),
    "rk beach": (17.7176, 83.3302),
    "ramakrishna beach": (17.7176, 83.3302),
    "yarada-headland": (17.6548, 83.2683),
    "yarada": (17.6548, 83.2683),
    "etikoppaka": (17.4981, 82.7392),
    "mvp colony": (17.7418, 83.3338),
    "rushikonda": (17.7825, 83.3853),
    "kailasagiri": (17.7492, 83.3422),
    "bheemili": (17.8902, 83.4550),
    "bheemunipatnam": (17.8902, 83.4550),
    "simhachalam": (17.7664, 83.2506),
    "araku": (18.3273, 82.8775),
    "dolphin's nose": (17.6774, 83.2939),
    "jagadamba": (17.7116, 83.3016),
    "beach road": (17.7215, 83.3345),
    "tenneti park": (17.7478, 83.3474),
    "gajuwaka": (17.6883, 83.2186),
    "madhurawada": (17.8190, 83.3568),
}

BASELINE_ROUTES: dict[str, dict[str, Any]] = {
    "2h": {"distanceKm": 3.8, "durationMin": 14, "stopIds": ["kurupam-market", "ross-hill"]},
    "4h": {"distanceKm": 11.4, "durationMin": 45, "stopIds": ["kurupam-market", "ross-hill", "rk-beach"]},
    "full": {"distanceKm": 29.9, "durationMin": 80, "stopIds": ["yarada-headland", "kurupam-market", "ross-hill", "rk-beach"]},
}


def is_configured() -> bool:
    return bool(os.environ.get("GOOGLE_MAPS_API_KEY", "").strip())


def _parse_duration_minutes(duration_str: str) -> int:
    clean = (duration_str or "").strip().rstrip("s")
    try:
        return max(1, round(int(float(clean)) / 60))
    except Exception:
        return 0


def _haversine_km(c1: tuple[float, float], c2: tuple[float, float]) -> float:
    lat1, lon1 = math.radians(c1[0]), math.radians(c1[1])
    lat2, lon2 = math.radians(c2[0]), math.radians(c2[1])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    # Road winding factor ~1.32 for coastal/urban Vizag roads
    return round(2 * 6371.0 * math.asin(math.sqrt(a)) * 1.32, 1)


def _resolve_coord(stop: dict[str, Any]) -> tuple[float, float] | None:
    sid = str(stop.get("id", "")).strip().lower()
    if sid in KNOWN_PLACE_COORDS:
        return KNOWN_PLACE_COORDS[sid]
    text = f"{stop.get('address', '')} {stop.get('title', '')} {stop.get('location', '')}".lower()
    for key, coord in KNOWN_PLACE_COORDS.items():
        if key in text:
            return coord
    return None


def _to_waypoint(stop: dict[str, Any]) -> dict[str, Any]:
    coord = _resolve_coord(stop)
    if coord:
        return {"location": {"latLng": {"latitude": coord[0], "longitude": coord[1]}}}
    addr = str(stop.get("address") or stop.get("location") or stop.get("title") or "Visakhapatnam").strip()
    if "visakhapatnam" not in addr.lower() and "vizag" not in addr.lower() and "andhra" not in addr.lower():
        addr = f"{addr}, Visakhapatnam, Andhra Pradesh, India"
    return {"address": addr}


def _estimate_baseline_with_stops(stops: list[dict[str, Any]], travel_mode: str = "DRIVE") -> dict[str, Any]:
    total_km = 0.0
    total_min = 0
    legs = []
    prev_coord: tuple[float, float] | None = None
    speed_kmh = 4.5 if travel_mode.upper() == "WALK" else 24.0

    for idx, st in enumerate(stops):
        coord = _resolve_coord(st) or (17.7160 + idx * 0.012, 83.3050 + idx * 0.010)
        if prev_coord is not None:
            km = max(0.8, _haversine_km(prev_coord, coord))
            mins = max(4, round((km / speed_kmh) * 60))
            total_km += km
            total_min += mins
            legs.append({"distanceKm": km, "durationMin": mins})
        prev_coord = coord

    total_km = round(total_km, 1)
    dur_text = f"{total_min // 60} hr {total_min % 60} min" if total_min >= 60 else f"{total_min} min"
    return {
        "distanceKm": total_km,
        "durationMin": total_min,
        "legs": legs,
        "meta": f"{len(stops)} stops · {total_km} km · {dur_text} transit",
    }


def compute_route(
    stop_ids: list[str] | None = None,
    duration_key: str = "4h",
    travel_mode: str = "DRIVE",
    stops: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Compute multi-stop distance & duration via Google Maps Routes API v2.
    Accepts either `stops` (list of {id, title, address, location} including newly added places)
    or `stop_ids` / `duration_key`.
    """
    baseline = BASELINE_ROUTES.get(duration_key, BASELINE_ROUTES["4h"])
    resolved_stops: list[dict[str, Any]] = []

    if isinstance(stops, list) and len(stops) >= 2:
        resolved_stops = stops
    else:
        ids = [sid for sid in (stop_ids or baseline["stopIds"]) if sid]
        if len(ids) < 2:
            ids = baseline["stopIds"]
        resolved_stops = [{"id": sid, "title": sid} for sid in ids]

    has_custom = any(str(s.get("id", "")) not in KNOWN_PLACE_COORDS for s in resolved_stops)
    est = _estimate_baseline_with_stops(resolved_stops, travel_mode)

    if not is_configured():
        # Preserve exact baseline numbers for built-in 2h/4h/full when no custom stops are added
        if not has_custom and len(resolved_stops) == len(baseline["stopIds"]) and all(
            s.get("id") in baseline["stopIds"] for s in resolved_stops
        ):
            dur_min = baseline["durationMin"]
            dur_text = f"{dur_min // 60} hr {dur_min % 60} min" if dur_min >= 60 else f"{dur_min} min"
            return {
                "ok": True,
                "live": False,
                "provider": "baseline",
                "durationKey": duration_key,
                "distanceKm": baseline["distanceKm"],
                "durationMin": dur_min,
                "stopsCount": len(resolved_stops),
                "legs": est["legs"],
                "meta": f"{len(resolved_stops)} stops · {baseline['distanceKm']} km · {dur_text} transit",
            }
        return {
            "ok": True,
            "live": False,
            "provider": "estimated",
            "durationKey": duration_key,
            "distanceKm": est["distanceKm"],
            "durationMin": est["durationMin"],
            "stopsCount": len(resolved_stops),
            "legs": est["legs"],
            "meta": est["meta"],
        }

    waypoints = [_to_waypoint(s) for s in resolved_stops]
    mode = travel_mode.upper() if travel_mode.upper() in ("DRIVE", "WALK", "BICYCLE", "TWO_WHEELER") else "DRIVE"
    body: dict[str, Any] = {
        "origin": waypoints[0],
        "destination": waypoints[-1],
        "travelMode": mode,
        "routingPreference": "TRAFFIC_AWARE" if mode in ("DRIVE", "TWO_WHEELER") else "ROUTING_PREFERENCE_UNSPECIFIED",
        "languageCode": "en-IN",
        "units": "METRIC",
    }
    if len(waypoints) > 2:
        body["intermediates"] = waypoints[1:-1]

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": os.environ.get("GOOGLE_MAPS_API_KEY", "").strip(),
        "X-Goog-FieldMask": "routes.duration,routes.distanceMeters,routes.legs.duration,routes.legs.distanceMeters,routes.polyline.encodedPolyline",
    }

    try:
        resp = requests.post(ROUTES_ENDPOINT, headers=headers, json=body, timeout=10)
        if resp.status_code >= 400:
            return {
                "ok": False,
                "live": False,
                "provider": "google_maps_error",
                "error": f"Google Maps Routes HTTP {resp.status_code}: {resp.text[:220]}",
                "distanceKm": est["distanceKm"],
                "durationMin": est["durationMin"],
                "stopsCount": len(resolved_stops),
                "legs": est["legs"],
                "meta": est["meta"],
            }
        data = resp.json()
        routes = data.get("routes") or []
        if not routes:
            raise ValueError("No route returned.")
        route = routes[0]
        dist_km = round(float(route.get("distanceMeters", 0)) / 1000.0, 1)
        dur_min = _parse_duration_minutes(str(route.get("duration", "0s")))
        legs = []
        for leg in route.get("legs") or []:
            legs.append({
                "distanceKm": round(float(leg.get("distanceMeters", 0)) / 1000.0, 1),
                "durationMin": _parse_duration_minutes(str(leg.get("duration", "0s"))),
            })
        dur_text = f"{dur_min // 60} hr {dur_min % 60} min" if dur_min >= 60 else f"{dur_min} min"
        return {
            "ok": True,
            "live": True,
            "provider": "google_maps_routes_v2",
            "durationKey": duration_key,
            "distanceKm": dist_km,
            "durationMin": dur_min,
            "stopsCount": len(resolved_stops),
            "legs": legs,
            "encodedPolyline": (route.get("polyline") or {}).get("encodedPolyline", ""),
            "meta": f"{len(resolved_stops)} stops · {dist_km} km · {dur_text} transit",
        }
    except Exception as exc:
        return {
            "ok": False,
            "live": False,
            "provider": "baseline_fallback",
            "error": str(exc),
            "distanceKm": est["distanceKm"],
            "durationMin": est["durationMin"],
            "stopsCount": len(resolved_stops),
            "legs": est["legs"],
            "meta": est["meta"],
        }
