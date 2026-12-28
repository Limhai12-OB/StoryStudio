import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from storystudio import tools
from storystudio.contracts import GRAPH, initialize
from storystudio.skills import PIN, discover
from storystudio.storage import digest, exclusive, load, path, workspace, write
from storystudio.workflow import execute, plan, produce, read, review, transition
from tests.demo import demonstrate


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()/"fixture"
        initialize(self.root)

    def update(self, f="episode", **kw):
        p=self.root/(f+".json")
        write(p,{**load(p),**kw})

    def invalid(self):
        with self.assertRaises(ValueError):
            read(self.root)

    def test_manifest(self):
        cfg,ep,state=read(self.root)
        self.assertEqual((cfg["budget"],ep["id"],state["status"]),(0,"fixture","PENDING"))

    def test_missing_field(self):
        write(self.root/"episode.json",{})
        self.invalid()

    def test_invalid_type(self):
        self.update(revision=True)
        self.invalid()

    def test_schema(self):
        for v in (2,False,1.0):
            self.update(schema=v)
            self.invalid()

    def test_duplicate(self):
        self.update(lines=["line","line"])
        self.invalid()

    def test_duplicate_keys(self):
        (self.root/"episode.json").write_text('{"id":2,"id":3}')
        self.invalid()

    def test_paths(self):
        for p in ("../../AGENTS.md","/tmp/x","../x","https://example.org","a;rm","a\\b"):
            with self.assertRaises(ValueError):
                path(self.root,p)
            with self.assertRaises(ValueError):
                workspace(p)

    def test_symlink(self):
        (self.root/"alias").symlink_to(self.root.parent)
        with self.assertRaises(ValueError):
            path(self.root,"alias/a")

    def test_timeline(self):
        shots=read(self.root)[1]["shots"]
        for start in (899,901,1800):
            shots[1]["start"]=start
            self.update(shots=shots)
            self.invalid()

    def test_fps(self):
        self.update(fps=24)
        self.invalid()

    def test_reference(self):
        shots=read(self.root)[1]["shots"]
        shots[0]["asset"]="unknown"
        self.update(shots=shots)
        self.invalid()

    def test_rights(self):
        assets=read(self.root)[1]["assets"]
        assets[0]["rights"]="unverified"
        self.update(assets=assets)
        self.invalid()

    def test_spend(self):
        self.update("project",budget=1)
        self.invalid()

    def test_external(self):
        self.update(provider="remote")
        self.invalid()

    def test_missing_input(self):
        (self.root/"inputs/voice.json").unlink()
        self.invalid()

    def test_asset_mismatch(self):
        write(self.root/"inputs/model.json",{"fixture":"model","edit":1})
        self.invalid()

    def test_script_mismatch(self):
        write(self.root/"inputs/script.json",{})
        self.invalid()

    def test_input_repin(self):
        execute(self.root)
        pin=read(self.root)[1]["voice"]
        pin["sha256"]=write(self.root/pin["path"],{"fixture":"voice","edit":1})
        self.update(voice=pin)
        self.assertEqual(execute(self.root)["skipped"],["geometry"])

    def test_missing_output(self):
        execute(self.root)
        next((self.root/"objects").glob("shot_b-*")).unlink()
        self.assertEqual(execute(self.root)["executed"],["shot_b","assembly","qa"])

    def test_corrupt_output(self):
        execute(self.root)
        target=next((self.root/"objects").glob("mix-*"))
        target.write_bytes(b"partial")
        self.assertEqual(execute(self.root)["executed"],["mix","assembly","qa"])
        self.assertEqual(digest(target.read_bytes()),target.stem.split("-")[1])

    def test_config(self):
        execute(self.root)
        self.update("project",samples=2)
        self.assertEqual(execute(self.root)["executed"],["shot_a","shot_b","assembly","qa"])

    def test_caption_only(self):
        execute(self.root)
        self.update(caption="corrected")
        self.assertEqual(execute(self.root)["executed"],["subtitles","assembly","qa"])

    def test_voice_timing(self):
        execute(self.root)
        self.update(timing=2)
        self.assertEqual(execute(self.root)["skipped"],["geometry"])

    def test_skip(self):
        execute(self.root)
        state=(self.root/"state.json").read_bytes()
        self.assertEqual(execute(self.root)["skipped"],list(GRAPH))
        self.assertEqual((self.root/"state.json").read_bytes(),state)

    def test_transition(self):
        for status in ("FAILED","PENDING","REVIEW_REQUIRED"):
            with self.assertRaises(ValueError):
                transition({"status":status},"COMPLETED")

    def test_dependencies(self):
        execute(self.root)
        stages=read(self.root)[2]["stages"]
        del stages["assembly"]["inputs"]["mix"]
        self.update("state",stages=stages)
        self.invalid()

    def test_bad_timestamp(self):
        execute(self.root)
        stages=read(self.root)[2]["stages"]
        stages["voice"]["attempts"][0]["started"]="yesterday"
        self.update("state",stages=stages)
        self.invalid()

    def test_approval(self):
        first=execute(self.root)
        self.assertEqual(first["status"],"REVIEW_REQUIRED")
        with self.assertRaises(ValueError):
            review(self.root,"approve","test_label","bad","test only")
        key=review(self.root,"approve","test_label",first["checksums"]["qa"],"unit test only")
        self.assertEqual(execute(self.root)["status"],"COMPLETED")
        self.update(caption="edit")
        with self.assertRaises(ValueError):
            execute(self.root)
        self.update(revision=2)
        self.assertEqual(execute(self.root)["status"],"REVIEW_REQUIRED")
        self.assertEqual(read(self.root)[2]["approval_ids"],[key])

    def test_rejection(self):
        sha=execute(self.root)["checksums"]["qa"]
        key=review(self.root,"reject","test_label",sha,"test defect")
        self.assertEqual(load(self.root/"approvals"/(key+".json"))["conditions"],"test defect")
        with self.assertRaises(ValueError):
            execute(self.root,resume=True)

    def test_approval_tamper(self):
        sha=execute(self.root)["checksums"]["qa"]
        key=review(self.root,"approve","test_label",sha,"unit test")
        p=self.root/"approvals"/(key+".json")
        write(p,{**load(p),"owner":"altered"})
        self.invalid()

    def test_unknown_approval(self):
        self.update("state",approval_ids=["0"*64])
        self.invalid()

    def test_exclusion(self):
        with exclusive(self.root), self.assertRaises(ValueError):
            execute(self.root,resume=True)

    def test_crash_recovery_camera(self):
        self.assertTrue(demonstrate(self.root.parent/"crash")["verified"])

    def test_atomic_failure(self):
        p=self.root/"prior.json"
        write(p,{"old":1})
        with patch("os.replace",side_effect=OSError), self.assertRaises(OSError):
            write(p,{"new":1})
        self.assertEqual(load(p),{"old":1})

    def test_space(self):
        with patch("shutil.disk_usage",return_value=Mock(free=1)),self.assertRaises(ValueError):
            tools.smoke(self.root)

    def test_retry(self):
        def worker(p,v):
            if not getattr(worker,"tried",False):
                worker.tried=True
                raise TimeoutError()
            produce(p,v)
        execute(self.root,worker=worker)
        r=read(self.root)[2]["stages"]["geometry"]
        self.assertEqual((r["retries"],len(r["attempts"])),(1,2))

    def test_retry_bound(self):
        worker=Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            execute(self.root,worker=worker)
        self.assertEqual(worker.call_count,2)

    def test_permanent(self):
        worker=Mock(side_effect=ValueError)
        with self.assertRaises(ValueError):
            execute(self.root,worker=worker)
        self.assertEqual(worker.call_count,1)
        self.assertEqual(read(self.root)[2]["status"],"FAILED")
        with self.assertRaises(ValueError):
            execute(self.root)
        self.assertEqual(execute(self.root,resume=True)["status"],"REVIEW_REQUIRED")

    def test_skill(self):
        result=discover()
        self.assertEqual(result["sha256"],PIN)
        self.assertTrue(result["leading_lf"] and result["description_present"])
        self.assertEqual(result["variants"],list("ABCDEF"))
        self.assertEqual(result["native_activation"],"NOT EXECUTED")

    def test_skill_drift(self):
        with self.assertRaises(ValueError):
            discover(self.root/"state.json")

    def test_cli(self):
        for args in (["status","../bad"],["unknown"],["review","fixture"]):
            proc=subprocess.run([sys.executable,"-m","storystudio",*args],capture_output=True)
            self.assertEqual(proc.returncode,2)

    def test_tool_guard(self):
        with self.assertRaises(ValueError):
            tools.blender(self.root,self.root,self.root/"unapproved.py")

    @unittest.skipUnless(os.getenv("STORY_TOOLS")=="1","set STORY_TOOLS=1 for native tools")
    def test_blender_ffmpeg(self):
        report=tools.smoke(self.root)
        for key in ("frame","video"):
            p=self.root/"media"/report[key]
            self.assertEqual(digest(p.read_bytes()),p.stem)

    def test_dry_run(self):
        from storystudio.__main__ import main
        before=(self.root/"state.json").read_bytes()
        with patch("storystudio.storage.BASE",self.root.parent):
            for command in ("run","resume","smoke","plan","validate","status"):
                with patch.object(sys,"argv",["storystudio",command,"fixture"]):
                    main()
        self.assertEqual((self.root/"state.json").read_bytes(),before)
        self.assertEqual(list((self.root/"objects").iterdir()),[])

    def test_lost_approval_index(self):
        sha=execute(self.root)["checksums"]["qa"]
        review(self.root,"reject","test_label",sha,"test only")
        self.update("state",approval_ids=[])
        self.invalid()

    def test_invalid_lifecycle(self):
        self.update("state",status="COMPLETED")
        self.invalid()

    def test_recovery_before_promotion(self):
        worker=Mock(side_effect=KeyboardInterrupt)
        with self.assertRaises(KeyboardInterrupt):
            execute(self.root,worker=worker)
        with self.assertRaises(ValueError):
            execute(self.root)
        result=execute(self.root,resume=True)
        self.assertEqual(result["recovered"],["geometry"])
        self.assertEqual(result["executed"],list(GRAPH))

    def test_timeout(self):
        with patch("storystudio.tools.binary",return_value="/unused"), patch(
                "subprocess.run",side_effect=subprocess.TimeoutExpired("ffmpeg",1)):
            with self.assertRaises(subprocess.TimeoutExpired):
                tools.invoke("ffmpeg",[],self.root,1)
        self.assertIn("timeout",(self.root/"ffmpeg.log").read_text())

    def test_media_corruption(self):
        frame=self.root/"partial.png"
        frame.write_bytes(b"partial")
        with patch("storystudio.tools.probe",return_value=[dict(codec_name="png",width=270,
                height=480,nb_read_frames="0")]), self.assertRaises(ValueError):
            tools.check_video(self.root,frame,"png",1)

    def test_existing_media_protection(self):
        source=self.root/"sample.png"
        source.write_bytes(b"test data")
        target=self.root/(digest(source.read_bytes())+".png")
        target.write_bytes(b"other")
        with self.assertRaises(ValueError):
            tools.promote(source,self.root)
        self.assertEqual(target.read_bytes(),b"other")

    def contradictory(self):
        execute(self.root)
        state = load(self.root/"state.json")
        state["stages"]["shot_a"]["attempts"][-1]["error"] = "TimeoutError"
        write(self.root/"state.json", state)
        return state

    def test_cf01_completed_timeout(self):
        self.contradictory()
        with self.assertRaisesRegex(ValueError, "shot_a.*attempt error"):
            read(self.root)

    def test_cf01_direct_plan(self):
        state = self.contradictory()
        from storystudio.contracts import validate_inputs
        with self.assertRaisesRegex(ValueError, "shot_a.*attempt error"):
            plan(self.root, *validate_inputs(self.root), state)

    def test_cf01_cli_rejects_without_writes(self):
        from storystudio.__main__ import main
        self.contradictory()
        before = (self.root/"state.json").read_bytes()
        with patch("storystudio.storage.BASE", self.root.parent):
            for cmd in ("validate", "plan", "run", "resume", "verify", "status"):
                with self.subTest(cmd=cmd), patch.object(
                    sys, "argv", ["storystudio", cmd, "fixture", "--execute"]
                ), self.assertRaisesRegex(ValueError, "shot_a.*attempt error"):
                    main()
        self.assertEqual(before, (self.root/"state.json").read_bytes())

    def test_cf01_completed_fields(self):
        execute(self.root)
        for field, bad in (("failure", "TimeoutError"), ("validation", False),
                           ("checkpoint", "0"*64), ("ended", None), ("approval", "1"*64)):
            with self.subTest(field=field):
                state = load(self.root/"state.json")
                state["stages"]["geometry"][field] = bad
                with self.assertRaises(ValueError):
                    plan(self.root, *read(self.root)[:2], state)

    def test_cf01_failed_error_mismatch(self):
        with self.assertRaises(ValueError):
            execute(self.root, worker=Mock(side_effect=ValueError))
        for bad in ("", "TimeoutError"):
            state = load(self.root/"state.json")
            state["stages"]["geometry"]["attempts"][-1]["error"] = bad
            write(self.root/"state.json", state)
            with self.assertRaisesRegex(ValueError, "technical failure"):
                execute(self.root, resume=True)

    def interrupt(self):
        def stop(p, value):
            produce(p, value)
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            execute(self.root, worker=stop)
        return next((self.root/"objects").glob("geometry-*"))

    def test_cf01_running_error(self):
        self.interrupt()
        state = load(self.root/"state.json")
        state["stages"]["geometry"]["attempts"][-1]["error"] = "TimeoutError"
        write(self.root/"state.json", state)
        with self.assertRaisesRegex(ValueError, "attempt error"):
            execute(self.root, resume=True)

    def test_cf01_recover_same_attempt(self):
        target = self.interrupt()
        before = target.stat().st_mtime_ns
        first = read(self.root)[2]["stages"]["geometry"]["attempts"][0]
        result = execute(self.root, resume=True)
        self.assertEqual(result["skipped"], ["geometry"])
        state = read(self.root)[2]
        attempts = state["stages"]["geometry"]["attempts"]
        self.assertEqual(len(attempts), 1)
        self.assertIsNotNone(attempts[0]["ended"])
        self.assertEqual(dict(attempts[0], ended=None), first)
        self.assertEqual(target.stat().st_mtime_ns, before)
        self.assertTrue(any("reconciled" in event for _, event in state["events"]))

    def recover_invalid(self, corrupt):
        target = self.interrupt()
        if corrupt:
            target.write_bytes(b"partial")
        else:
            target.unlink()
        result = execute(self.root, resume=True)
        self.assertIn("geometry", result["executed"])
        record = read(self.root)[2]["stages"]["geometry"]
        self.assertEqual([a["error"] for a in record["attempts"]], ["interrupted", ""])
        self.assertEqual(digest(target.read_bytes()), record["checkpoint"])

    def test_cf01_recover_missing(self):
        self.recover_invalid(False)

    def test_cf01_recover_corrupt(self):
        self.recover_invalid(True)

    def test_cf01_retry_preserves_history(self):
        def once(p, value):
            if not hasattr(once, "called"):
                once.called = True
                raise TimeoutError
            produce(p, value)
        execute(self.root, worker=once)
        attempts = read(self.root)[2]["stages"]["geometry"]["attempts"]
        self.assertEqual([(a["retry"], a["error"]) for a in attempts],
                         [(0, "TimeoutError"), (1, "")])
        execute(self.root)
        self.assertEqual(read(self.root)[2]["stages"]["geometry"]["attempts"], attempts)
        state = load(self.root/"state.json")
        state["stages"]["geometry"]["attempts"][0]["error"] = ""
        write(self.root/"state.json", state)
        self.invalid()

    def test_cf01_owner_rejection_is_not_execution_error(self):
        sha = execute(self.root)["checksums"]["qa"]
        key = review(self.root, "reject", "test_label", sha, "test reason")
        state = read(self.root)[2]
        qa = state["stages"]["qa"]
        self.assertEqual((qa["status"], qa["failure"], qa["attempts"][-1]["error"]),
                         ("FAILED", "rejected", ""))
        self.assertEqual(state["approval_ids"], [key])
        self.update(revision=2)
        self.assertEqual(execute(self.root, resume=True)["status"], "REVIEW_REQUIRED")
        self.assertEqual(read(self.root)[2]["approval_ids"], [key])

    def test_cf01_missing_rejection_evidence(self):
        sha = execute(self.root)["checksums"]["qa"]
        review(self.root, "reject", "test_label", sha, "test reason")
        state = read(self.root)[2]
        state["stages"]["qa"]["attempts"][-1]["expected"] = "0"*64
        write(self.root/"state.json", state)
        self.invalid()

    def test_cf01_approval_does_not_override_error(self):
        sha = execute(self.root)["checksums"]["qa"]
        review(self.root, "approve", "test_label", sha, "unit test only")
        state = read(self.root)[2]
        state["stages"]["qa"]["attempts"][-1]["error"] = "TimeoutError"
        write(self.root/"state.json", state)
        with self.assertRaisesRegex(ValueError, "attempt error"):
            execute(self.root)
