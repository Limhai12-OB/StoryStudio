"""Strict v1 fixture contracts. Dependency edges are code, never commands in JSON."""
import re
from .storage import digest, identifier, load, path, require, stamp, write

GRAPH = {
    "geometry": (), "voice": (), "animation": ("geometry", "voice"),
    "shot_a": ("animation",), "shot_b": ("animation",),
    "mix": ("voice",), "subtitles": ("voice",),
    "assembly": ("shot_a", "shot_b", "mix", "subtitles"), "qa": ("assembly",)
}
PROJECT = dict(schema=1, project="StoryStudio", language="English", seconds=60,
               fps=30, resolution=[1080, 1920], engine="CYCLES_CPU", samples=1,
               budget=0, output_policy="synthetic-only",
               rights_policy="docs/ASSET_AND_LICENSING_POLICY.md")
STATES = {
    "PENDING": {"READY"}, "READY": {"RUNNING"},
    "RUNNING": {"FAILED", "REVIEW_REQUIRED", "COMPLETED"},
    "REVIEW_REQUIRED": {"APPROVED", "FAILED"}, "APPROVED": {"COMPLETED"},
    "COMPLETED": set(), "FAILED": {"READY"}
}


def fields(obj, keys, label):
    require(type(obj) is dict, f"{label}: object required")
    diff = set(keys.split() if isinstance(keys, str) else keys) ^ obj.keys()
    require(not diff, f"{label}: missing or unexpected fields {sorted(diff)}")


def version(obj):
    require(type(obj.get("schema")) is int and obj["schema"] == 1, "unsupported schema")


def positive(n):
    return type(n) is int and n > 0


def checksum(value):
    require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), "invalid SHA-256")


def initialize(root):
    root.mkdir(parents=True, exist_ok=False)
    for d in ("inputs", "objects", "approvals"):
        (root / d).mkdir()
    pins = {}
    for key in ("premise", "script", "voice", "model"):
        ref = f"inputs/{key}.json"
        sha = write(path(root, ref), {"fixture": key})
        pins[key] = dict(path=ref, sha256=sha)
    asset = dict(schema=1, id="model", type="geometry", version=1,
                 provenance="synthetic", rights="test-only", stages=["geometry"],
                 **pins.pop("model"))
    shots = [dict(id="shot_"+x, start=i*900, end=(i+1)*900,
                  camera="wide", asset="model") for i, x in enumerate("ab")]
    episode = dict(schema=1, id=root.name, revision=1, fps=30, variant="E",
                   lines=["line_a","line_b"], beats=[f"beat{i}" for i in range(1,7)],
                   assets=[asset], shots=shots, timing=1, caption="test",
                   required_approvals=["qa"], **pins)
    write(root/"project.json", PROJECT)
    write(root/"episode.json", episode)
    write(root/"state.json", dict(schema=1, episode=root.name, status="PENDING",
                                  stages={}, approval_ids=[], events=[]))


def validate_inputs(root):
    cfg, ep = [load(path(root, f"{k}.json")) for k in ("project","episode")]
    fields(cfg, PROJECT, "project")
    version(cfg)
    require(positive(cfg["samples"]) and cfg["samples"] <= 64, "samples outside 1..64")
    for k, v in PROJECT.items():
        if k != "samples":
            require(digest(cfg[k]) == digest(v), f"unauthorized project setting: {k}")
    fields(ep, "schema id revision fps variant lines beats assets shots timing caption "
           "required_approvals premise script voice", "episode")
    version(ep)
    require(ep["id"] == root.name and positive(ep["revision"]), "wrong episode ID or revision")
    require(positive(ep["fps"]) and ep["fps"] == cfg["fps"], "fps mismatch")
    require(ep["variant"] in list("ABCDEF") and positive(ep["timing"]), "variant or timing")
    require(type(ep["caption"]) is str and 0 < len(ep["caption"]) <= 256, "caption length")
    require(ep["required_approvals"] == ["qa"], "invalid approval gate")
    ids = set()
    for k in ("lines","beats"):
        require(type(ep[k]) is list and ep[k], f"{k}: nonempty list required")
        for x in ep[k]:
            require(identifier(x) not in ids, f"duplicate ID {x}")
            ids.add(x)
    require(len(ep["beats"]) == 6, "six beat IDs required")
    require(type(ep["assets"]) is list and len(ep["assets"]) == 1, "one fixture asset required")
    asset = ep["assets"][0]
    fields(asset, "schema id type version provenance rights stages path sha256", "asset")
    version(asset)
    require(positive(asset["version"]) and asset["type"] == "geometry"
            and asset["stages"] == ["geometry"], "asset version/type/dependencies")
    require(asset["rights"] == "test-only" and asset["provenance"] == "synthetic",
            "asset provenance or rights not cleared for fixture")
    require(identifier(asset["id"]) not in ids, "duplicate asset ID")
    ids.add(asset["id"])
    for k in ("premise","script","voice","model"):
        pin = asset if k == "model" else ep[k]
        if k != "model":
            fields(pin, "path sha256", k)
        p = path(root, pin["path"])
        require(pin["path"] == f"inputs/{k}.json", f"{k}: only local fixture pins allowed")
        checksum(pin["sha256"])
        require(p.is_file() and digest(p.read_bytes()) == pin["sha256"],
                f"{k}: missing input or SHA-256 mismatch")
        payload = load(p)
        require(type(payload) is dict and payload.get("fixture") == k,
                f"{k}: wrong fixture")
    require(type(ep["shots"]) is list and len(ep["shots"]) == 2, "two shot records required")
    cursor = 0
    for shot, expected in zip(ep["shots"], ("shot_a","shot_b")):
        fields(shot, "id start end camera asset", "shot")
        require(shot["id"] == expected and expected not in ids, "duplicate or invalid shot ID")
        require(shot["asset"] == asset["id"], "unknown asset reference")
        identifier(shot["camera"])
        require(type(shot["start"]) is int and positive(shot["end"])
                and shot["start"] == cursor < shot["end"], "invalid half-open shot boundary")
        cursor = shot["end"]
    require(cursor == cfg["fps"]*cfg["seconds"], "incomplete timeline")
    return cfg, ep
