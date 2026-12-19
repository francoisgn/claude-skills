"""Sortie et empreinte communes des scripts Python (équivalent de scripts/lib/ui.sh).

`ok` vert, `warn` jaune, `ko` rouge (stderr), `info` ; couleurs coupées sans TTY ou avec NO_COLOR. Sortie en anglais.
`sha256(path)` : empreinte d'un fichier, lu par blocs. Aucune dépendance : bibliothèque standard.

Import depuis un script : sys.path.insert(0, <dossier scripts/lib>) puis `import ui`.
"""

from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path


def _color(stream) -> bool:
    return stream.isatty() and not os.environ.get("NO_COLOR")


def _tag(code: str, label: str, stream) -> str:
    return f"\033[{code}m{label}\033[0m" if _color(stream) else label


def ok(msg: str) -> None:
    print(_tag("32", "ok  ", sys.stdout) + "  " + msg, flush=True)


def warn(msg: str) -> None:
    print(_tag("33", "warn", sys.stdout) + " " + msg, flush=True)


def ko(msg: str, file=None) -> None:
    """Erreur sur stderr (ou `file`)."""
    file = file or sys.stderr
    print(_tag("31", "ko  ", file) + "  " + msg, file=file, flush=True)


def info(msg: str) -> None:
    print(_tag("34", "..", sys.stdout) + "   " + msg, flush=True)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()
