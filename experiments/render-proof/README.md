# PROMPT-002 · Motion test 01

Six seconds of original synthetic geometry, keyframes and diagnostic audio. No episode, approved protagonist, imported models, network, voice or third-party story data. No dependency installation. Run in a **fresh checkout or extraction** with a writable outputs directory. Keep the experiments/render-proof path intact.

## Reproduce

Tested with Linux x86-64, Python 3.12.14, Blender 4.3.2, FFmpeg and FFprobe 7.1.5. Put blender, ffmpeg and ffprobe on PATH. The build needs libx264, AAC, PNG, libass (ass filter), and DejaVu Sans Bold or a verified equivalent. Use a normal Python interpreter for run.py. Blender executes scene.py and verify_scene.py internally. Leave assertions enabled.

From the checkout root or the extracted review bundle root run

    cd experiments/render-proof
    python3 run.py check
    python3 run.py rig

Inspect ../../outputs/proof/poses/{0001,0061,0148}.png for composition, shading and visible changes. Stop if unsuitable. Then run

    python3 run.py preview

Inspect ../../outputs/proof/preview.mp4 (90 odd-numbered source frames, 540×960 at 15 fps, silent). Check available space and estimated time before the full render. Then run

    python3 run.py pause
    python3 run.py resume
    python3 run.py finish
    python3 run.py qa

The pause stage ends normally after 12 full-size renders. The resume stage checks the saved scene hash and all 12 frame hashes and nanosecond modification times, then skips existing paths. This tests a controlled stop between frames. It does not repair partially written PNGs or validate arbitrary uncheckpointed frames. Do not edit inputs or rebuild the scene between pause and resume. Use a new directory for another run. Never run two workers on the same folder.

## Output contracts

- scene.py creates dummy.blend and keys the travel root, body, head, camera and two independent limb chains per side. Each swing uses a target height and forward displacement with a two-link knee solution. The non-waving elbow maintains a constant local angle. Camera and character coordinates are in Blender units.
- The Cycles CPU shader uses a directional normal dot product with the sun direction and strength captured at build time. It supplies a stylized fill and a geometric contact ellipse. This is an inexpensive lighting test. Changing the sun after generation does not relight this shader. No physical cast-shadow or global illumination benchmark is implied.
- verify_scene.py checks animated controls, limb parenting and projected bounding boxes across the whole timeline. rig.json includes sampled transforms and the smallest frame margin. The contact ellipse is included in the bounds.
- cues.json specifies [start seconds, exclusive end seconds, label, sync frequency Hz]. The fixed six-second test uses three cues. run.py creates sync.wav and cues.ass and finishes motion.mp4 with FFmpeg. The Blender file contains animation only. Reopen it with Blender 4.3.2 and use camera view to inspect the shots.
- qa.py validates this specific fixture, including all source PNG dimensions, decode, motion, luminance, pulse windows and caption widths. Different fonts may change the width checks. Inspect review.png, poster.png, qa.json, probe.json and the logs. Verify by eye as well. No identical cross-platform encoding hash is assumed.
- metrics.jsonl records subprocess wall time, return code, free disk bytes and cumulative child high-water RSS per invocation (KiB on Linux, bytes on macOS). Generated media and logs stay in ignored outputs/proof. Keep delivery copies outside Git.

## Local fallback

On the owner's M4 Mac, check free disk, installed versions, supported filters, fonts and the Blender binary path first. The application binary is often under /Applications/Blender.app/Contents/MacOS. Add that directory to PATH only if present. Use the same stages and benchmark locally. No agent CLI or hand animation required. Compare playback, framing and timing across machines. Do not extrapolate Cloud speed directly to the Mac.
