#!/usr/bin/env python3
"""Audit READMEs against the house style (references/house-style.md). Standard library only.

Usage:
  readme-audit.py REPO_DIR [REPO_DIR ...]   one repo: every finding; several: one drift table
  readme-audit.py --sitemap REPO_DIR        entries missing from / gone from the source map
Options: --seo (description, topics, website via gh api; V6 on a private repository), --progress (Belayline block against the issues), --no-files (README without checkout), --stars N (star-history rule C1), --profile app|tool|lib|ops (else the README's
<!-- readme:profile X --> marker, else guessed). Exit 1 when a 🔴 finding remains.
"""

import argparse
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

RED, ORANGE = "🔴", "🟠"
PUBLIC = {"app", "tool", "lib"}
STAR_THRESHOLD = 25
SYNONYMS = {
    r"quickstart|getting started|run your own|démarrer|install(ation)?": "Quick start",
    r"how it fits together|architecture": "How it works",
    r"what it is made of|contents|structure|carte|layout": "Source map",
    r"licen[cs]e and .+|licen[cs]e & .+": "License",
}
CANONICAL = [
    "why",
    "pourquoi",
    "what it does",
    "how it works",
    "comment ça marche",
    "features",
    "fonctionnalités",
    "quick start",
    "démarrage rapide",
    "configuration",
    "source map",
    "carte du code",
    "progress",
    "avancement",
    "development",
    "développement",
    "contributing",
    "contribuer",
    "license",
    "licence",
    "support",
    "soutenir",
]
IGNORED_ENTRIES = {".git", ".DS_Store", "node_modules", ".build", "build", "dist", "__pycache__"}
SITEMAP = re.compile(r"<!-- readme:begin sitemap -->(.*?)<!-- readme:end sitemap -->", re.DOTALL)
IMG = re.compile(r'<img[^>]*?src="([^"]+)"[^>]*>|!\[([^\]]*)\]\(([^)\s]+)[^)]*\)')


def readme_of(repo: Path) -> Path | None:
    return next((p for p in sorted(repo.iterdir()) if re.fullmatch(r"readme(\.md)?", p.name, re.IGNORECASE)), None)


def profile_of(repo: Path, text: str, forced: str | None) -> str:
    if forced:
        return forced
    marker = re.search(r"<!-- readme:profile (\w+) -->", text)
    if marker:
        return marker.group(1)
    # a backend of an app (ios-app_x_backend) is a service, not an app
    if list(repo.glob("*.xcodeproj")) or (repo.name.startswith("ios-app") and "backend" not in repo.name.lower()):
        return "app"
    has_badges = "shields.io" in text or "badge.svg" in text
    return "tool" if has_badges or len(text.splitlines()) > 80 else "ops"


def images(text: str):
    text = re.sub(r"<!--.*?-->", lambda m: " " * len(m.group(0)), text, flags=re.DOTALL)  # a commented slot is no image
    for m in IMG.finditer(text):
        tag = m.group(0)
        if m.group(1) is not None:
            alt = re.search(r'alt="([^"]*)"', tag)
            yield m.start(), m.group(1), alt.group(1) if alt else ""
        else:
            yield m.start(), m.group(3), m.group(2)


def is_badge(src: str) -> bool:
    return "shields.io" in src or "badge.svg" in src or "/badge" in src or "scorecard" in src


def sitemap_diff(repo: Path, text: str):
    block = SITEMAP.search(text)
    if not block:
        return None
    body = re.sub(r"<!--.*?-->", "", block.group(1), flags=re.DOTALL)
    listed = {re.split(r"\s+[—-]\s+", line.strip())[0].rstrip("/") for line in body.splitlines()}
    listed = {e for e in listed if e and not e.startswith(("```", "<!--"))}
    present = {p.name for p in repo.iterdir() if p.name not in IGNORED_ENTRIES}
    expected = {name for name in present if not name.startswith(".")}
    return sorted(expected - listed), sorted(listed - present)


