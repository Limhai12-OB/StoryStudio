"""Metadata only. Parse the pinned file's JSON-quoted YAML scalar subset."""
import json
import re
from .storage import ROOT, digest, require

SOURCE=ROOT/".agents/skills/in-this-town/SKILL.md"
PIN="4d0a5b79bed43a69bd195fe248445dc4c5a4e8796c7a0d7c8fea318aedafa36b"


def discover(source=SOURCE):
    raw=source.read_bytes()
    require(digest(raw)==PIN, "protected skill digest mismatch")
    marker, header, body=raw.decode().lstrip("\n").split("---\n",2)
    data={}
    for line in header.splitlines():
        key, value=line.split(": ",1)
        data[key]=json.loads(value)
    require(not marker and data["name"]=="in-this-town" and data["description"].strip(),
            "unexpected skill metadata")
    variants=re.findall(r"^- \*\*([A-F])\.",body,re.M)
    require(variants==list("ABCDEF") and re.search("±60 dtk .*185–210.*6 beat",body),
            "unexpected narrative guidance")
    return dict(name=data["name"],description_present=True,leading_lf=raw.startswith(b"\n"),
                sha256=PIN,variants=variants,seconds=60,words=[185,210],beats=6,
                native_activation="NOT EXECUTED")
