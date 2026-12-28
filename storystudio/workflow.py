"""Single-writer execution of deterministic planning artifacts."""
import platform
from .contracts import GRAPH, STATES, fields, positive, version, checksum, validate_inputs
from .storage import digest, encode, exclusive, identifier, load, now, path, require, stamp, write

TOOLS = {"python": platform.python_version()}
DONE = {"COMPLETED", "REVIEW_REQUIRED", "APPROVED"}


def transition(record, target):
    require(target in STATES[record["status"]], f"illegal transition to {target}")
    record["status"] = target


def signature(name, cfg, ep, dependencies):
    local = {
        "geometry": ep["assets"], "voice": [ep["voice"], ep["script"], ep["timing"]],
        "animation": [ep["premise"], ep["variant"], ep["beats"], ep["lines"]],
        "shot_a": ep["shots"][0], "shot_b": ep["shots"][1],
        "subtitles": ep["caption"], "qa": ep["revision"]
    }
    config = {k:v for k,v in cfg.items() if k != "samples" or name.startswith("shot_")}
    inputs = {"local": digest(local.get(name)), **dependencies}
    return dict(schema=1, id=name, version=1, inputs=inputs, config=digest(config), tools=TOOLS)


def check_record(name, r):
    fields(r, "schema id version inputs config tools status output sha256 attempts "
           "started ended validation failure retries checkpoint approval", name)
    version(r)
    require(r["id"] == name and positive(r["version"]) and r["version"] == 1, "stage version or ID")
    require(r["status"] in DONE | {"RUNNING","FAILED"}, f"{name}: invalid saved state")
    fields(r["inputs"], ("local", *GRAPH[name]), name+" dependencies")
    fields(r["tools"], "python", "tools")
    require(type(r["tools"]["python"]) is str, "tool version required")
    for h in [r["config"], *r["inputs"].values()]:
        checksum(h)
    require(type(r["attempts"]) is list and r["attempts"], "missing attempts")
    require(type(r["retries"]) is int and 0 <= r["retries"] <= 1, "invalid retry count")
    latest = r["attempts"][-1]
    require(isinstance(latest, dict) and latest.get("retry") == r["retries"],
            "attempt retry mismatch")
    previous = None
    for attempt in r["attempts"]:
        require(type(attempt) is dict and (attempt is r["attempts"][-1] or attempt.get("ended") is not None), "unfinished prior attempt")
        fields(attempt, "started ended error expected retry", "attempt")
        checksum(attempt["expected"])
        require(type(attempt["retry"]) is int and attempt["retry"] in (0,1), "invalid attempt retry")
        start = stamp(attempt["started"])
        if previous is not None:
            require(start >= stamp(previous["ended"]), f"{name}: overlapping attempts")
        if attempt["retry"]:
            require(previous and previous["retry"] == 0 and previous["error"]
                    and previous["expected"] == attempt["expected"],
                    f"{name}: retry needs a previous failed attempt for the same output")
        previous = attempt
        if attempt["ended"] is not None:
            require(stamp(attempt["ended"]) >= start, "attempt timestamps reversed")
        require(isinstance(attempt["error"], str), "attempt error must be text")
    require(r["started"] == r["attempts"][-1]["started"] and
            r["ended"] == r["attempts"][-1]["ended"], "stage timestamps mismatch")
    require((r["ended"] is None) == (r["status"] == "RUNNING"), "incomplete attempt")
    require(type(r["failure"]) is str and type(r["validation"]) is bool, "invalid result")
    require(r["validation"] == (r["status"] in DONE), "validation/status mismatch")
    require((r["status"]=="FAILED")==bool(r["failure"]), "failure/status mismatch")
    # A rejection is a review outcome after successful execution.
    rejected = r["failure"] == "rejected"
    if rejected:
        require(name == "qa", f"{name}: only QA can be rejected")
    if r["status"] == "FAILED" and not rejected:
        require(r["failure"].strip() and latest["error"] == r["failure"],
                f"{name}: latest attempt error must match technical failure")
    else:
        require(latest["error"] == "",
                f"{name}: unexpected latest attempt error for {r['status']}")
    if r["validation"]:
        require(r["attempts"][-1]["expected"] == r["sha256"], "attempt output mismatch")
        checksum(r["sha256"])
        require(r["output"] == f"objects/{name}-{r['sha256']}.json"
                and r["checkpoint"] == r["sha256"], "invalid output checkpoint")
    else:
        require(all(r[k] is None for k in ("output","sha256","checkpoint")), "unexpected output")