# A badge (an image inside a link) whose link is a workflow's YAML file rather than its runs page (B2)
YAML_LINK = re.compile(
    r"""<a\s[^>]*href=["']([^"']*\.github/workflows/[^"']+\.ya?ml)["'][^>]*>\s*<img"""
    r"""|\[!\[[^\]]*\]\([^)]*\)\]\(([^)]*\.github/workflows/[^)]+\.ya?ml)\)""",
    re.IGNORECASE,
)


def yaml_badge_links(header: str) -> list:
    """Links of the badges that point at a workflow file instead of its runs page."""
    text = re.sub(r"<!--.*?-->", "", header, flags=re.DOTALL)
    return [m.group(1) or m.group(2) for m in YAML_LINK.finditer(text)]


COFFEE_LINK = "buymeacoffee.com/"


def coffee_handle(repo):
    """The Buy Me a Coffee handle of .github/FUNDING.yml, or None."""
    funding = repo / ".github/FUNDING.yml"
    if not funding.exists():
        return None
    m = re.search(r"^buy_me_a_coffee:\s*([A-Za-z0-9_-]+)\s*$", funding.read_text(errors="replace"), re.MULTILINE)
    return m.group(1) if m else None


# The licence line: a link to the LICENSE (or COPYING) file, or a shields licence badge. Not any word or URL
# that contains "licen": a tagline about software licences or a repository slug is not the licence line.
LICENCE_LINE = re.compile(
    r"""href=["'](?:[^"']*/)?(?:LICEN[CS]E|COPYING)(?:\.\w+)?["']"""
    r"|\]\((?:[^)]*/)?(?:LICEN[CS]E|COPYING)(?:\.\w+)?\)"
    r"|(?i:img\.shields\.io/(?:badge/licen[cs]e|github/license/))"
)


def coffee(header, text, h2, handle, add):
    """H6: the coffee badge alone, centered, above the languages/licence line, and again in a last Support section."""
    link = COFFEE_LINK + handle
    blocks = re.findall(r'<p align="center">(?:(?!</p>).)*</p>', header, re.DOTALL)
    top = next((i for i, b in enumerate(blocks) if link in b), None)
    lic = next((i for i, b in enumerate(blocks) if LICENCE_LINE.search(b)), None)
    if top is None:
        add(ORANGE, "H6", f"no coffee badge (https://{link}) in the header")
    elif lic is None or top != lic - 1 or len(re.findall(r"<img", blocks[top])) != 1:
        add(ORANGE, "H6", "coffee badge: alone in a centered <p>, right above the languages and licence line")
    if "style=for-the-badge" in "".join(b for b in blocks if link in b) or re.search(
        r"buymeacoffee[^\n]*for-the-badge|for-the-badge[^\n]*buymeacoffee", text
    ):
        add(ORANGE, "H6", "coffee badge: flat, the same size as the other badges")
    if not h2 or not re.fullmatch(r"support|soutenir", h2[-1], re.IGNORECASE):
        add(ORANGE, "H6", "no `## Support` as the last section")
    else:
        last = text[text.rindex("## " + h2[-1]) :]
        if not re.search(r'<p align="center">\s*<a href="https://' + re.escape(link), last):
            add(ORANGE, "H6", "Support section: the coffee badge, centered")


DIAGRAMS = ("functional", "architecture")


def diagrams(repo, text, add, check_files):
    """D1/D3: the functional and the technical diagram, light and dark, with their versioned sources."""
    for name in DIAGRAMS:
        svg = f"docs/diagrams/{name}.svg"
        dark = f"docs/diagrams/{name}-dark.svg"
        # a private repository shows a PNG render of the light export, without <picture> (V6)
        if not ((svg in text and dark in text) or f"docs/diagrams/{name}.png" in text):
            add(ORANGE, "D1", f"no {name} diagram ({svg} with {dark} in a <picture>, or a PNG <img> if private)")
            continue
        if not check_files:
            continue
        missing = [
            f
            for f in (svg, dark, f"docs/diagrams/{name}.excalidraw", "docs/diagrams/gen.py")
            if not (repo / f).exists()
        ]
        if missing:
            add(ORANGE, "D3", f"{name} diagram: missing {', '.join(missing)} (exports and sources are versioned)")
        elif "svg-source:excalidraw" not in (repo / svg).read_text(errors="replace"):
            add(ORANGE, "D3", f"{svg} is not an Excalidraw export (no svg-source:excalidraw marker)")


