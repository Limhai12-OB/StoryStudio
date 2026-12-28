# Execution feasibility and proof plan

## Observed in the foundation session

Linux, Python 3.12.14, Blender 4.3.2, FFmpeg and FFprobe 7.1.5. Encoder listings include libx264 and AAC. Three logical processors, 8 GiB cgroup memory limit, about 7.5 GB free on the workspace filesystem. No /dev/dri entry. GPU support remains unknown. No production call or render was made. Recheck per session.

## PROMPT-002 proposal, pending separate approval

Use a small synthetic geometry test without episode assets. Start Blender in background, generate a simple articulated model and rig, keyframe a joint and camera, save and reopen the source. Verify transforms and distinct frames. Try CPU Cycles first if headless graphics support is uncertain. Probe available devices before any GPU or EEVEE claim. Record failures separately from CPU results.

Render a short vertical preview by shot and representative full-size frames. Interrupt and resume a test segment. Measure seconds per frame, peak memory, storage and timeout behavior. Check available subtitle filters and font rendering. Combine test audio, timed captions and frames through FFmpeg. Check streams with FFprobe, decode the whole clip and inspect motion, legibility and sync. Test actual MP4 and .blend retrieval via workspace links, reopen downloaded copies and compare hashes. Recheck in a new session before claiming persistence. If retention fails, export an approved private bundle before ending a task. Do not rely on Cloud as the only archive. Failure to retrieve a playable clip blocks scale-up.

## Workload estimates

60 s × 30 fps gives 1,800 frames. At 0.25, 1, 3, 5, 10 or 30 seconds per frame, rendering alone takes 7.5, 30, 90, 150, 300 or 900 minutes. At 0.5, 1, 2, 3 or 5 MB per image the sequence consumes 0.9, 1.8, 3.6, 5.4 or 9 GB. Compression varies. A 3-second 90-frame shot at 2–5 MB needs 180–450 MB. A proposed 540×960, 15 fps preview uses one eighth the full pixel samples over the same duration, without guaranteed proportional speedup. At 0.5 MB per preview frame allow 450 MB for 60 seconds.

One 1080×1920 RGBA8 buffer is about 8.3 MB, float RGBA about 33 MB. Multiple passes, geometry, textures, acceleration structures and encoding add overhead. Start with one worker, measure peak RSS and reserve space for inputs, temporary files and delivery copies. Check remaining space and execution window before each shot. Task limits remain unverified.

Owner reports an M4 MacBook Pro with 16 GB unified memory and 512 GB internal storage. Verify free space, versions, fonts and available devices locally. Transfer only approved sources, manifests and checksums through authorized storage. Reuse the same background job and compare timing and visual QA on return. No CLI agent or routine manual animation required.

## Voice contract and candidates

Request approved English line IDs/text, target duration, authorized profile and pronunciation settings, requested pace, rights scope and zero spend ceiling. Return lossless WAV, measured duration, timed cues with source/confidence, model and voice versions, receipt, rights evidence and checksum. Missing timing requires alignment and review. Reject fabricated offsets, unclear rights, poor intelligibility and unapproved substitutions.

| Candidate | Evaluation to perform |
|---|---|
| ElevenLabs primary | Check current account entitlement, commercial terms, voice consent, data handling, quota, timing support and cost before submission. Free testing permission alone cannot authorize release. |
| Piper local | Benchmark lightweight CPU English inference on Linux and Apple Silicon. Check engine version/license, voice model card and dataset restrictions separately. Review expressive range and rapid phrasing. |
| Kokoro local | Compare English prosody, pronunciation, memory and real-time factor on CPU or compatible Mac runtime. Check model, voice pack, phonemizer and runtime licenses independently. |

Candidates remain untested. Compare synthesis seconds per audio second, cue accuracy and owner listening results using the same authorized sample. Keep testing-only takes outside release artifacts. If neither provider is cleared at $0, block release and report the constraint. No paid API calls authorized.
