# Production architecture proposal

One episode directory, one state record per stage, no service infrastructure. These are design contracts only. Each row is MVP scope. Later additions include batch queues only if justified, multilingual delivery and reusable action optimization. No automated publishing.

**Execution key.** Agent means assisted work in Codex Web. Auto means proposed deterministic Cloud script, with the same local Mac job as fallback. Blender means Auto using Blender Python. Media means Auto using FFmpeg/FFprobe. Voice means automated authorized provider or local inference. Every input requires approved versions where applicable. Review names the owner gate. Inherited means the upstream gate remains binding without a new manual stop.

| Module and purpose | Required inputs → outputs | Execution and dependency | Pass condition / failure response | Review |
|---|---|---|---|---|
| Orchestrate and resume | Project + premise ID → episode workspace, state, logs | Auto, Python filesystem | Unique ID and writable space, halt collision, resume matching record | Scope |
| Discover ideas | Brief + audience → ranked premises | Agent, editorial policy | One visual rule and originality, discard conflicts and redraft | Premise |
| Tell story | Approved premise + duration + language → raw narrative package | Agent, protected in-this-town after rights check | Digest and recognizable sections, stop drift, retry missing sections only | Script |
| Prepare script | Raw text → VO lines, beats, callback ledger, CTA | Agent + Auto, audit rules | Check word range, variant, beat coverage, flag ambiguous parsing for revision | Script |
| Define and generate cast | Script roles + registry → versioned model and rig references | Blender, original design specs | Match silhouette, palette, dimensions and rig controls, rebuild missing draft only | New or changed identity |
| Generate locations and props | Rule + location specs → scene library and prop IDs | Blender, asset registry | Units, anchors and rights present, block unresolved references | New design |
| Storyboard | Beats + cast + sets → ordered shot descriptions | Agent, approved references | Every line and callback covered, revise gaps | Visual plan |
| Plan scenes | Board + asset IDs + provisional or actual cues → shot manifest | Auto, Python | Continuous frame coverage, resolvable actions, retime after approved VO | Plan and material revisions |
| Produce voice | Locked lines + voice profile → WAV, cue data, receipt | Voice, provider adapter | Rights, spend, intelligibility and duration pass, hold unauthorized fallback | Voice and take |
| Animate | Shot manifest + rigs + actions → animated Blender sources | Blender, camera and keyframe API | Camera framing, pose and contact preview pass, revise affected shot | Preview |
| Render | Approved scenes + frame settings → frames by shot | Blender, tested engine | All expected frames decode, resume missing or corrupt spans within disk budget | Inherited |
| Process audio | Approved take + cleared effects → timed mix | Media, filters | No clipping or missing cues, remix offending segment | Creative mix |
| Subtitle | Timed lines + font → SRT and overlay cues | Auto, Python and verified font | Monotonic in-range cues, legible text, reflow or review alignment | Caption review |
| Assemble | Frames + mix + cues → review MP4 | Media, encoder and overlay support | Decode, matching durations and streams, reassemble affected cut | Final cut |
| Technical QA | Master + manifest + rights ledger → report | Media + Auto, probe and decode | All required checks pass, route failures to responsible stage and retest | Creative QA remains human |
| Prepare release | Passed master + captions + metadata → four platform packages | Agent + Auto, current platform rules | Verify hashes, disclosures and rights, regenerate invalid metadata only | Explicit release, manual upload |

## Proposed file contracts

Use UTF-8 JSON with schema version, stable entity ID, immutable revision, SHA-256 of inputs and relative paths or controlled archive references. Validate uniqueness, units and referential integrity before execution. Record tool versions, seeds and settings. Preserve accepted AI responses and audio bytes since regeneration can vary.

| Logical record | Minimum fields |
|---|---|
| Project config | Language, target seconds, fps, raster, spend ceiling, policy version |
| Episode | Episode ID, premise, rule, variant, script hash, line IDs, beat spans, callback pairs, CTA location, asset pins, stage states |
| Character | Character ID, revision, proportions, palette, wardrobe, rig controls, expression set, voice pin |
| Environment | Location ID, revision, meters, anchors, prop refs, lighting preset |
| Asset | ID, version, type, URI, checksum, provenance and usage evidence ID |
| Shot | ID, beat, line IDs, cast, location, visible effects, callback IDs, frame range, camera and action refs |
| Action | Actor, rig version, pose or clip, frame keys, transforms, interpolation, seed |
| Camera | Shot, lens mm, transform keys, target, vertical safe region |
| Voice | Provider, profile revision, model, settings, take hash, duration ms, line/word start and end ms, timing source and confidence |
| Render | Blender version, engine, device, samples, fps, size, frame span, file pattern |
| Subtitle | Cue ID, line IDs, start/end ms, text, style, font ID and safe area |
| QA | Artifact hash, check, expected, actual, result, evidence, severity and disposition |
| Approval | Owner, scope, decision, UTC time, revision hashes, conditions and superseded record |

Convert absolute millisecond boundaries to nearest frame at project fps once. Use half-open spans and share adjacent boundaries. Map zero-based timeline frame 0 to Blender frame 1. Final frame count follows approved duration. Reject gaps, reversed spans and accidental overlaps.
