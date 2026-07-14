import pydeck as pdk
import pandas as pd
import numpy as np
from typing import Optional, List

# Carto dark-matter — no built-in 3D buildings
MAP_STYLE = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"

HEATMAP_COLORS = [
    [0,   0,   180, 10],
    [0,   100, 255, 150],
    [0,   210, 140, 190],
    [255, 230,   0, 210],
    [255, 120,   0, 230],
    [210,   0,   0, 245],
]

# Major Heilbronn districts — rendered as floating labels above all geometry
HEILBRONN_LABELS = [
    {"name": "HEILBRONN",     "lat": 49.1427, "lon": 9.2109, "size": 20},
    {"name": "BÖCKINGEN",     "lat": 49.1360, "lon": 9.1810, "size": 14},
    {"name": "SONTHEIM",      "lat": 49.1160, "lon": 9.2200, "size": 14},
    {"name": "KLINGENBERG",   "lat": 49.1560, "lon": 9.2470, "size": 13},
    {"name": "NECKARGARTACH", "lat": 49.1720, "lon": 9.2060, "size": 13},
    {"name": "FRANKENBACH",   "lat": 49.1640, "lon": 9.1730, "size": 13},
    {"name": "BIBERACH",      "lat": 49.1090, "lon": 9.1880, "size": 12},
    {"name": "KIRCHHAUSEN",   "lat": 49.1820, "lon": 9.1620, "size": 12},
    {"name": "FLEIN",         "lat": 49.1020, "lon": 9.2060, "size": 12},
]


def buildings_layer(geojson: dict, opacity: float = 0.88) -> pdk.Layer:
    features = geojson.get("features", [])
    has_color = bool(features) and "color" in features[0].get("properties", {})
    fill = "properties.color" if has_color else [88, 94, 115, max(0, min(255, int(opacity * 255)))]
    return pdk.Layer(
        "GeoJsonLayer",
        data=geojson,
        extruded=True,
        get_elevation="properties.height",
        elevation_scale=1,
        get_fill_color=fill,
        line_width_min_pixels=0,
        pickable=False,
        stroked=False,
        filled=True,
        wireframe=False,
        opacity=opacity,
    )


def colored_buildings_geojson(geojson: dict, df: pd.DataFrame, sensor: str) -> dict:
    """
    Return GeoJSON with per-building fill colors based on the sensor value
    of the nearest UAV measurement point.  Color scale mirrors HEATMAP_COLORS.
    """
    sensor_data = df[["latitude", "longitude", sensor]].dropna()
    features = geojson.get("features", [])
    if sensor_data.empty or not features:
        return geojson

    s_min = float(sensor_data[sensor].min())
    s_max = float(sensor_data[sensor].max())
    rng   = s_max - s_min if s_max != s_min else 1.0

    uav_lats = sensor_data["latitude"].values
    uav_lons = sensor_data["longitude"].values
    uav_vals = sensor_data[sensor].values

    # Six colour stops mirroring HEATMAP_COLORS (blue → green → yellow → red)
    stops = np.array([
        [0,   0,   180],
        [0,   100, 255],
        [0,   210, 140],
        [255, 230,   0],
        [255, 120,   0],
        [210,   0,   0],
    ], dtype=float)

    n = len(features)

    # Extract polygon centroids
    centroid_lons = np.empty(n)
    centroid_lats = np.empty(n)
    for i, feat in enumerate(features):
        ring = feat["geometry"]["coordinates"][0]
        centroid_lons[i] = sum(c[0] for c in ring) / len(ring)
        centroid_lats[i] = sum(c[1] for c in ring) / len(ring)

    # Vectorised nearest-neighbour assignment
    dlat    = centroid_lats[:, np.newaxis] - uav_lats[np.newaxis, :]
    dlon    = centroid_lons[:, np.newaxis] - uav_lons[np.newaxis, :]
    nearest = np.argmin(dlat ** 2 + dlon ** 2, axis=1)
    vals    = uav_vals[nearest]

    # Normalise and interpolate through 6 colour stops
    t    = np.clip((vals - s_min) / rng, 0.0, 1.0)
    t5   = t * 5.0
    i_lo = np.minimum(t5.astype(int), 4)
    frac = (t5 - i_lo)[:, np.newaxis]
    rgb  = (stops[i_lo] + frac * (stops[i_lo + 1] - stops[i_lo])).astype(int)

    colored = [
        {
            "type":       "Feature",
            "geometry":   feat["geometry"],
            "properties": {
                "height": feat["properties"]["height"],
                "color":  [int(rgb[i, 0]), int(rgb[i, 1]), int(rgb[i, 2]), 210],
            },
        }
        for i, feat in enumerate(features)
    ]
    return {"type": "FeatureCollection", "features": colored}


def heatmap_layer(
    df: pd.DataFrame,
    sensor: str,
    radius: int = 80,
    intensity: float = 1.0,
    opacity: float = 1.0,
) -> pdk.Layer:
    data = (
        df[["latitude", "longitude", sensor]]
        .dropna()
        .rename(columns={"latitude": "lat", "longitude": "lon"})
        .copy()
    )
    s_min, s_max = data[sensor].min(), data[sensor].max()
    rng = s_max - s_min if s_max != s_min else 1.0
    data["weight"] = (data[sensor] - s_min) / rng
    return pdk.Layer(
        "HeatmapLayer",
        data=data,
        get_position=["lon", "lat"],
        get_weight="weight",
        radiusPixels=radius,
        intensity=intensity,
        threshold=0.03,
        color_range=HEATMAP_COLORS,
        aggregation="MEAN",
        opacity=opacity,
    )


