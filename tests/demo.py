"""Exercise a fresh, temporary fixture and terminate only our own child worker."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from storystudio.contracts import initialize
from storystudio.storage import load, write
from storystudio.workflow import execute, read, plan, produce


def stop_after_promotion(p, value):
    produce(p, value)
    if value["stage"]["id"] == "shot_a":
        os._exit(73)


def demonstrate(root):
    initialize(root)
    jobs = plan(root,*read(root))
    initial = execute(root)
    unchanged = execute(root)
    assert len(unchanged["skipped"]) == len(jobs) and not unchanged["executed"]
    untouched = [p for p in (root/"objects").iterdir() if p.name.startswith(("geometry-","voice-","shot_b-"))]
    stamps = {p:p.stat().st_mtime_ns for p in untouched}
    episode = load(root/"episode.json")
    episode["shots"][0]["camera"] = "close"
    write(root/"episode.json",episode)
    changed = {n:j["reason"] for n,j in plan(root,*read(root)).items() if j["reason"]}
    assert set(changed) == {"shot_a","assembly","qa"}
    child = subprocess.run([sys.executable,"-m","tests.demo","child",str(root)])
    assert child.returncode == 73
    state = read(root)[2]
    assert state["stages"]["shot_a"]["status"]=="RUNNING"
    promoted = root/"objects"/("shot_a-"+state["stages"]["shot_a"]["attempts"][-1]["expected"]+".json")
    mtime = promoted.stat().st_mtime_ns
    resumed = execute(root,resume=True)
    assert resumed["recovered"]==["shot_a"] and resumed["executed"]==["assembly","qa"]
    assert promoted.stat().st_mtime_ns==mtime
    assert len(stamps)==3 and all(p.stat().st_mtime_ns==t for p,t in stamps.items())
    assert not any(j["reason"] for j in plan(root,*read(root)).values())
    return dict(initial=initial,unchanged=unchanged,changed=changed,worker_exit=73,
                preserved=[p.name for p in untouched],reused_after_interrupt=promoted.name,
                resumed=resumed,verified=True)


if __name__=="__main__":
    if sys.argv[1:2]==["child"]:
        execute(Path(sys.argv[2]),worker=stop_after_promotion)
    else:
        with tempfile.TemporaryDirectory() as temp:
            print(json.dumps(demonstrate(Path(temp).resolve()/"fixture"),indent=2))