def approvals(root, state):
    previous = None
    records = {}
    ids = state["approval_ids"]
    require(type(ids) is list, "invalid approval index")
    for key in ids:
        checksum(key)
        record = load(path(root, f"approvals/{key}.json"))
        fields(record, "schema id scope decision revision content owner timestamp conditions supersedes",
               "approval")
        version(record)
        require(record["id"] == key == digest({k:v for k,v in record.items() if k!="id"}),
                "approval content changed")
        require(key not in records and record["supersedes"] == previous, "broken approval chain")
        require(record["scope"] == "qa" and record["decision"] in ("approve","reject")
                and positive(record["revision"]), "invalid approval")
        identifier(record["owner"])
        stamp(record["timestamp"])
        checksum(record["content"])
        require(type(record["conditions"]) is str and record["conditions"].strip(),
                "conditions or rejection reason required")
        records[key] = record
        previous = key
    return records


def read(root):
    cfg, ep = validate_inputs(root)
    state = load(path(root,"state.json"))
    validate_state(root, ep, state)
    return cfg, ep, state


def validate_state(root, ep, state):
    fields(state,"schema episode status stages approval_ids events","state")
    version(state)
    require(state["episode"] == ep["id"] and state["status"] in STATES, "bad lifecycle")
    require(isinstance(state["events"],list), "invalid event history")
    stages = state["stages"]
    require(type(stages) is dict and stages.keys() <= GRAPH.keys(), "unknown stage")
    records = approvals(root, state)
    require({p.stem for p in path(root,"approvals").glob("*.json")} == set(records),
            "unindexed approval history: reconcile before proceeding")
    active = 0
    for name,r in stages.items():
        check_record(name,r)
        active += r["status"] == "RUNNING"
        require(name=="qa" or r["status"] not in ("APPROVED","REVIEW_REQUIRED"),
                "unexpected review state on automatic stage")
        require(all(d in stages for d in GRAPH[name]), "missing dependency record")
        last = records[state["approval_ids"][-1]] if records else None
        if (name == "qa" and last and last["decision"] == "reject"
                and last["content"] == r["attempts"][-1]["expected"]):
            require(r["failure"] == "rejected", "QA execution contradicts owner rejection")
        if r["failure"] == "rejected":
            require(last and last["decision"] == "reject"
                    and last["content"] == r["attempts"][-1]["expected"]
                    and digest(last["revision"]) == r["inputs"]["local"]
                    and stamp(last["timestamp"]) >= stamp(r["ended"]),
                    f"{name}: rejection requires the matching latest owner decision")
        if r["approval"] is not None:
            checksum(r["approval"])
            decision = records.get(r["approval"])
            require(name=="qa" and decision and r["approval"]==state["approval_ids"][-1],
                    "invalid approval reference")
            require(decision["decision"]=="approve" and decision["content"]==r["sha256"]
                    and digest(decision["revision"])==r["inputs"]["local"]
                    and stamp(decision["timestamp"]) >= stamp(r["ended"]), "approval mismatch")
        require((name=="qa" and r["status"] in ("APPROVED","COMPLETED")) ==
                (r["approval"] is not None), "approval required or unexpected")
    if state["status"]=="FAILED":
        require(any(r["status"]=="FAILED" for r in stages.values()), "no failed attempt")
    require(active <= 1, "multiple running stages")
    require(bool(active) == (state["status"] == "RUNNING"), "inconsistent running state")
    if state["status"] in DONE:
        require("qa" in stages and stages["qa"]["status"] == state["status"]
                and all(r["status"]=="COMPLETED" for n,r in stages.items() if n!="qa"),
                "inconsistent episode state")
    for item in state["events"]:
        require(type(item) is list and len(item)==2 and type(item[1]) is str, "bad event")
        stamp(item[0])