def elevated_scatter_layer(df: pd.DataFrame, sensor: str) -> Optional[pdk.Layer]:
    """
    Colored scatter points rendered at the UAV's actual flight altitude.
    These float above the 3D buildings, so they are always visible.
    """
    cols = ["latitude", "longitude", sensor]
    have_alt = "altitude" in df.columns
    if have_alt:
        cols.append("altitude")

    data = (
        df[cols].dropna(subset=["latitude", "longitude", sensor])
        .rename(columns={"latitude": "lat", "longitude": "lon"})
        .copy()
    )
    if data.empty:
        return None

    data["elevation"] = data["altitude"].fillna(80.0) if have_alt else 80.0

    return pdk.Layer(
        "ScatterplotLayer",
        data=data,
        get_position=["lon", "lat", "elevation"],
        get_fill_color=[255, 255, 255, 180],
        get_radius=40,
        radius_min_pixels=4,
        pickable=True,
        auto_highlight=True,
        stroked=False,
    )


def scatter_layer(df: pd.DataFrame, sensor: str) -> pdk.Layer:
    """Flat (ground-level) scatter layer for 2D view."""
    data = (
        df[["latitude", "longitude", sensor]]
        .dropna()
        .rename(columns={"latitude": "lat", "longitude": "lon"})
        .copy()
    )
    s_min, s_max = data[sensor].min(), data[sensor].max()
    rng = s_max - s_min if s_max != s_min else 1.0

    def _color(v):
        t = (v - s_min) / rng
        return [int(1 + t * 219), int(152 - t * 152), int(180 - t * 180), 230]

    data["color"] = data[sensor].apply(_color)
    return pdk.Layer(
        "ScatterplotLayer",
        data=data,
        get_position=["lon", "lat"],
        get_color="color",
        get_radius=25,
        pickable=True,
        auto_highlight=True,
    )


def threshold_layer(df: pd.DataFrame, sensor: str, threshold: float) -> Optional[pdk.Layer]:
    if sensor not in df.columns:
        return None
    above = (
        df[df[sensor] > threshold][["latitude", "longitude", sensor]]
        .dropna()
        .rename(columns={"latitude": "lat", "longitude": "lon"})
        .copy()
    )
    if above.empty:
        return None
    return pdk.Layer(
        "ScatterplotLayer",
        data=above,
        get_position=["lon", "lat"],
        get_fill_color=[255, 50, 50, 200],
        get_line_color=[255, 150, 150, 255],
        get_radius=55,
        radius_min_pixels=8,
        pickable=False,
        stroked=True,
        line_width_min_pixels=2,
    )


def path_layer(df: pd.DataFrame) -> Optional[pdk.Layer]:
    ordered = df.sort_values("timestamp") if "timestamp" in df.columns else df
    coords = ordered[["longitude", "latitude"]].dropna().values.tolist()
    if len(coords) < 2:
        return None
    return pdk.Layer(
        "PathLayer",
        data=[{"path": coords}],
        get_path="path",
        get_color=[30, 144, 255, 220],
        get_width=5,
        pickable=False,
    )


def places_text_layer(elevation: int = 320) -> pdk.Layer:
    """
    District and city name labels rendered at a fixed elevation well above
    all 3D buildings so they are always readable from any camera angle.
    """
    data = [
        {"name": p["name"], "lat": p["lat"], "lon": p["lon"],
         "size": p["size"], "elev": elevation}
        for p in HEILBRONN_LABELS
    ]
    return pdk.Layer(
        "TextLayer",
        data=data,
        get_position=["lon", "lat", "elev"],
        get_text="name",
        get_size="size",
        size_scale=1,
        get_color=[255, 255, 255, 255],
        get_background_color=[8, 10, 18, 210],
        background=True,
        billboard=True,
        font_weight=800,
        pickable=False,
        font_family="'SF Pro Display', 'Segoe UI', system-ui, sans-serif",
        parameters={"depthTest": False},
    )


def build_deck(
    df: pd.DataFrame,
    sensor: str,
    show_heatmap: bool = True,
    show_scatter: bool = True,
    show_path: bool = True,
    heatmap_radius: int = 80,
    heatmap_intensity: float = 1.0,
    buildings: Optional[dict] = None,
    threshold: Optional[float] = None,
) -> pdk.Deck:
    center_lat = df["latitude"].mean()
    center_lon = df["longitude"].mean()

    bldg_opacity = 0.60
    heat_opacity = 0.80

    layers: List[pdk.Layer] = []

    # 1 — Gray city base
    if buildings:
        layers.append(buildings_layer(buildings, opacity=bldg_opacity))

    # 2 — Flight path
    if show_path:
        pl = path_layer(df)
        if pl:
            layers.append(pl)

    # 3 — Flat heatmap (ground-level projection)
    if show_heatmap:
        layers.append(heatmap_layer(df, sensor, heatmap_radius, heatmap_intensity, opacity=heat_opacity))

    # 4 — Elevated UAV measurement points (float above buildings)
    if show_scatter:
        el = elevated_scatter_layer(df, sensor)
        if el:
            layers.append(el)

    # 5 — Threshold warning points
    if threshold is not None:
        tl = threshold_layer(df, sensor, threshold)
        if tl:
            layers.append(tl)

    view = pdk.ViewState(
        latitude=center_lat,
        longitude=center_lon,
        zoom=13,
        pitch=52,
        bearing=-18,
    )

    return pdk.Deck(
        layers=layers,
        initial_view_state=view,
        map_style=MAP_STYLE,
        tooltip={
            "html": "<b>Sensor:</b> {" + sensor + "}<br/><b>Lat:</b> {lat}<br/><b>Lon:</b> {lon}",
            "style": {
                "color": "white",
                "backgroundColor": "#1a1a2e",
                "padding": "8px",
                "borderRadius": "6px",
            },
        },
    )
