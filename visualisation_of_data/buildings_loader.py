"""
Fetches Heilbronn building footprints from OpenStreetMap via the Overpass API.
Results are cached to disk so subsequent runs are instant.
"""
import json
import requests
import streamlit as st
from pathlib import Path
from typing import Optional

HEILBRONN_BBOX = (49.10, 9.16, 49.18, 9.26)   # south, west, north, east
_CACHE_PATH = Path(__file__).parent / "buildings_heilbronn.geojson"
_OVERPASS_URL = "https://overpass-api.de/api/interpreter"
_TIMEOUT = 90


def _parse_height(tags: dict) -> float:
    for key in ("height", "building:height"):
        val = tags.get(key)
        if val:
            try:
                return float(str(val).split()[0].replace(",", "."))
            except (ValueError, IndexError):
                pass
    levels = tags.get("building:levels") or tags.get("levels")
    if levels:
        try:
            return float(levels) * 3.2
        except (TypeError, ValueError):
            pass
    return 10.0


def _osm_to_geojson(osm_data: dict) -> dict:
    nodes: dict = {}
    for el in osm_data.get("elements", []):
        if el["type"] == "node":
            nodes[el["id"]] = (el["lon"], el["lat"])

    features = []
    for el in osm_data.get("elements", []):
        if el["type"] != "way":
            continue
        tags = el.get("tags", {})
        if "building" not in tags:
            continue

        coords = [nodes[nid] for nid in el.get("nodes", []) if nid in nodes]
        if len(coords) < 4:
            continue
        if coords[0] != coords[-1]:
            coords.append(coords[0])

        features.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [coords]},
            "properties": {"height": _parse_height(tags)},
        })

    return {"type": "FeatureCollection", "features": features}


_HEADERS = {
    "Accept": "application/json",
    "User-Agent": "cps-air-tum/1.0 (educational UAV visualization)",
}


def _fetch_overpass() -> Optional[dict]:
    south, west, north, east = HEILBRONN_BBOX
    query = (
        f"[out:json][timeout:60];\n"
        f"(way[\"building\"]({south},{west},{north},{east}););\n"
        f"out body;\n>;\nout skel qt;"
    )
    try:
        r = requests.get(
            _OVERPASS_URL,
            params={"data": query},
            headers=_HEADERS,
            timeout=_TIMEOUT,
        )
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


@st.cache_data(ttl=86400)
def load_buildings() -> Optional[dict]:
    """Heilbronn building GeoJSON (cached to disk after first Overpass fetch)."""
    if _CACHE_PATH.exists():
        try:
            with open(_CACHE_PATH) as f:
                data = json.load(f)
            if data.get("features"):
                return data
        except Exception:
            pass

    osm = _fetch_overpass()
    if osm is None:
        return None

    geojson = _osm_to_geojson(osm)
    try:
        with open(_CACHE_PATH, "w") as f:
            json.dump(geojson, f, separators=(",", ":"))
    except Exception:
        pass
    return geojson
