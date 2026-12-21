#!/usr/bin/env python3
"""Build the README diagrams as .excalidraw scenes (light + dark).

Usage: python3 docs/diagrams/gen.py [OUTDIR]   (default: docs/diagrams)
Writes each scene of SCENES as NAME.excalidraw and NAME-dark.excalidraw. Layout as code: fixed
coordinates, fixed seeds, so a second run gives the same files. Excalifont, sketchy strokes (Excalidraw style).
Then render.py exports each scene to SVG. Hand edits to a scene are overwritten: change this file instead.
"""

import json
import random
import sys

LIGHT = {"bg": "#ffffff", "ink": "#1e1e1e", "muted": "#6b737c", "claude": "#d97757", "stop": "#c92a2a"}
DARK = {"bg": "#0d1117", "ink": "#d0d7de", "muted": "#8b949e", "claude": "#d97757", "stop": "#ff8787"}
# light fill -> dark fill (same hue, low luminance)
FILLS = {
    "blue": ("#a5d8ff", "#1b3a57"),
    "green": ("#b2f2bb", "#1d4428"),
    "teal": ("#c3fae8", "#143f37"),
    "red": ("#ffc9c9", "#562525"),
    "violet": ("#d0bfff", "#35275c"),
    "yellow": ("#ffec99", "#4a3f12"),
    "claude": ("#f9d9cb", "#5c2f1f"),
    "gray": ("#e9ecef", "#262c33"),
    "none": ("transparent", "transparent"),
}
EXCALIFONT = 5
CHAR_W = 0.5  # average glyph width / font size, enough to size free text


class Scene:
    def __init__(self, dark):
        self.dark = dark
        self.pal = DARK if dark else LIGHT
        self.els = []
        self.n = 0
        self.rnd = random.Random(42)

    def _base(self, kind, x, y, w, h, **kw):
        self.n += 1
        el = {
            "id": f"{kind[:2]}{self.n}",
            "type": kind,
            "x": x,
            "y": y,
            "width": w,
            "height": h,
            "angle": 0,
            "strokeColor": self.pal["ink"],
            "backgroundColor": "transparent",
            "fillStyle": "solid",
            "strokeWidth": 2,
            "strokeStyle": "solid",
            "roughness": 1,
            "opacity": 100,
            "groupIds": [],
            "frameId": None,
            "roundness": None,
            "seed": self.rnd.randint(1, 2**31 - 1),
            "version": 1,
            "versionNonce": self.rnd.randint(1, 2**31 - 1),
            "isDeleted": False,
            "boundElements": [],
            "updated": 1,
            "link": None,
            "locked": False,
        }
        el.update(kw)
        self.els.append(el)
        return el

    def text(self, x, y, s, size=20, align="left", w=None, color=None, container=None, valign="top"):
        lines = s.split("\n")
        h = len(lines) * size * 1.25
        if w is None:
            w = max(len(line) for line in lines) * size * CHAR_W
        return self._base(
            "text",
            x,
            y,
            w,
            h,
            text=s,
            originalText=s,
            fontSize=size,
            fontFamily=EXCALIFONT,
            textAlign=align,
            verticalAlign=valign,
            containerId=container,
            lineHeight=1.25,
            autoResize=True,
            strokeColor=self.pal.get(color, color) or self.pal["ink"],
        )

    def note(self, x, y, s, size=18, color="muted"):
        return self.text(x, y, s, size=size, color=color)

    def box(self, x, y, w, h, label="", fill="gray", size=20, dashed=False, ellipse=False, stroke=None, width=2):
        el = self._base(
            "ellipse" if ellipse else "rectangle",
            x,
            y,
            w,
            h,
            backgroundColor=FILLS[fill][1 if self.dark else 0],
            strokeStyle="dashed" if dashed else "solid",
            strokeWidth=width,
            strokeColor=self.pal.get(stroke, stroke) or self.pal["ink"],
            roundness=None if ellipse else {"type": 3},
        )
        if label:
            th = (label.count("\n") + 1) * size * 1.25
            t = self.text(
                x + 6, y + (h - th) / 2, label, size=size, align="center", w=w - 12, container=el["id"], valign="middle"
            )
            el["boundElements"].append({"type": "text", "id": t["id"]})
        return el

    def frame(self, x, y, w, h, title, size=22, stroke="muted", width=2):
        el = self.box(x, y, w, h, fill="none", dashed=True, stroke=stroke, width=width)
        self.text(x + 14, y + 10, title, size=size, color=stroke)
        return el

    def arrow(self, pts, both=False, dashed=False, start=None, end=None, color=None):
        x0, y0 = pts[0]
        rel = [[px - x0, py - y0] for px, py in pts]
        xs = [p[0] for p in rel]
        ys = [p[1] for p in rel]
        el = self._base(
            "arrow",
            x0,
            y0,
            max(xs) - min(xs),
            max(ys) - min(ys),
            points=rel,
            lastCommittedPoint=None,
            startArrowhead="arrow" if both else None,
            endArrowhead="arrow",
            elbowed=False,
            strokeStyle="dashed" if dashed else "solid",
            strokeColor=self.pal.get(color, color) or self.pal["ink"],
            roundness={"type": 2} if len(pts) == 2 else None,
            startBinding=None,
            endBinding=None,
        )
        for key, tgt in (("startBinding", start), ("endBinding", end)):
            if tgt is not None:
                el[key] = {"elementId": tgt["id"], "focus": 0, "gap": 4}
                tgt["boundElements"].append({"type": "arrow", "id": el["id"]})
        return el

    def doc(self):
        return {
            "type": "excalidraw",
            "version": 2,
            "source": "https://excalidraw.com",
            "elements": self.els,
            "appState": {"viewBackgroundColor": self.pal["bg"], "gridSize": None},
            "files": {},
        }