def audit(repo: Path, stars: int | None, forced: str | None, check_files: bool = True):
    readme = readme_of(repo)
    if readme is None:
        return "none", [(RED, "R0", "no README")]
    text = readme.read_text(encoding="utf-8", errors="replace")
    prof = profile_of(repo, text, forced)
    findings = []
    lines = text.splitlines()
    first_h2 = next((i for i, line in enumerate(lines) if line.startswith("## ")), len(lines))
    header = "\n".join(lines[:first_h2])
    h2 = [line[3:].strip() for line in lines if line.startswith("## ")]
    french = len(re.findall(r"\b(le|la|les|des|est|pour)\b", text)) > len(re.findall(r"\b(the|and|is|for)\b", text))

    def add(level, rule, msg):
        findings.append((level, rule, msg))

    if len(text.strip()) < 40:
        add(ORANGE, "R1", "README is a stub: say where the work is (branch) or write it")
        return prof, findings

    if prof in PUBLIC:
        first = header.lstrip()
        if not re.match(r"(<p[^>]*>\s*)?(<picture>|<img|!\[)", first):
            add(RED if prof == "app" else ORANGE, "H1", "header does not start with the banner")
        top_srcs = [s for _, s, _ in images(header) if not is_badge(s)]
        if top_srcs and not re.search(r"docs/assets/banner(-dark)?\.(png|jpg|svg)", top_srcs[0]):
            add(ORANGE, "H1", f"banner path {top_srcs[0]!r}, expected docs/assets/banner.png")
        if check_files and top_srcs:
            sp = repo / "docs/assets/social-preview.png"
            if not sp.exists():
                add(ORANGE, "SP1", "no docs/assets/social-preview.png (the banner's twin for link previews)")
            else:
                head = sp.read_bytes()[:24]
                size = sp.stat().st_size
                dims = struct.unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" else None
                if dims != (1280, 640) or size >= 1_000_000:
                    add(ORANGE, "SP1", f"social preview must be a 1280x640 PNG under 1 MB (got {dims}, {size} bytes)")
        if not re.search(r'<h1 align="center">', header):
            add(ORANGE, "H2", "title is not a centered <h1>")
        if not re.search(r"<strong>|<b>|^\*\*[^*]+\*\*", header, re.MULTILINE):
            add(ORANGE, "H3", "no tagline in bold before the first section")
        if not LICENCE_LINE.search(header):
            add(RED, "H4", "license not shown in the header")
        if list(repo.glob("README.*.md")) and not re.search(r"English|Français|Deutsch|Español", header):
            add(ORANGE, "H4", "translations exist but no language line in the header")
        diagrams(repo, text, add, check_files)
        handle = coffee_handle(repo) if check_files else None
        if handle:
            coffee(header, text, h2, handle, add)
        if re.search(r"^\*\*Status", header, re.MULTILINE | re.IGNORECASE):
            add(ORANGE, "H5", "status as a bold paragraph, use a [!IMPORTANT]/[!WARNING] admonition")
        if not re.search(r"TL;DR", text):
            add(ORANGE, "H7", "no TL;DR after the header")
        if re.search(
            r"^\[?!\[[^\]]*\]\((https://img\.shields|https://github\.com/[^)]+badge\.svg)", header, re.MULTILINE
        ):
            add(ORANGE, "B1", "bare Markdown badges, one per line: use a centered row or the app table")
        unlinked = len(re.findall(r"^!\[[^\]]*\]\(https://img\.shields", header, re.MULTILINE))
        if unlinked:
            add(ORANGE, "B2", f"{unlinked} badge(s) without a link to their evidence")
        for target in yaml_badge_links(header):
            add(
                ORANGE,
                "B2",
                f"badge links to the workflow file {target!r}: link the runs page, actions/workflows/<file>",
            )
        if prof == "app" and "<table" not in header:
            add(ORANGE, "B1", "app profile: badges belong in the BUILD & SECURITY / STACK / PROJECT table")
        if not any(re.search(r"quick ?start|démarrage rapide|getting started|démarrer", h, re.IGNORECASE) for h in h2):
            add(RED, "S4", "no Quick start section")
        if not any(re.search(r"contribu", h, re.IGNORECASE) for h in h2):
            add(ORANGE, "S9", "no Contributing section")
        if not any(re.search(r"^licen[cs]e", h, re.IGNORECASE) for h in h2):
            add(ORANGE, "S10", "no License section")
    if "img.shields.io/github/actions/workflow/status" in text:
        add(ORANGE, "B3", "CI badge through shields; use the workflow's own badge.svg")
    if re.search(r"badge/License-", text) or (not french and re.search(r"badge/licence-", text)):
        add(ORANGE, "B4", "license badge label: lowercase `license` (French README: `licence`)")
    if re.search(r"badge/harness-Belayline(%20|_)\d", text):
        add(ORANGE, "B4", "Belayline badge pins a version that goes stale; drop the version")
    if "style=for-the-badge" in header and header.count("style=for-the-badge") > 2:
        add(ORANGE, "B5", "for-the-badge on a whole row; keep it for one call to action")
    for h in h2:
        if h.lower() in CANONICAL:
            continue
        for pattern, canon in SYNONYMS.items():
            if re.fullmatch(pattern, h, re.IGNORECASE):
                add(ORANGE, "S0", f"section {h!r}: canonical name is {canon!r}")
    for pos, src, alt in images(text):
        if is_badge(src):
            continue
        if not alt.strip() or alt.strip().lower() in {"screenshot", "image", "diagram", "banner"}:
            add(RED, "V1", f"image {src!r} has no descriptive alt text")
        if check_files and not re.match(r"https?://", src) and not (repo / src.split("#")[0]).exists():
            add(RED, "V1", f"image {src!r} not found in the repository")
        after = text[pos:].split("\n", 1)[1] if "\n" in text[pos:] else ""
        nxt = next((ln for ln in after.splitlines() if ln.strip() and not ln.strip().startswith(("</", "<source"))), "")
        if pos > len(header) and nxt.startswith(("#", "<img", "![", "<picture", "<p align")):
            add(ORANGE, "V2", f"image {src!r} is not followed by text carrying the same facts")
    progress(text, add)
    diff = sitemap_diff(repo, text)
    if diff is None:
        add(ORANGE, "M1", "no source map (readme:begin/end sitemap markers)")
    else:
        missing, gone = diff
        if missing:
            add(ORANGE, "M2", f"source map misses: {', '.join(missing)}")
        if gone:
            add(ORANGE, "M2", f"source map lists entries gone from the tree: {', '.join(gone)}")
    if "star-history.com" in text and stars is not None and stars < STAR_THRESHOLD:
        add(ORANGE, "C1", f"star history with {stars} stars (threshold {STAR_THRESHOLD}): remove it for now")
    for tr in repo.glob("README.*.md"):
        ages = [_commit_time(repo, p) for p in (readme, tr)]
        if None not in ages and ages[0] - ages[1] > 30 * 86400:
            add(ORANGE, "L1", f"{tr.name} is more than 30 days behind README.md")
    return prof, findings


