"""Render the Dialume top view using only the Python standard library."""
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
layout = json.loads((ROOT / "layout/dialume.json").read_text(encoding="utf-8"))
preview = layout["preview"]
origin = json.loads((ROOT / "hardware/design.json").read_text())["origin"]
source = (ROOT / "firmware/dialume/keymaps/vial/keymap.c").read_text()
base = re.search(r"\[0\]\s*=\s*LAYOUT\((.*?)\),\s*\[1\]", source, re.S).group(1)
names = {"ESC":"Esc", "LSFT":"Shift", "RSFT":"Shift", "MO(1)":"Fn", "LCTL":"Ctrl",
         "SCLN":";", "COMM":",", "DOT":".", "SLSH":"/", "BSPC":"Bksp", "ENT":"Enter", "SPC":"Space"}
codes = [c.strip().removeprefix("KC_") for c in base.split(",")]
count = sum(map(len, layout["left"]["key_rows"]))
assert len(codes) == count + sum(map(len, layout["right"]["key_rows"])) + 2
legends = {"left": codes[:count], "right": codes[count:-2]}
svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                 width="1200", height="480", viewBox="0 0 1200 480")
ET.SubElement(svg, "title").text = "Dialume — split keyboard layout"
ET.SubElement(svg, "desc").text = (
    "Left: one key over two rotary encoders. Right: XIAO touch display. "
    "Each half has a trackball."
)


def shape(parent, tag, **attrs):
    # Use pixel units for text as well as geometry, including in SVG thumbnails.
    attrs = {k: v*80 if isinstance(v, (int, float)) else v for k,v in attrs.items()}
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
    group = shape(svg, "g", id=side, transform=f"translate({offset} 42)",
                  stroke_width=0.018)
    keys = [key for row in data["key_rows"] for key in row]
    w, h = layout["key_size"]
    width = max(x for x, y in keys) + w/2
    height = max(y for x, y in keys) + h/2
    bx, by = data["trackball"]
    r = preview["ball_diameter"][side]/2
    base = "#dce4eb"
    disk(group, bx, by, r+.21, base)
    extra = data.get("display", {}).get("case_extension_mm", 0)/preview["pitch_mm"]
    box(group, (width-extra)/2, height/2, width+.54+extra, height+.54, .32, base)
    for (x, y), code in zip(keys, legends[side], strict=True):
        low = [x, y] in data["thumb_keys"]
        cap = shape(group, "g", **{"class": "key"})
        ET.SubElement(cap, "title").text = "GLP3" if low else "MX"
        box(cap, x, y, w-.08, h-.08, .12, "#cad4df", "#77889a")
        box(cap, x, y-.045, w-.22, h-.24, .09, "#99d5cb" if low else "#fafbfc", "#a2afbf")
        label = names.get(code, code)
        shape(cap, "text", x=x, y=y+.035, font_size=.25 if len(label)==1 else .185,
              font_family="sans-serif", text_anchor="middle", fill="#213c50").text = label
    disk(group, bx, by, r+.075, "#2c3c50")
    disk(group, bx, by, r, "#61758f")
    disk(group, bx-.32*r, by-.37*r, .19*r, "#94a7bc")
    for x, y in data.get("encoders", []):
        x += data["encoder_spec"]["centre_offset_mm"][0] / 19
        radius = preview["knob_diameter"]/2
        disk(group, x, y, radius, "#85390f")
        disk(group, x, y, radius*.89, "#ef893d")
        shape(group, "line", x1=x, y1=y-radius*.9, x2=x, y2=y-radius*.46,
              stroke="#54250e", stroke_width=.055, stroke_linecap="round")
    if "display" in data:
        panel = data["display"]
        pitch = preview["pitch_mm"]
        x, y = [(v-o)/pitch for v,o in zip(panel["screen_center_mm"][:2], origin)]
        box(group, x, y, 22.05/pitch, 41.96/pitch, panel["glass_radius_mm"]/pitch, "#102e3b")
        box(group, x, y, .91, .52, .1, "#107c81")
        for dy, name in [(-.67, "LAYER 0"), (.05, "POINTER"), (.68, "800 CPI")]:
            shape(group, "text", x=x, y=y+dy, font_size=.15, font_family="sans-serif",
                  text_anchor="middle", fill="#b5fff1").text = name


draw_half("left", 48)
draw_half("right", 642)
ET.indent(svg)
(ROOT / "images/layout.svg").write_text(ET.tostring(svg, encoding="unicode") + "\n",
                                         encoding="utf-8")
