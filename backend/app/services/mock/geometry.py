"""地块边界与设备点位：在局部米制坐标中按田埂方向生成旋转矩形，再换算为经纬度。"""

from __future__ import annotations

from math import cos, radians, sin

from app.services.mock import config

_M_PER_DEG_LAT = 111_132.0
SQUARE_METERS_PER_MU = 666.6667


def _m_per_deg_lon() -> float:
    return 111_320.0 * cos(radians(config.FIELD_ANCHOR_LAT))


def _axes() -> tuple[tuple[float, float], tuple[float, float]]:
    theta = radians(config.FIELD_ROTATION_DEG)
    along_row = (cos(theta), sin(theta))
    across_row = (-sin(theta), cos(theta))
    return along_row, across_row


def local_to_lonlat(a: float, b: float) -> list[float]:
    """a 沿行方向（东偏北），b 垂直行方向（北偏西），单位米。"""
    (ux, uy), (vx, vy) = _axes()
    east = a * ux + b * vx
    north = a * uy + b * vy
    return [
        round(config.FIELD_ANCHOR_LON + east / _m_per_deg_lon(), 7),
        round(config.FIELD_ANCHOR_LAT + north / _M_PER_DEG_LAT, 7),
    ]


def plot_extent(persona: config.PlotPersona) -> tuple[float, float, float, float]:
    width = config.FIELD_COLUMN_WIDTH_M
    inset = config.FIELD_INSET_M
    a0 = persona.column * width + inset
    a1 = (persona.column + 1) * width - inset
    if persona.row == "north":
        b0, b1 = inset, config.NORTH_ROW_DEPTH_M - inset
    else:
        b0, b1 = -config.SOUTH_ROW_DEPTH_M + inset, -inset
    return a0, a1, b0, b1


def plot_polygon(persona: config.PlotPersona) -> dict:
    a0, a1, b0, b1 = plot_extent(persona)
    ring = [
        local_to_lonlat(a0, b0),
        local_to_lonlat(a1, b0),
        local_to_lonlat(a1, b1),
        local_to_lonlat(a0, b1),
        local_to_lonlat(a0, b0),
    ]
    return {"type": "Polygon", "coordinates": [ring]}


def plot_area_mu(persona: config.PlotPersona) -> float:
    a0, a1, b0, b1 = plot_extent(persona)
    return round((a1 - a0) * (b1 - b0) / SQUARE_METERS_PER_MU, 2)


def field_node_location(persona: config.PlotPersona) -> list[float]:
    """节点装在靠近中间田埂一侧、地块宽度中线上。"""
    a0, a1, b0, b1 = plot_extent(persona)
    a = (a0 + a1) / 2
    b = b0 + 12 if persona.row == "north" else b1 - 12
    return local_to_lonlat(a, b)


def weather_station_location() -> list[float]:
    """气象站立在两排之间的田埂上、第二与第三列之间。"""
    return local_to_lonlat(2 * config.FIELD_COLUMN_WIDTH_M, 0.0)