def functional(dark):
    """The user's path: who does what, step by step. Replace these placeholder steps with the product's real ones."""
    s = Scene(dark)
    s.text(40, 20, "{{NAME}}: how it works for its users", size=30)
    s.note(40, 64, "solid: in this repository · dashed: outside it")

    s.frame(40, 110, 300, 200, "Who")
    who = s.box(60, 170, 260, 90, "a user with\na need", fill="claude")
    s.frame(400, 110, 880, 200, "{{NAME}}")
    step1 = s.box(420, 170, 250, 90, "1. first step", fill="blue")
    step2 = s.box(720, 170, 250, 90, "2. the work", fill="green")
    step3 = s.box(1010, 170, 250, 90, "3. the result", fill="teal")

    s.arrow([(320, 215), (420, 215)], start=who, end=step1)
    s.arrow([(670, 215), (720, 215)], start=step1, end=step2)
    s.arrow([(970, 215), (1010, 215)], start=step2, end=step3)
    return s.doc()


def architecture(dark):
    """Who calls what. Replace these placeholder boxes with the project's real parts."""
    s = Scene(dark)
    s.text(40, 20, "{{NAME}}: how it fits together", size=30)
    s.note(40, 64, "solid: in this repository · dashed: outside it")

    s.frame(40, 110, 300, 260, "Users")
    user = s.box(60, 176, 260, 76, "people, agents,\nscheduled jobs", fill="claude")
    s.frame(400, 110, 520, 260, "{{NAME}}")
    entry = s.box(420, 176, 230, 76, "entry point\n(CLI, app, API)", fill="blue")
    core = s.box(670, 176, 230, 76, "core library\nall the rules", fill="green")
    s.frame(980, 110, 300, 260, "Outside", stroke="muted")
    ext = s.box(1000, 176, 260, 76, "external service", fill="violet", dashed=True)

    s.arrow([(320, 214), (420, 214)], start=user, end=entry)
    s.arrow([(650, 214), (670, 214)], start=entry, end=core)
    s.arrow([(900, 214), (1000, 214)], both=True, start=core, end=ext)
    return s.doc()


SCENES = (("functional", functional), ("architecture", architecture))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "docs/diagrams"
    for name, fn in SCENES:
        for dark, suffix in ((False, ""), (True, "-dark")):
            with open(f"{out}/{name}{suffix}.excalidraw", "w") as f:
                json.dump(fn(dark), f, indent=1)
                f.write("\n")


if __name__ == "__main__":
    main()
