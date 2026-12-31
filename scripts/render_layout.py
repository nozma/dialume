"""Render the Dialume top view using only the Python standard library."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
layout = json.loads((ROOT / "layout/dialume.json").read_text(encoding="utf-8"))
preview = layout["preview"]
svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                 width="1200", height="480", viewBox="0 0 1200 480")
ET.SubElement(svg, "title").text = "Dialume — split keyboard layout"
ET.SubElement(svg, "desc").text = (
    "Left: one key over two rotary encoders. Right: portrait OLED. "
    "Each half has a trackball."
)


def shape(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {
        k.replace("_", "-"): f"{v:g}" if isinstance(v, float) else str(v)
        for k, v in attrs.items()
    })


def box(parent, x, y, w, h, radius, fill, stroke="none"):
    shape(parent, "rect", x=x-w/2, y=y-h/2, width=w, height=h,
          rx=radius, fill=fill, stroke=stroke)


def disk(parent, x, y, r, fill, stroke="none"):
    shape(parent, "circle", cx=x, cy=y, r=r, fill=fill, stroke=stroke)


def draw_half(side, offset):
    data = layout[side]
    group = shape(svg, "g", id=side, transform=f"translate({offset} 42) scale(80)",
                  stroke_width=0.018)
    keys = [key for row in data["key_rows"] for key in row]
    w, h = layout["key_size"]
    width = max(x for x, y in keys) + w/2
    height = max(y for x, y in keys) + h/2
    bx, by = data["trackball"]
    r = preview["ball_diameter"][side]/2
    base = "#dce4eb"
    disk(group, bx, by, r+.21, base)
    box(group, width/2, height/2, width+.54, height+.54, .32, base)
    for x, y in keys:
        low = [x, y] in data["thumb_keys"]
        cap = shape(group, "g", **{"class": "key"})
        ET.SubElement(cap, "title").text = "GLP3" if low else "MX"
        box(cap, x, y, w-.08, h-.08, .12, "#cad4df", "#77889a")
        box(cap, x, y-.045, w-.22, h-.24, .09, "#99d5cb" if low else "#fafbfc", "#a2afbf")
    disk(group, bx, by, r+.075, "#2c3c50")
    disk(group, bx, by, r, "#61758f")
    disk(group, bx-.32*r, by-.37*r, .19*r, "#94a7bc")
    for x, y in data.get("encoders", []):
        radius = preview["knob_diameter"]/2
        disk(group, x, y, radius, "#85390f")
        disk(group, x, y, radius*.89, "#ef893d")
        shape(group, "line", x1=x, y1=y-radius*.9, x2=x, y2=y-radius*.46,
              stroke="#54250e", stroke_width=.055, stroke_linecap="round")
    if "oled" in data:
        x, y = data["oled"]["center"]
        ow, oh = (mm / preview["pitch_mm"] for mm in data["oled"]["estimated_board_size_mm"])
        box(group, x, y, ow, oh, .08, "#107c81")
        box(group, x, y, ow-.12, oh-.18, .05, "#102e3b")
        for i, length in enumerate([.45, .34, .23, .45, .39, .28]):
            box(group, x-.225+length/2, y-.6+i*.24, length, .075, .022, "#64efda")


draw_half("left", 48)
draw_half("right", 642)
ET.indent(svg)
(ROOT / "images/layout.svg").write_text(ET.tostring(svg, encoding="unicode") + "\n",
                                         encoding="utf-8")
