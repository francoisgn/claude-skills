#!/usr/bin/env python3
"""Copy the repo-bootstrap templates into a repository, with the project's values filled in.

Usage: bootstrap.py --target DIR --name NAME --owner OWNER --tagline T --promise P --kicker K
                    --item A --item B --item C --item D --command CMD --command-ok TEXT
                    --description TEXT --topic T (5 to 15 times) [--homepage URL]
                    [--accent #d97757] [--license Apache-2.0] [--branch main] [--status TEXT]
                    [--ai-review api|claude-code|subscription [--review-author LOGIN ...]] [--dry-run]

Never overwrites a file that exists (it is listed as "skip"). Writes nothing if an argument is wrong or a
placeholder stays unfilled. Values are HTML-escaped in .svg, .html and .md files (the README header is HTML). Standard library only.

Discoverability (SEO): the description, topics and website go to `.github/repo-settings.json`, which Belayline
applies at merge. An existing file is completed, never overwritten: a field already set (other than the
template's placeholder description) is kept.

AI review (opt-in, off without --ai-review): writes `.github/workflows/ai-review.yml`. `api`: a direct Messages API
call paid by API credit; `claude-code` / `subscription`: a caller of Belayline's reusable review. It names the secret
or variables to read, never a value: the owner stores the credential in the
repository's own settings. Only PRs from this repository by a listed author run it (default: the owner).
"""

import argparse
import html
import json
import pathlib
import re
import shutil
import sys

TEMPLATES = pathlib.Path(__file__).resolve().parents[1] / "templates"
# template path -> path in the target repository
DEST = {"labels.local.json": ".github/labels.local.json"}
PLACEHOLDER = re.compile(r"\{\{[A-Z0-9_]+\}\}")
SETTINGS = ".github/repo-settings.json"
TOPIC = re.compile(r"[a-z0-9][a-z0-9-]{0,49}")
OPTIONAL = TEMPLATES.parent / "optional"
AI_REVIEW = ".github/workflows/ai-review.yml"
# Belayline release whose reusable review is called, pinned by commit (bump both together)
BELAYLINE_REF = "v1.0.0"
BELAYLINE_SHA = "9bc8ff167995b7e5086df08fa1031bd514bb3bec"
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})(?:\[bot\])?")
MODEL = "claude-sonnet-5-5"
# --ai-review modes. `api` is the operator's choice: the Messages API, paid by API credit (Anthropic's promotional
# credit included, which covers the API, not Claude Code); the two others call Belayline's reusable Claude Code review.
SECRET_BLOCK = "    secrets:\n      {name}: ${{{{ secrets.{name} }}}}\n    with:\n      model: {model}\n"
CLAUDE_CODE_BLOCK = (
    "    secrets:\n      ANTHROPIC_API_KEY: ${{{{ secrets.ANTHROPIC_API_KEY }}}}\n"
    "    with:\n      model: {model}\n"
    "      anthropic_federation_rule_id: ${{{{ vars.ANTHROPIC_FEDERATION_RULE_ID }}}}\n"
    "      anthropic_organization_id: ${{{{ vars.ANTHROPIC_ORGANIZATION_ID }}}}\n"
)
AUTH = {
    "api": ("ai-review-api.yml", "", ""),
    "claude-code": (
        "ai-review.yml",
        (
            "the owner's API credit through Claude Code: keyless (variables ANTHROPIC_FEDERATION_RULE_ID and "
            "ANTHROPIC_ORGANIZATION_ID) or the secret ANTHROPIC_API_KEY; the credit must cover Claude Code"
        ),
        CLAUDE_CODE_BLOCK.format(model=MODEL),
    ),
    "subscription": (
        "ai-review.yml",
        "the owner's Claude subscription (secret CLAUDE_CODE_OAUTH_TOKEN, from `claude setup-token`)",
        SECRET_BLOCK.format(name="CLAUDE_CODE_OAUTH_TOKEN", model=MODEL),
    ),
}
DESCRIPTION_MAX = 350  # GitHub's limit; search results show about the first 160 characters


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--target", required=True)
    for name in ("name", "owner", "tagline", "promise", "kicker", "command", "command-ok"):
        p.add_argument(f"--{name}", required=True)
    p.add_argument("--item", action="append", default=[], help="exactly four: TL;DR, banner and preview lines")
    p.add_argument("--description", required=True, help="one sentence: what it does, for whom; keywords first")
    p.add_argument("--topic", action="append", default=[], help="5 to 15 GitHub topics, lowercase-hyphenated")
    p.add_argument("--homepage", default="", help="website, docs or store page (https://...)")
    p.add_argument("--accent", default="#d97757", help="mascot colour, #rrggbb")
    p.add_argument("--license", default="Apache-2.0")
    p.add_argument("--branch", default="main", help="integration branch, for the CI badge")
    p.add_argument("--status", default="Nothing released yet.")
    p.add_argument(
        "--coffee", default="", help="Buy Me a Coffee handle: FUNDING.yml and the README badge, top and bottom"
    )
    p.add_argument(
        "--ai-review",
        choices=sorted(AUTH),
        help="opt-in AI review: api (Messages API, API credit; the operator's choice), claude-code, subscription",
    )
    p.add_argument(
        "--review-author", action="append", default=[], help="login whose PRs get the review (default: owner)"
    )
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args(argv)


