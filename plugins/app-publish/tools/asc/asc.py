"""Client de l'API App Store Connect commun aux skills app-publish (porté du script de release de l'app de référence,
scripts/release/asc-release.py, rendu indépendant de l'app).

Aucune dépendance : bibliothèque standard Python + `openssl` (signature ES256 du jeton JWT).

Identifiants, depuis l'environnement uniquement : ASC_KEY_ID, ASC_ISSUER_ID, et la clé .p8 en contenu (ASC_KEY_P8,
secrets CI) ou en chemin (ASC_KEY_PATH ; sur le Mac, ~/.appstoreconnect/private_keys/AuthKey_<ASC_KEY_ID>.p8 à
défaut). Rien de secret n'est jamais affiché ; les messages sont en anglais.

Config d'app : un fichier JSON par app dans ~/.config/app-publish/apps/<clé>.json (ou $APP_PUBLISH_APPS), hors du
plugin ; modèle dans ../../examples/app.example.json.
"""

from __future__ import annotations

import base64
import http.client
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui

API = "https://api.appstoreconnect.apple.com"
APPS_DIR = Path(os.environ.get("APP_PUBLISH_APPS") or "~/.config/app-publish/apps").expanduser()

# États d'une version App Store (anciens noms appStoreState et nouveaux appVersionState).
LIVE = {"READY_FOR_SALE", "READY_FOR_DISTRIBUTION"}
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED", "INVALID_BINARY"}
OPEN_SUBMISSION = {"READY_FOR_REVIEW", "UNRESOLVED_ISSUES"}

ok, info, ko = ui.ok, ui.info, ui.ko


def warn(msg: str) -> None:
    ui.warn(msg)
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::warning::{msg}", flush=True)


class Fail(Exception):
    """Erreur bloquante : message affiché tel quel, code de sortie 1."""


# --------------------------------------------------------------------------- app config


def load_app(key: str) -> dict:
    """Config d'app par clé (nom du fichier sans .json) ou par chemin."""
    path = Path(key) if key.endswith(".json") else APPS_DIR / f"{key}.json"
    if not path.is_file():
        known = ", ".join(sorted(p.stem for p in APPS_DIR.glob("*.json") if not p.stem.startswith("_")))
        raise Fail(f"no app config {path} (known: {known or 'none'})")
    cfg = json.loads(path.read_text(encoding="utf-8"))
    for field in ("name", "bundle_id", "team_id"):
        if not cfg.get(field):
            raise Fail(f"{path.name}: missing '{field}'")
    return cfg


# --------------------------------------------------------------------------- JWT (ES256 via openssl)


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _der_to_raw(der: bytes) -> bytes:
    """Signature ECDSA DER (SEQUENCE { INTEGER r, INTEGER s }) -> r || s sur 32 octets chacun (JWS)."""
    if der[0] != 0x30:
        raise Fail("unexpected ECDSA signature format")
    i = 2 if der[1] < 0x80 else 2 + (der[1] & 0x7F)
    parts = []
    for _ in range(2):
        if der[i] != 0x02:
            raise Fail("unexpected ECDSA signature format")
        n = der[i + 1]
        parts.append(der[i + 2 : i + 2 + n].lstrip(b"\x00").rjust(32, b"\x00"))
        i += 2 + n
    return parts[0] + parts[1]


