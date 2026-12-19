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
    """How a skill reaches a session: write, check, install, fire."""
    s = Scene(dark)
    s.text(40, 20, "claude-skills: how a skill reaches your session", size=30)
    s.note(40, 64, "solid: in this repository · dashed: on your machine or outside")

    s.frame(40, 110, 250, 250, "Author")
    author = s.box(60, 176, 210, 96, "writes or moves\na skill", fill="claude")
    s.frame(330, 110, 380, 250, "claude-skills (this repo)")
    skill = s.box(350, 176, 340, 96, "plugins/<plugin>/skills/\n<skill>/SKILL.md", fill="green")
    s.frame(750, 110, 530, 250, "Your machine", stroke="muted")
    install = s.box(
        770,
        150,
        230,
        100,
        "plugin marketplace add\n+ plugin install\n(or dotfiles install.sh)",
        fill="blue",
        size=18,
        dashed=True,
    )
    session = s.box(
        1030, 150, 230, 100, "Claude Code session:\nrequest matches a\ndescription", fill="violet", size=18, dashed=True
    )
    run = s.box(1030, 270, 230, 70, "/plugin:skill runs\nits steps and scripts", fill="violet", size=18, dashed=True)

    s.arrow([(270, 224), (350, 224)], start=author, end=skill)
    s.arrow([(690, 224), (770, 200)], start=skill, end=install)
    s.arrow([(1000, 200), (1030, 200)], start=install, end=session)
    s.arrow([(1145, 250), (1145, 270)], start=session, end=run)

    s.frame(330, 400, 950, 150, "Checks before a skill ships")
    lint = s.box(
        350, 450, 440, 80, "pre-commit + CI: Agent Skills spec lint,\ntests, gitleaks, JSON/YAML", fill="teal", size=18
    )
    evals = s.box(
        820,
        450,
        440,
        80,
        "trigger evals (claude plugin eval):\nthe right skill fires, the others stay silent",
        fill="yellow",
        size=18,
    )
    s.arrow([(680, 450), (680, 272)], dashed=True, start=lint, end=skill)
    s.arrow([(1040, 450), (1040, 380), (1145, 380), (1145, 340)], dashed=True, start=evals, end=run)
    return s.doc()


def architecture(dark):
    """What the registry is made of, and what it talks to."""
    s = Scene(dark)
    s.text(40, 20, "claude-skills: what it is made of", size=30)
    s.note(40, 64, "solid: in this repository · dashed: outside it")

    s.frame(40, 110, 700, 480, "Repository")
    market = s.box(60, 160, 300, 80, "marketplace\n.claude-plugin/marketplace.json", fill="claude", size=18)
    plugin = s.box(
        60, 280, 300, 100, "plugins/<plugin>/\nplugin.json · skills/\ntools/ · evals/", fill="green", size=18
    )
    skill = s.box(
        60, 420, 300, 100, "skills/<skill>/\nSKILL.md · references/\nscripts/ · assets/", fill="green", size=18
    )
    lint = s.box(420, 160, 290, 80, "scripts/skill-lint.py\ntests/", fill="teal", size=18)
    s.box(420, 280, 290, 100, "docs/assets/\nbanner, social preview\nand their sources", fill="gray", size=18)
    s.box(420, 420, 290, 100, "docs/diagrams/\ngen.py → .excalidraw\n→ .svg light / dark", fill="gray", size=18)
    s.arrow([(210, 240), (210, 280)], start=market, end=plugin)
    s.arrow([(210, 380), (210, 420)], start=plugin, end=skill)

    s.frame(800, 110, 480, 140, "GitHub Actions")
    ci = s.box(820, 160, 440, 70, "pre-commit on every push and PR", fill="teal", size=18)
    s.arrow([(820, 195), (710, 195)], start=ci, end=lint)

    s.frame(800, 290, 480, 300, "Outside", stroke="muted")
    cli = s.box(
        820, 330, 440, 70, "Claude Code CLI: plugin install,\nvalidate, eval", fill="violet", size=18, dashed=True
    )
    dot = s.box(820, 440, 210, 70, "dotfiles\ninstall.sh", fill="blue", size=18, dashed=True)
    api = s.box(1050, 440, 210, 70, "Claude API\n(evals spend tokens)", fill="yellow", size=18, dashed=True)
    s.note(820, 520, "install.sh adds the marketplace and\nenables the plugins in each Claude profile")
    s.arrow([(820, 350), (360, 200)], dashed=True, start=cli, end=market)
    s.arrow([(925, 440), (925, 400)], start=dot, end=cli)
    s.arrow([(1155, 400), (1155, 440)], dashed=True, start=cli, end=api)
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