def values(a):
    if len(a.item) != 4:
        raise ValueError(f"--item: exactly 4 expected, got {len(a.item)}")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", a.accent):
        raise ValueError(f"--accent: #rrggbb expected, got {a.accent!r}")
    if not a.description.strip() or len(a.description) > DESCRIPTION_MAX or "\n" in a.description:
        raise ValueError(f"--description: one line, 1 to {DESCRIPTION_MAX} characters")
    topics = sorted(set(a.topic))
    bad = [x for x in topics if not TOPIC.fullmatch(x)]
    if bad or not 5 <= len(topics) <= 15:
        raise ValueError(f"--topic: 5 to 15 topics, lowercase letters, digits, hyphens (got {len(topics)}, bad {bad})")
    if a.homepage and not re.fullmatch(r"https://[^\s]+", a.homepage):
        raise ValueError("--homepage: an https:// URL expected")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.name) or not re.fullmatch(r"[A-Za-z0-9-]+", a.owner):
        raise ValueError("--name / --owner: a GitHub repository and owner name expected")
    v = {
        "NAME": a.name,
        "OWNER": a.owner,
        "TAGLINE": a.tagline,
        "PROMISE": a.promise,
        "KICKER": a.kicker,
        "COMMAND": a.command,
        "COMMAND_OK": a.command_ok,
        "ACCENT": a.accent,
        "LICENSE": a.license,
        "LICENSE_BADGE": a.license.replace("-", "--"),
        "BRANCH": a.branch,
        "STATUS": a.status,
    }
    v.update({f"ITEM{i + 1}": item for i, item in enumerate(a.item)})
    return v


def ai_review(a):
    """Text of the AI review workflow, or None when not asked for."""
    if not a.ai_review:
        if a.review_author:
            raise ValueError("--review-author: only with --ai-review")
        return None
    authors = sorted(set(a.review_author or [a.owner]))
    bad = [x for x in authors if not LOGIN.fullmatch(x)]
    if bad:
        raise ValueError(f"--review-author: GitHub logins expected (bad {bad})")
    template, label, block = AUTH[a.ai_review]
    text = (OPTIONAL / template).read_text()
    text = re.sub(r"^ *# \{\{AUTH_BLOCK\}\}.*\n", lambda _: block, text, flags=re.MULTILINE)
    for key, val in {
        "AUTH_LABEL": label,
        "AUTHORS_JSON": json.dumps(authors),
        "BELAYLINE_REF": BELAYLINE_REF,
        "BELAYLINE_SHA": BELAYLINE_SHA,
        "MODEL": MODEL,
    }.items():
        text = text.replace("{{" + key + "}}", val)
    left = PLACEHOLDER.findall(text)
    if left:
        raise ValueError(f"ai-review.yml: unfilled {sorted(set(left))}")
    return text