def payload(name, cfg, ep):
    """Concrete planning data only. No stage implies real creative production."""
    if name.startswith("shot_"):
        shot = next(s for s in ep["shots"] if s["id"] == name)
        return dict(shot=shot, blender_frames=[shot["start"]+1, shot["end"]],
                    samples=cfg["samples"])
    if name=="geometry":
        return ep["assets"]
    if name=="voice":
        return dict(timing_revision=ep["timing"], pin=ep["voice"])
    if name=="animation":
        return dict(beats=ep["beats"], lines=ep["lines"], variant=ep["variant"])
    if name=="mix":
        return dict(timing_revision=ep["timing"], audio_generated=False)
    if name=="subtitles":
        return dict(text=ep["caption"], timing_revision=ep["timing"])
    if name=="assembly":
        return dict(shots=[s["id"] for s in ep["shots"]], frames=cfg["seconds"]*cfg["fps"])
    return dict(revision=ep["revision"], checks=["pins","timeline","dependencies"],
                media_checked=False)


def plan(root, cfg, ep, state):
    """Compute expected outputs in topological order, even before first execution."""
    validate_state(root, ep, state)  # Also protect callers passing a snapshot directly.
    jobs = {}
    for name, deps in GRAPH.items():
        sig = signature(name,cfg,ep,{d:jobs[d]["hash"] for d in deps})
        value = {"stage":sig, "episode":ep["id"], "synthetic":True,
                 "plan":payload(name,cfg,ep)}
        sha = digest(value)
        r = state["stages"].get(name)
        if not r:
            reason = "new"
        elif r["status"] == "RUNNING":
            reason = "interrupted"
        elif any(r[k]!=v for k,v in sig.items()):
            reason = "configuration" if r["config"]!=sig["config"] else "inputs or tools"
        elif r["status"] == "FAILED":
            reason = "failed"
        elif r["sha256"] != sha or not intact(root,r):
            reason = "missing or corrupt"
        elif any(jobs[d]["reason"] for d in deps):
            reason = "upstream invalid"
        else:
            reason = ""
        jobs[name] = dict(value=value, hash=sha, reason=reason)
    if state["status"] == "PENDING" and "qa" in state["stages"] and not jobs["qa"]["reason"]:
        jobs["qa"]["reason"] = "incomplete finalization"
    return jobs


def intact(root,r):
    p = path(root,r["output"])
    return p.is_file() and digest(p.read_bytes()) == r["sha256"]


def save(root,state,status,event):
    state["status"] = status
    state["events"].append([now(),event])
    write(path(root,"state.json"),state)


def produce(p, value):
    # Only deterministic JSON artifacts are executable by this fixture.
    if not p.is_file() or p.read_bytes()!=encode(value):
        write(p,value)
    require(p.read_bytes()==encode(value), "promotion verification failed")


