"""Constrain writes to named workspaces below the ignored outputs directory."""
import fcntl
import hashlib
import json
import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "outputs" / "studio"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", value),
            f"invalid identifier: {value!r}")
    return value


def path(root, relative):
    require(isinstance(relative, str) and relative and all(
        re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", part)
        for part in relative.split("/")), f"unsafe relative path: {relative!r}")
    p = root / relative
    require(p.is_absolute() and p.resolve() == p, f"symlink or noncanonical path: {relative}")
    return p


def workspace(name):
    return path(BASE, identifier(name))


def now():
    return datetime.now(timezone.utc).isoformat()


def stamp(value):
    require(isinstance(value, str), "timestamp must be ISO UTC")
    parsed = datetime.fromisoformat(value)
    require(parsed.tzinfo == timezone.utc, "UTC timestamp required")
    return parsed


def encode(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       separators=(",", ":")) + "\n").encode()


def digest(data):
    return hashlib.sha256(data if isinstance(data, bytes) else encode(data)).hexdigest()


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def load(p):
    require(p.is_file(), f"missing file: {p.name}")
    data = json.loads(p.read_text(encoding="utf8"), object_pairs_hook=unique)
    encode(data)  # reject non-finite numbers accepted by the default decoder
    return data


def space(root, needed):
    require(shutil.disk_usage(root).free >= needed + 16 * 1024**2,
            "insufficient free space including safety reserve")


@contextmanager
def exclusive(root):
    # A descriptor lock survives stale marker files but not process exit.
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("workspace already active") from None
        yield
    finally:
        os.close(fd)


def write(p, value, *, fresh=False):
    raw = encode(value)
    space(p.parent, len(raw))
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as tmp:
        temp = Path(tmp.name)
        try:
            tmp.write(raw)
            tmp.flush()
            os.fsync(tmp.fileno())
            require(temp.read_bytes() == raw and encode(load(temp)) == raw,
                    "temporary JSON failed validation")
            if fresh:
                os.link(temp, p)
            else:
                os.replace(temp, p)
        finally:
            temp.unlink(missing_ok=True)
    return digest(p.read_bytes())