def fill(text, v, escape):
    out = text
    for key, val in v.items():
        out = out.replace("{{" + key + "}}", html.escape(val) if escape else val)
    return out


def settings(target, a):
    """Text of .github/repo-settings.json with description, homepage and topics, or None when nothing changes."""
    path = target / SETTINGS
    data = json.loads(path.read_text()) if path.exists() else {}
    repo = data.setdefault("repository", {})
    before = json.dumps(data, sort_keys=True)
    desc = repo.get("description") or ""
    if not desc.strip() or desc.lstrip().startswith("<"):  # missing, or the harness template's `<one sentence: ...>`
        repo["description"] = a.description
    if a.homepage and not repo.get("homepage"):
        repo["homepage"] = a.homepage
    if not data.get("topics"):
        data["topics"] = sorted(set(a.topic))
    if json.dumps(data, sort_keys=True) == before:
        return None
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


COFFEE_BADGE = (
    '<p align="center">\n'
    '  <a href="https://buymeacoffee.com/{h}"><img alt="Buy me a coffee" '
    'src="https://img.shields.io/badge/Buy%20me%20a%20coffee-%E2%98%95-FFDD00?logo=buymeacoffee&amp;logoColor=black"></a>\n'
    "</p>\n"
)


def coffee(handle):
    """Raw (unescaped) README blocks for the coffee badge (house style H6): top, and a last Support section."""
    if not handle:
        return {"COFFEE_TOP": "", "COFFEE_SECTION": ""}
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", handle):
        raise ValueError("--coffee: a Buy Me a Coffee handle expected")
    badge = COFFEE_BADGE.format(h=handle)
    section = "\n## Support\n\nIf this project helps you, a coffee keeps it maintained.\n\n" + badge
    return {"COFFEE_TOP": badge + "\n", "COFFEE_SECTION": section}


def plan(target, v, raw=None):
    """[(template, destination, filled text or None for a binary copy)], all checked before any write."""
    raw = raw or {}
    items = []
    for src in sorted(p for p in TEMPLATES.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        rel = src.relative_to(TEMPLATES).as_posix()
        dst = target / DEST.get(rel, rel)
        text = fill(src.read_text(), v, src.suffix in (".svg", ".html", ".md"))  # the README header is HTML
        for key, val in raw.items():
            text = text.replace("{{" + key + "}}", val)
        if src.suffix == ".md":
            text = text.rstrip("\n") + "\n"  # an empty optional block leaves no trailing blank line
        left = PLACEHOLDER.findall(text)
        if left:
            raise ValueError(f"{rel}: unfilled {sorted(set(left))}")
        items.append((src, dst, text))
    return items


def main(argv=None):
    try:
        a = parse(argv if argv is not None else sys.argv[1:])
        target = pathlib.Path(a.target)
        if not target.is_dir():
            raise ValueError(f"--target: not a directory: {target}")
        items = plan(target, values(a), coffee(a.coffee))
        if a.coffee:
            items.append((OPTIONAL / "FUNDING.yml", target / ".github/FUNDING.yml", f"buy_me_a_coffee: {a.coffee}\n"))
        review = ai_review(a)
        if review is not None:
            items.append((OPTIONAL / "ai-review.yml", target / AI_REVIEW, review))
    except SystemExit as e:
        return e.code or 2
    except ValueError as e:
        print(f"ko: {e}", file=sys.stderr)
        return 2
    seo = settings(target, a)
    rel = SETTINGS
    if seo is None:
        print(f"skip  {rel} (description, homepage and topics already set)")
    else:
        print(f"{'would update' if a.dry_run else 'update'}  {rel} (description, homepage, topics)")
        if not a.dry_run:
            (target / rel).parent.mkdir(parents=True, exist_ok=True)
            (target / rel).write_text(seo)
    for src, dst, text in items:
        rel = dst.relative_to(target)
        if dst.exists():
            print(f"skip  {rel} (exists)")
            continue
        print(f"{'would write' if a.dry_run else 'write'}  {rel}")
        if a.dry_run:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text)
        shutil.copymode(src, dst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