def execute(root, *, resume=False, worker=produce):
    with exclusive(root):
        cfg, ep, state = read(root)
        jobs = plan(root,cfg,ep,state)
        stages = state["stages"]
        if state["approval_ids"]:
            last = approvals(root,state)[state["approval_ids"][-1]]
            require(ep["revision"] >= last["revision"], "episode revision rollback")
            if last["content"] != jobs["qa"]["hash"]:
                require(ep["revision"] > last["revision"], "reviewed content changed: increment revision")
            elif last["decision"] == "reject":
                raise ValueError("rejected output requires revised content")
        result = {"executed":[], "skipped":[], "recovered":[], "invalidations":{}}
        # Reconcile an abandoned worker before starting any other dirty ancestor.
        adopted = None
        for name, previous in stages.items():
            if previous["status"] == "RUNNING":
                require(resume, "abandoned RUNNING attempt, use resume")
                result["recovered"].append(name)
                job = jobs[name]
                sha = job["hash"]
                target = path(root, f"objects/{name}-{sha}.json")
                # Only close the original open attempt when the current plan,
                # recorded intent and promoted bytes all agree.
                if (previous["attempts"][-1]["expected"] == sha
                        and all(previous[k] == v for k, v in job["value"]["stage"].items())
                        and not any(jobs[d]["reason"] for d in GRAPH[name])
                        and target.is_file() and digest(target.read_bytes()) == sha):
                    complete(root, state, previous, sha, recovered=True)
                    adopted = name
                else:
                    transition(previous, "FAILED")
                    finish_attempt(previous, "interrupted")
                    save(root, state, "FAILED", f"{name}: interrupted, output not reusable")
        for name,job in jobs.items():
            reason = job["reason"]
            if name == adopted:
                result["invalidations"][name] = reason
                result["skipped"].append(name)
                continue
            old = stages.get(name)
            if not reason:
                result["skipped"].append(name)
                continue
            require(all(stages[d]["status"]=="COMPLETED" for d in GRAPH[name]), "dependency blocked")
            if old and old["status"]=="FAILED":
                require(resume, "failed stage requires explicit resume")
                require(old["failure"]!="rejected" or job["value"]["stage"]["inputs"]!=old["inputs"],
                        "rejected output requires revised content")
            result["invalidations"][name] = reason
            r = dict(**job["value"]["stage"],status="PENDING", approval=None,
                     attempts=old["attempts"] if old else [], retries=0)
            stages[name] = r
            target = path(root,f"objects/{name}-{job['hash']}.json")
            for retry in range(2):
                transition(r,"READY")
                transition(r,"RUNNING")
                r.update(started=now(),ended=None,validation=False,output=None,sha256=None,
                         failure="",checkpoint=None,retries=retry)
                r["attempts"].append(dict(started=r["started"],ended=None,error="",
                                          expected=job["hash"],retry=retry))
                save(root,state,"RUNNING",f"{name}: {reason}")
                try:
                    worker(target,job["value"])
                    result["executed"].append(name)
                    actual = digest(target.read_bytes())
                    require(actual==job["hash"], "bad output checksum")
                except Exception as exc:
                    transition(r,"FAILED")
                    finish_attempt(r,type(exc).__name__)
                    save(root,state,"FAILED",name+": "+r["failure"])
                    if isinstance(exc, (TimeoutError,BlockingIOError)) and not retry:
                        continue
                    raise
                complete(root, state, r, actual)
                break
        result.update(status=state["status"],checksums={k:v["sha256"] for k,v in stages.items()})
        write(path(root,"summary.json"),result)
        return result


def complete(root, state, record, sha, *, recovered=False):
    name = record["id"]
    finish_attempt(record, "")
    record.update(output=f"objects/{name}-{sha}.json", sha256=sha,
                  checkpoint=sha, validation=True)
    transition(record, "REVIEW_REQUIRED" if name == "qa" else "COMPLETED")
    event = "reconciled promoted output" if recovered else record["status"]
    save(root, state, record["status"] if name == "qa" else "PENDING", f"{name}: {event}")


def finish_attempt(r,error):
    r.update(ended=now(),failure=error)
    r["attempts"][-1].update(ended=r["ended"],error=error)


def review(root, decision, owner, content, conditions):
    """Explicit local owner action only. The runner cannot issue approvals."""
    with exclusive(root):
        cfg,ep,state = read(root)
        require(not any(j["reason"] for j in plan(root,cfg,ep,state).values()), "stale review")
        r=state["stages"]["qa"]
        require(r["status"]=="REVIEW_REQUIRED" and r["sha256"]==content, "wrong review hash or state")
        history=state["approval_ids"]
        item=dict(schema=1,scope="qa",decision=decision,owner=identifier(owner),
                  revision=ep["revision"],content=content,conditions=conditions,
                  timestamp=now(),supersedes=history[-1] if history else None)
        key=digest(item)
        item["id"]=key
        require(decision in ("approve","reject") and conditions.strip(), "explicit decision and reason required")
        write(path(root,f"approvals/{key}.json"),item,fresh=True)
        history.append(key)
        if decision=="approve":
            transition(r,"APPROVED")
            r["approval"]=key
            state["events"].append([now(),"qa: APPROVED"])
            transition(r,"COMPLETED")
        else:
            transition(r,"FAILED")
            r.update(failure="rejected",validation=False,output=None,sha256=None,checkpoint=None)
        save(root,state,r["status"],"qa: "+decision)
        return key