class Token:
    """Jeton JWT App Store Connect (20 min max), régénéré avant expiration pendant les longues attentes."""

    def __init__(self, key_id: str, issuer: str, key_pem: str):
        self.key_id, self.issuer = key_id, issuer
        fd, self.key_path = tempfile.mkstemp(prefix="asc-", suffix=".p8")
        with os.fdopen(fd, "w") as f:
            f.write(key_pem.strip() + "\n")
        os.chmod(self.key_path, 0o600)
        self._value, self._exp = "", 0.0

    def close(self) -> None:
        try:
            os.unlink(self.key_path)
        except OSError:
            pass

    def value(self) -> str:
        now = time.time()
        if now < self._exp - 120:
            return self._value
        header = _b64url(json.dumps({"alg": "ES256", "kid": self.key_id, "typ": "JWT"}).encode())
        payload = _b64url(
            json.dumps(
                {"iss": self.issuer, "iat": int(now), "exp": int(now) + 1200, "aud": "appstoreconnect-v1"}
            ).encode()
        )
        signing_input = f"{header}.{payload}".encode()
        proc = subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", self.key_path],
            input=signing_input,
            capture_output=True,
            check=False,
            timeout=30,
        )
        if proc.returncode != 0:
            raise Fail("cannot sign the JWT with the .p8 key: " + proc.stderr.decode(errors="replace").strip())
        self._value = f"{header}.{payload}.{_b64url(_der_to_raw(proc.stdout))}"
        self._exp = now + 1200
        return self._value


def key_file_risks(key: Path) -> list[str]:
    """Clé .p8 mal rangée : dans un dépôt git (n'importe lequel), ou lisible par d'autres comptes du poste."""
    risks = []
    if key.stat().st_mode & 0o077:
        risks.append("readable by other accounts of this machine: chmod 600")
    # Sans les variables GIT_* d'un hook, qui désigneraient un autre dépôt. Git règle seul casse et liens.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    cmd = ["git", "-C", str(key.resolve().parent), "rev-parse", "--is-inside-work-tree"]
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=30, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return risks
    if done.stdout.strip() == "true":
        risks.append("inside a git repository: move it out, one `git add` publishes it")
    return risks


def token_from_env() -> Token:
    """Jeton depuis ASC_KEY_ID, ASC_ISSUER_ID et la clé (contenu ASC_KEY_P8, ASC_KEY_PATH ou chemin par défaut)."""
    key_id = os.environ.get("ASC_KEY_ID", "")
    pem = os.environ.get("ASC_KEY_P8", "")
    if not pem:
        # ASC_KEY_PATH d'abord, puis l'emplacement par défaut d'Apple ; le chemin (qui contient le Key ID) n'est
        # jamais affiché.
        candidates = [os.environ.get("ASC_KEY_PATH", "")]
        if key_id:
            candidates.append(f"~/.appstoreconnect/private_keys/AuthKey_{key_id}.p8")
        for i, path in enumerate(c for c in candidates if c):
            key = Path(path).expanduser()
            if key.is_file():
                if i and os.environ.get("ASC_KEY_PATH"):
                    warn("ASC_KEY_PATH does not point to a file: using ~/.appstoreconnect/private_keys instead")
                for risk in key_file_risks(key):
                    warn(f"the .p8 key file is {risk}")
                pem = key.read_text(encoding="utf-8")
                break
    missing = [k for k in ("ASC_KEY_ID", "ASC_ISSUER_ID") if not os.environ.get(k)]
    if not pem:
        missing.append("ASC_KEY_P8 or ASC_KEY_PATH")
    if missing:
        raise Fail(f"missing environment variables: {', '.join(missing)}")
    return Token(key_id, os.environ["ASC_ISSUER_ID"], pem)


# --------------------------------------------------------------------------- API