def _text(value) -> str | None:
    return value.strip() if isinstance(value, str) else None


def _url(value: str) -> str:
    return value.rstrip("/").lower()


def seo(meta, declared):
    """G rules (repo-bootstrap §4b): GitHub's description, topics and website, and the repo-settings.json drift.
    Malformed values are findings (G0 for GitHub's answer, G4 for the declared file), never exceptions."""
    if not isinstance(meta, dict):
        return [(ORANGE, "G0", "GitHub answer is not a repository object: SEO not checked")]
    desc, topics = _text(meta.get("description") or ""), meta.get("topics") or []
    if desc is None or not isinstance(topics, list) or not all(isinstance(t, str) for t in topics):
        return [(ORANGE, "G0", "GitHub answer has an unexpected description or topics: SEO not checked")]
    out = []
    if not desc:
        out.append((RED if not meta.get("private") else ORANGE, "G1", "no repository description"))
    elif len(desc) > 350:
        out.append((ORANGE, "G1", f"description of {len(desc)} characters (350 max, keywords in the first 160)"))
    if meta.get("private"):
        if not topics:
            out.append((ORANGE, "G2", "no topics (the operator's own search)"))
    elif not 5 <= len(topics) <= 15:
        out.append((ORANGE, "G2", f"{len(topics)} topics, expected 5 to 15"))
    home = _text(meta.get("homepage") or "") or ""
    if home and _url(home.split("#")[0]) == _url(meta.get("html_url") or ""):
        out.append((ORANGE, "G3", "website is the repository itself: a product, docs or store page, or none"))
    if declared is None:
        return out
    if not isinstance(declared, dict) or not isinstance(declared.get("repository") or {}, dict):
        return out + [(RED, "G4", ".github/repo-settings.json is not an object with a `repository` object")]
    repo_fields = declared.get("repository") or {}
    want_desc, want_home, want_topics = (
        repo_fields.get("description"),
        repo_fields.get("homepage"),
        declared.get("topics"),
    )
    if want_desc is not None and _text(want_desc) != desc:
        out.append((RED, "G4", "description differs from .github/repo-settings.json (not applied?)"))
    if want_topics is not None:
        if not isinstance(want_topics, list) or not all(isinstance(t, str) for t in want_topics):
            out.append((RED, "G4", "topics of .github/repo-settings.json are not a list of strings"))
        elif set(want_topics) != set(topics):  # as repo-settings.py compares them
            out.append((RED, "G4", "topics differ from .github/repo-settings.json (not applied?)"))
    if want_home is not None and (_text(want_home) is None or _url(_text(want_home)) != _url(home)):
        out.append((RED, "G4", "website differs from .github/repo-settings.json (not applied?)"))
    return out


