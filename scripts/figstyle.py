#!/usr/bin/env python3
"""Colors and font settings shared by the figures."""

PALETTE = {
    "reference": "#000000",
    "system":    "#0072B2",
    "algo":      "#D55E00",
    "measured":  "#009E73",
    "accent":    "#E69F00",
    "ceiling":   "#56B4E9",
    "neutral":   "#7F7F7F",
}

TINT = {
    "system_light": "#D6E4F5",
    "algo_light":   "#F8E5D6",
    "measured_light": "#D6F0E9",
    "block_light":  "#F2F4F6",
    "panel_bg":     "#EFEFEF",
    "wire":         "#BBBBBB",
}

ROLE = {
    "bar":    PALETTE["system"],
    "best":   PALETTE["measured"],
    "no_ris": PALETTE["system"],
    "ris":    PALETTE["algo"],
    "edge":   PALETTE["reference"],
    "grid":   TINT["wire"],
}
RIS_HATCH = "//"

YEAR_RAMP = [PALETTE["system"], "#4692CD", "#8DB9E1"]
PARTIAL_HATCH = "//"


def text_shade(color, k=0.8):
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#{:02X}{:02X}{:02X}".format(*(round(k * v) for v in (r, g, b)))