class Asc:
    def __init__(self, token: Token, dry_run: bool):
        self.token, self.dry_run = token, dry_run

    def request(self, method: str, path: str, body: dict | None = None, params: dict | None = None) -> dict:
        # Chemin de l'API (« /v1/… ») ou URL absolue de l'API (lien `next`) : le jeton ne part jamais ailleurs.
        if path.startswith(API + "/"):
            url = path
        elif path.startswith("/") and not path.startswith("//"):
            url = API + path
        else:
            raise Fail(f"refusing to send the API token outside {API}: {path}")
        if params:
            url += "?" + urllib.parse.urlencode(params)
        if self.dry_run and method != "GET":
            info(f"[dry-run] {method} {path}")
            return {"data": {"id": "dry-run", "attributes": {}}}
        data = json.dumps(body).encode() if body is not None else None
        for attempt in range(4):
            req = urllib.request.Request(
                url,
                data=data,
                method=method,
                headers={"Authorization": f"Bearer {self.token.value()}", "Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    raw = resp.read()
                    return json.loads(raw) if raw else {}
            except urllib.error.HTTPError as e:
                text = e.read().decode(errors="replace")
                # Reprise d'un GET sur erreur passagère ; jamais de renvoi d'une écriture qui a pu passer (sauf 429).
                if e.code in (429, 500, 502, 503, 504) and attempt < 3 and (method == "GET" or e.code == 429):
                    time.sleep(10 * (attempt + 1))
                    continue
                raise Fail(f"{method} {path} -> HTTP {e.code}\n{_errors(text)}") from None
            except urllib.error.URLError as e:
                if attempt < 3 and method == "GET":
                    time.sleep(10 * (attempt + 1))
                    continue
                raise Fail(f"{method} {path} -> {e.reason}") from None
        raise Fail(f"{method} {path} -> gave up after retries")

    def get_all(self, path: str, params: dict | None = None, max_pages: int = 5) -> list[dict]:
        out, page = [], self.request("GET", path, params=params)
        for _ in range(max_pages):
            out += page.get("data", [])
            nxt = page.get("links", {}).get("next")
            if not nxt:
                break
            page = self.request("GET", nxt)
        return out


def app_id(asc: Asc, bundle_id: str) -> str:
    apps = asc.get_all("/v1/apps", {"filter[bundleId]": bundle_id})
    if not apps:
        raise Fail(f"no app with bundle ID {bundle_id} in App Store Connect (or the API key cannot see it)")
    return apps[0]["id"]


def version_state(v: dict) -> str:
    a = v["attributes"]
    return a.get("appVersionState") or a.get("appStoreState") or ""


def upload_parts(data: bytes, operations: list[dict], timeout: float = 300) -> None:
    """Envoie un fichier selon les `uploadOperations` d'Apple (morceaux sans jeton), avec reprises."""
    for op in operations:
        chunk = data[op["offset"] : op["offset"] + op["length"]]
        headers = {h["name"]: h["value"] for h in op.get("requestHeaders") or []}
        for attempt in range(4):
            req = urllib.request.Request(op["url"], data=chunk, method=op.get("method", "PUT"), headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=timeout):
                    break
            except urllib.error.HTTPError as e:
                if (e.code < 500 and e.code != 429) or attempt == 3:
                    raise Fail(f"upload failed at offset {op['offset']}: HTTP {e.code}") from None
            except (OSError, http.client.HTTPException) as e:
                if attempt == 3:
                    raise Fail(f"upload failed at offset {op['offset']}: {e!r}") from None
            time.sleep(5 * (attempt + 1))


def wait_states(
    read_state, ids: list[str], ready: set[str], failed: set[str], timeout: float, interval: float = 5
) -> None:
    """Attend que chaque ressource de `ids` atteigne un état de `ready` ; `read_state(id)` rend (état, détail)."""
    pending, end = list(ids), time.time() + timeout
    while pending:
        for rid in list(pending):
            state, detail = read_state(rid)
            if state in ready:
                pending.remove(rid)
            elif state in failed:
                raise Fail(f"{rid}: rejected by App Store Connect ({state}): {detail}")
        if not pending:
            return
        if time.time() > end:
            raise Fail(f"still processing after {timeout / 60:.0f} min: {', '.join(pending)}")
        time.sleep(interval)


def wait_xcode_cloud_build(
    asc: Asc, app: str, sha: str, workflow: str | None, timeout: float, interval: float, dry_run: bool
) -> dict | None:
    """Build Xcode Cloud du commit `sha` (d'un workflow donné, facultatif), attendu jusqu'au traitement VALID."""
    products = asc.get_all("/v1/ciProducts", {"filter[app]": app})
    if not products:
        raise Fail("no Xcode Cloud product for this app: set up Xcode Cloud first")
    product_id = products[0]["id"]
    workflow_ids = None
    if workflow:
        wfs = asc.get_all(f"/v1/ciProducts/{product_id}/workflows")
        workflow_ids = {w["id"] for w in wfs if w["attributes"].get("name") == workflow}
        if not workflow_ids:
            names = ", ".join(sorted(w["attributes"].get("name", "") for w in wfs))
            raise Fail(f"no Xcode Cloud workflow named '{workflow}' (found: {names})")
    deadline = time.time() + timeout
    first_seen_limit = time.time() + min(timeout, 20 * 60)
    while True:
        params = {"limit": 200, "include": "workflow"}
        runs = [
            r
            for r in asc.get_all(f"/v1/ciProducts/{product_id}/buildRuns", params, max_pages=2)
            if (r["attributes"].get("sourceCommit") or {}).get("commitSha") == sha
            and not r["attributes"].get("isPullRequestBuild")
            and (
                workflow_ids is None
                or ((r.get("relationships") or {}).get("workflow", {}).get("data") or {}).get("id") in workflow_ids
            )
        ]
        runs.sort(key=lambda r: r["attributes"].get("number") or 0)
        run = runs[-1] if runs else None
        if run or dry_run:
            break
        if time.time() > first_seen_limit:
            raise Fail(
                f"no Xcode Cloud build for commit {sha[:12]} after {min(timeout, 1200) / 60:.0f} min: "
                "is the workflow's start condition set on that branch?"
            )
        info("waiting for Xcode Cloud to start the build...")
        time.sleep(interval)
    if run is None:
        warn(f"[dry-run] no Xcode Cloud build for commit {sha[:12]} yet")
        return None
    number = run["attributes"].get("number")
    ok(f"Xcode Cloud build #{number} for {sha[:12]}")
    while True:
        a = asc.request("GET", f"/v1/ciBuildRuns/{run['id']}")["data"]["attributes"]
        if a.get("executionProgress") == "COMPLETE":
            if a.get("completionStatus") != "SUCCEEDED":
                raise Fail(f"Xcode Cloud build #{number} ended with {a.get('completionStatus')}")
            break
        if dry_run:
            info(f"[dry-run] build #{number} still {a.get('executionProgress')}")
            return None
        if time.time() > deadline:
            raise Fail(f"timeout waiting for Xcode Cloud build #{number}")
        info(f"Xcode Cloud build #{number}: {a.get('executionProgress')}...")
        time.sleep(interval)
    ok(f"Xcode Cloud build #{number} succeeded")
    while True:
        builds = asc.get_all(f"/v1/ciBuildRuns/{run['id']}/builds")
        states = {b["attributes"].get("processingState") for b in builds}
        valid = [b for b in builds if b["attributes"].get("processingState") == "VALID"]
        if valid:
            ok(f"build {valid[0]['attributes'].get('version')} is VALID")
            return valid[0]
        if states & {"FAILED", "INVALID"}:
            raise Fail("Apple rejected the build during processing (FAILED/INVALID): check App Store Connect's e-mail")
        if dry_run:
            info(f"[dry-run] build processing state: {states or 'not uploaded yet'}")
            return None
        if time.time() > deadline:
            raise Fail("timeout waiting for Apple to process the build")
        info(f"Apple processing: {', '.join(sorted(s for s in states if s)) or 'upload in progress'}...")
        time.sleep(interval)


def _errors(text: str) -> str:
    """Erreurs JSON:API lisibles."""
    try:
        errs = json.loads(text).get("errors", [])
    except ValueError:
        return text[:2000]
    lines = []
    for e in errs:
        lines.append(f"  - {e.get('title', '')}: {e.get('detail', '')}")
        for sub in (e.get("meta", {}) or {}).get("associatedErrors", {}).values():
            for s in sub:
                lines.append(f"      - {s.get('detail') or s.get('title')}")
    return "\n".join(lines) or text[:2000]


def run_main(main) -> None:
    """Lance `main()` ; un Fail est affiché en rouge, code de sortie 1."""
    try:
        sys.exit(main())
    except Fail as err:
        ko(str(err))
        if os.environ.get("GITHUB_ACTIONS"):
            print("::error::" + str(err).splitlines()[0], flush=True)
        sys.exit(1)