def seo_findings(repo: Path, meta) -> list:
    """G rules for one repository, reading its .github/repo-settings.json (a malformed file is a G4)."""
    settings = repo / ".github/repo-settings.json"
    declared = None
    if settings.exists():
        try:
            declared = json.loads(settings.read_text(encoding="utf-8"))
        except (ValueError, OSError) as err:
            return seo(meta, None) + [(RED, "G4", f".github/repo-settings.json unreadable: {err}")]
    return seo(meta, declared)


def private_images(text: str, private: bool):
    """V6: in a private repository, plain <img> on PNG/JPEG: the GitHub iOS app does not load a <picture>."""
    if not private:
        return []
    out = []
    stripped = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    for block in re.findall(r"<picture\b.*?</picture>", stripped, re.DOTALL | re.IGNORECASE):
        src = next((s for _, s, _ in images(block)), "?")
        out.append(
            (
                ORANGE,
                "V6",
                f"private repository, <picture> around {src!r} does not load in the GitHub iOS app: plain <img>",
            )
        )
    sources = [src for _, src, _ in images(text)]
    sources += [
        s.split()[0] for m in re.finditer(r'srcset="([^"]+)"', stripped) for s in m.group(1).split(",") if s.strip()
    ]
    for src in sources:
        path = re.split(r"[?#]", src)[0]
        host = re.match(r"https?://([^/]+)/", path)
        local = host is None
        github = host is not None and host.group(1).lower() in ("github.com", "raw.githubusercontent.com")
        if path.lower().endswith(".svg") and (local or github):
            what = "workflow badge" if "/actions/workflows/" in src else "SVG image"
            out.append(
                (
                    ORANGE,
                    "V6",
                    f"private repository, {what} {src!r} may not load in the GitHub iOS app: PNG, or a static shields badge",
                )
            )
    return out


HARNESS_BLOCK = re.compile(r"<!-- harness:begin progress -->(.*?)<!-- harness:end progress -->", re.DOTALL)
PROGRESS_COLUMN = re.compile(r"^(lots done|lots faits|lots terminés|done|fait|faits)$", re.IGNORECASE)
COUNT = re.compile(r"^\**(\d+)\s*(?:/|of|sur)\s*(\d+)\b", re.IGNORECASE)  # a note may follow: "1 of 26 (one dropped)"


