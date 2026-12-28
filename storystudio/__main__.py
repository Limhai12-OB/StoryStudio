"""Run with python3 -m storystudio from the repository root."""
import utils.session
import argparse
import json
import subprocess
import sys
from . import tools
from .contracts import initialize
from .skills import discover
from .storage import exclusive, require, workspace
from .workflow import execute, plan, read, review


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices="doctor init validate status plan run resume verify review smoke".split())
    parser.add_argument("name",nargs="?",default="sandbox")
    parser.add_argument("--execute",action="store_true")
    parser.add_argument("--decision",choices=["approve","reject"])
    parser.add_argument("--owner")
    parser.add_argument("--hash")
    parser.add_argument("--conditions")
    opt=parser.parse_args()
    action=opt.action
    root=workspace(opt.name)
    if action=="doctor":
        return dict(skill=discover(), tools=tools.versions())
    if action=="init":
        initialize(root)
        return {"initialized":root.name}
    if action=="review":
        require(opt.execute and all([opt.owner,opt.hash,opt.conditions,opt.decision]),
                "explicit --execute --owner --hash --conditions --decision required")
        return review(root,opt.decision,opt.owner,opt.hash,opt.conditions)
    if action in ("run","resume") and opt.execute:
        return execute(root,resume=action=="resume")
    with exclusive(root):
        cfg,ep,state=read(root)
        if action=="smoke":
            return tools.smoke(root) if opt.execute else {"plan":"one test PNG and three-frame encode"}
        jobs=plan(root,cfg,ep,state)
        pending={k:j["reason"] for k,j in jobs.items() if j["reason"]}
        if action=="validate":
            errors={k:v for k,v in pending.items() if v in ("missing or corrupt","interrupted","failed")}
            require(not errors, f"invalid stage outputs: {errors}")
        if action=="verify":
            require(not pending,f"invalid or incomplete outputs: {pending}")
        if action=="status":
            return dict(snapshot=state,pending=pending)
        return dict(status=state["status"],pending=pending,verified=not pending,
                    review_hash=None if pending else jobs["qa"]["hash"])


if __name__=="__main__":
    try:
        print(json.dumps(main(),indent=2))
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as error:
        print(f"StoryStudio: {error}",file=sys.stderr)
        sys.exit(2)