def progress_rows(text: str):
    """(row label, state emoji, done, total) for each row of the progress tables: those with a count column."""
    column = None
    for line in re.sub(r"```.*?```", "", text, flags=re.DOTALL).splitlines():
        if not line.strip().startswith("|"):
            column = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if column is None:
            column = next((i for i, c in enumerate(cells) if PROGRESS_COLUMN.match(c)), -1)
            continue
        count = COUNT.match(cells[column]) if 0 <= column < len(cells) else None
        state = next((c[0] for c in cells if c[:1] in ("🟢", "⚪")), None)
        if count and state:
            label = next((c for c in cells if c and c[0] != state), "?")
            yield label, state, int(count.group(1)), int(count.group(2))


def progress(text: str, add):
    """P3: the state of a step never contradicts its own count."""
    block = HARNESS_BLOCK.search(text)
    generated = {row[0] for row in progress_rows(block.group(1))} if block else set()
    for label, state, done, total in progress_rows(text):
        if state == "⚪" and done > 0:
            why = f"⚪ with {done} of {total} done: a started step is in progress"
        elif state == "🟢" and done < total:
            why = f"🟢 with {done} of {total} done"
        else:
            continue
        fix = " (generated block: update the harness and regenerate, no hand edit)" if label in generated else ""
        add(ORANGE, "P3", f"progress row {label!r}: {why}{fix}")


def progress_drift(repo: Path):
    """P5: Belayline's own generator says whether the block matches the issues (needs GH_TOKEN and the network)."""
    script = repo / ".harness/scripts/readme-progress.py"
    if not script.is_file():
        return []
    try:
        code = subprocess.run(
            [sys.executable, str(script), "--check"],
            cwd=repo,
            env=clean_env(),
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        ).returncode
    except (OSError, subprocess.SubprocessError):
        code = 2
    if code == 0:
        return []
    if code == 1:
        return [(ORANGE, "P5", "progress block differs from the issues: run .harness/scripts/readme-progress.py")]
    return [(ORANGE, "P0", "progress block not compared with the issues (no token, network, or markers)")]


# Set by git for a hook (pre-commit from a worktree exports GIT_DIR, GIT_INDEX_FILE): they would override -C.
# `git rev-parse --local-env-vars` plus the hook-only ones; GIT_CONFIG_* stay (safe.directory, URL rewrites).
GIT_LOCATION_VARS = frozenset(
    {
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_IMPLICIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_COMMON_DIR",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_QUARANTINE_PATH",
        "GIT_GRAFT_FILE",
        "GIT_SHALLOW_FILE",
        "GIT_REPLACE_REF_BASE",
        "GIT_NO_REPLACE_OBJECTS",
        "GIT_PREFIX",
        "GIT_NAMESPACE",
        "GIT_INTERNAL_SUPER_PREFIX",
    }
)


def clean_env() -> dict:
    """The caller's environment without the variables that would point git at another repository."""
    return {k: v for k, v in os.environ.items() if k not in GIT_LOCATION_VARS}


def git(repo: Path, *args: str, check: bool = False, timeout: float | None = None) -> subprocess.CompletedProcess:
    """git -C repo in a clean environment; without check, a missing git answers like a failed command."""
    cmd = ["git", "-C", str(repo), *args]
    try:
        return subprocess.run(cmd, capture_output=True, text=True, env=clean_env(), check=check, timeout=timeout)
    except OSError:
        if check:
            raise
        return subprocess.CompletedProcess(cmd, 127, "", "")


def markdown_pages(repo: Path) -> list:
    """The repository's Markdown pages: tracked files when git answers, else a walk that skips hidden and vendored folders."""
    try:
        out = git(repo, "ls-files", "-z", "*.md", check=True, timeout=30).stdout
        pages = [repo / f for f in out.split("\0") if f]
    except (OSError, subprocess.SubprocessError):
        skip = {"node_modules", "vendor", "Pods", "build", "dist"}
        pages = [
            f
            for f in repo.rglob("*.md")
            if not any(part.startswith(".") or part in skip for part in f.relative_to(repo).parts[:-1])
        ]
    readme = readme_of(repo)
    pages = sorted({f for f in pages if f.is_file()} | ({readme} if readme else set()))
    return pages


def private_pages(repo: Path, private: bool):
    """V6 on every Markdown page: a sub-folder README or a doc shows in the iOS app like the root README."""
    if not private:
        return []
    root = readme_of(repo)
    out = []
    for page in markdown_pages(repo):
        where = "" if page == root else f"{page.relative_to(repo)}: "
        for level, rule, msg in private_images(page.read_text(encoding="utf-8", errors="replace"), True):
            out.append((level, rule, where + msg))
    return out


def github_slug(url: str) -> str | None:
    """owner/name of a GitHub remote: https, ssh, or the local git proxy of a cloud session (http://…@127.0.0.1:port/git/o/r)."""
    m = re.match(
        r"(?:https?://(?:[^@/]+@)?github\.com/|git@github\.com:|ssh://git@github\.com/)([^/]+/[^/]+?)(?:\.git)?/?$", url
    ) or re.match(r"https?://(?:[^@/]+@)?(?:127\.0\.0\.1|localhost)(?::\d+)?/git/([^/]+/[^/]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else None


def github_meta(repo: Path) -> dict | None:
    """The repository's GitHub fields through `gh api`, or None (no remote, no gh, no network)."""
    url = git(repo, "remote", "get-url", "origin").stdout.strip()
    slug = github_slug(url)
    if not slug:
        return None
    try:
        out = subprocess.run(["gh", "api", f"repos/{slug}"], capture_output=True, text=True, check=False, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    try:
        return json.loads(out.stdout)
    except ValueError:
        return None


def _commit_time(repo: Path, path: Path) -> int | None:
    out = git(repo, "log", "-1", "--format=%ct", "--", path.name).stdout.strip()
    return int(out) if out else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repos", nargs="+", type=Path)
    parser.add_argument("--stars", type=int)
    parser.add_argument("--profile", choices=["app", "tool", "lib", "ops"])
    parser.add_argument("--sitemap", action="store_true")
    parser.add_argument("--no-files", action="store_true", help="skip the local image existence check")
    parser.add_argument("--seo", action="store_true", help="G rules: description, topics, website through `gh api`")
    parser.add_argument(
        "--progress", action="store_true", help="P5: run the repository's own Belayline readme-progress.py --check"
    )
    args = parser.parse_args()

    if args.sitemap:
        repo = args.repos[0]
        readme = readme_of(repo)
        diff = sitemap_diff(repo, readme.read_text(encoding="utf-8")) if readme else None
        if diff is None:
            print("no source map markers")
            return 1
        print("missing from the map:", ", ".join(diff[0]) or "none")
        print("gone from the tree:  ", ", ".join(diff[1]) or "none")
        return 1 if any(diff) else 0

    results = [(repo.resolve(), *audit(repo, args.stars, args.profile, not args.no_files)) for repo in args.repos]
    if args.seo:
        for repo, _, findings in results:
            meta = github_meta(repo)
            if meta is None:
                findings.append((ORANGE, "G0", "GitHub fields not read (no remote, gh or network): SEO not checked"))
                continue
            findings += seo_findings(repo, meta)
            if isinstance(meta, dict):
                findings += private_pages(repo, bool(meta.get("private")))
    if args.progress:
        for repo, _, findings in results:
            findings += progress_drift(repo)
    if len(results) == 1:
        repo, prof, findings = results[0]
        print(f"{repo.name} (profile {prof}): {len(findings)} finding(s)")
        for level, rule, msg in findings:
            print(f"  {level} {rule:4} {msg}")
    else:
        groups = ["H", "B", "S", "V", "M", "D", "P", "G", "R", "C", "L"]
        print("| Repository | Profile | 🔴 | 🟠 | " + " | ".join(groups) + " |")
        print("|---|---|---|---|" + "---|" * len(groups))
        for repo, prof, findings in results:
            reds = sum(f[0] == RED for f in findings)
            per = [",".join(sorted({f[1] for f in findings if f[1].startswith(g)})) or "·" for g in groups]
            print(f"| {repo.name} | {prof} | {reds} | {len(findings) - reds} | " + " | ".join(per) + " |")
    return 1 if any(f[0] == RED for _, _, fs in results for f in fs) else 0


if __name__ == "__main__":
    sys.exit(main())
