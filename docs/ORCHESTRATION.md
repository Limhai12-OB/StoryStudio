# StoryStudio orchestration · Checkpoint C

Run from the repository root with Python 3.12 on Linux or a compatible POSIX system. The Python package uses only the standard library. The CLI prepares **synthetic planning records**. Its nine stages produce JSON, including shot frame bounds and input pins. No story generation, actual voice synthesis, full shot rendering, publishing or owner impersonation is available. The separate smoke command exercises the real local tools. [Approved decisions](APPROVED_DECISIONS.md) and [asset policy](ASSET_AND_LICENSING_POLICY.md) still govern.

## CLI

Use `python3 -m storystudio ACTION NAME`. NAME defaults to sandbox and must start with a lowercase letter followed by up to 47 lowercase letters, digits, underscores or hyphens. Each name has a private working area under ignored outputs/studio/. Use a new name for each independent trial. Back up important artifacts separately.

| Action | Behavior |
|---|---|
| doctor | Check protected metadata by explicit path and query local Blender, FFmpeg and FFprobe versions. No workspace needed. |
| init | Create one new named fixture. Refuse collisions. |
| validate | Validate contracts and pins. Reject failed, interrupted or damaged results. New or stale inputs appear as pending. |
| status | Read the last saved snapshot plus current pending reasons. A saved review applies only to its old hashes. |
| plan | Print pending stages and reasons. No execution. |
| run | Dry run unless --execute. Materialize only dirty JSON plans. Halt at review. |
| resume | Dry run unless --execute. Explicitly recover interrupted work or retry after correcting failures. |
| verify | Require every planned artifact and its expected hash. A verified review candidate still needs an owner decision. |
| smoke | Dry run unless --execute. Build the pinned proof fixture, render frame 61 at 270×480, encode three repeated frames for codec checks and validate both files. |
| review | Requires --execute, --decision approve or reject, --owner LABEL, --hash SHA256 and --conditions TEXT (include rejection reason). Only after an explicit owner instruction concerning that exact hash. Records a local QA decision only. |

Example for a new fixture with no owner decision

    python3 -m storystudio doctor
    python3 -m storystudio init example
    python3 -m storystudio validate example
    python3 -m storystudio plan example
    python3 -m storystudio run example --execute
    python3 -m storystudio verify example
    python3 -m storystudio status example

Inspect summary.json for executed, skipped and recovered IDs, reasons, lifecycle and hashes. To see selective replanning, change the first camera identifier inside the synthetic episode.json, inspect plan and rerun. Increment revision for changes after review. Never edit a state or approval to bypass an error. Commands fail with a nonzero exit on validation or tool errors.

## Version 1 JSON contracts

UTF-8, exact field sets on records, unique keys, integer schema 1, SHA-256 lowercase hex, UTC ISO timestamps. Canonical JSON sorts keys and uses compact separators plus LF. File pins cover exact bytes. The executable schema is in contracts.py and workflow.py. This intentionally narrow version supports one synthetic model, two ordered shots and one terminal review. Extend with explicit migration before loading other formats.

| Record | Required content and constraints |
|---|---|
| project.json | schema, project StoryStudio, language English, seconds 60, fps 30, resolution [1080,1920], engine CYCLES_CPU, samples 1–64, budget 0, output_policy synthetic-only, rights_policy pointing at the asset policy. These are planning values. |
| episode.json | schema, id matching workspace, positive revision, fps, variant A–F, unique lines and six beats, premise/script/voice pins, assets, shots, positive timing revision, caption, required_approvals [qa]. Pins contain path and sha256. Only the four local inputs/*.json fixture paths are authorized. |
| Embedded asset | schema, id, type geometry, version, path, sha256, provenance synthetic, rights test-only, stages [geometry]. Rights are a fixture constraint, never commercial evidence. |
| Embedded shot | id shot_a or shot_b, camera identifier, asset ID and contiguous half-open integer start/end frames covering [0,1800). Blender inclusive start = start+1, inclusive end = end. |
| state.json | schema, episode ID, current status, stages map, ordered approval_ids and timestamped events. This mutable companion to episode.json keeps lifecycle edits separate from authored inputs. |
| Stage | schema, id, version, inputs (local digest and upstream hashes), config digest, tools, status, output path, sha256, started, ended, attempts, retries, validation, failure, checkpoint and approval reference. Each attempt records expected digest, retry index, timestamps and error. The latest output hash is the checkpoint. Nulls denote unfinished fields. |
| approvals/<id>.json | schema, id computed from the other fields, decision, scope qa, revision, content hash, owner label, timestamp, conditions and supersedes. Exclusive creation, ordered chain, no in-place edits. |

## Execution and recovery

storage.py confines names and canonical relative paths, rejects symlinks, checks disk and holds a nonblocking directory flock. Process exit releases that kernel lock. The next resume can therefore distinguish an abandoned RUNNING record from a competing live worker. Use a trusted local filesystem, trusted PATH and one writer. This is not a multi-user security boundary. A local owner label records attribution without authenticating identity. Hashes detect ordinary alterations, not hostile rewrites of all storage.

workflow.py transitions PENDING → READY → RUNNING. Automatic success completes directly. QA enters REVIEW_REQUIRED, then explicit APPROVED → COMPLETED or FAILED with a rejection reason. READY and APPROVED are transient transitions. Rerunning never supplies approval. Reviewed changes require a higher revision and re-review. Prior signed-off content remains addressable by its hash. A crash between exclusive approval creation and index update deliberately stops further processing for manual reconciliation.

### Execution integrity (C-F01)

Read and plan validate the same execution records before reuse. Every attempt has a UTC start and an expected digest. Only the latest RUNNING attempt may lack an end. Attempts cannot overlap. A retry must follow a failed first attempt for the same digest. Earlier errors remain in the append-only attempt history when a later attempt succeeds.

| Stage | Required evidence |
|---|---|
| PENDING | Waiting for prerequisites. New stage records are absent until execution. The episode may also be pending between stages. |
| READY | Transient after prerequisite checks, before opening an attempt. Never a persisted successful result. |
| RUNNING | Open latest attempt, empty error and failure, validation false, no recorded output or checkpoint. A promoted file may already exist. |
| FAILED | Closed attempt, validation false, no output or checkpoint. A technical failure must match the nonempty latest error. QA rejection instead records failure code rejected, empty technical error and a matching latest rejection decision with reason, content hash, revision and timestamp. |
| REVIEW_REQUIRED | QA only. Closed error-free attempt, successful validation, matching expected, output and checkpoint digests. No approval yet. |
| APPROVED | Transient QA acceptance with the same success evidence and latest matching owner decision, recorded after execution. |
| COMPLETED | Same success evidence. Automatic stages have no approval. QA must reference its latest matching approval. |

Stage timestamps match the latest attempt. An inconsistent record blocks planning, execution, resume and verification even if its output hashes correctly. For a legitimate interruption with clean dependencies, resume compares the recorded inputs, tools, settings and expected digest with the current plan and promoted bytes. A match closes the original attempt at reconciliation time and records a reconciliation event. No second execution is claimed. Otherwise the interrupted attempt closes with an error and retains its history before a fresh attempt. An untrusted or missing file cannot satisfy verification.

Writes use sibling temporary files, validation, flush and fsync before atomic replacement. Outputs are checked again against the expected digest. Recovery adopts a matching promoted object after an interrupted state write. Otherwise it rematerializes invalid plans and checks affected descendants. Incomplete attempts remain in history. A timeout or busy error gets one extra local try per invocation. Deterministic failures stop and require explicit resume. No billable provider exists. Future paid attempts would require authorization and receipt reconciliation before retry.

| Input edit | Affected stages |
|---|---|
| camera A | shot_a, assembly, qa |
| timing or voice pin | voice, animation, shot_a, shot_b, mix, subtitles, assembly, qa |
| caption | subtitles, assembly, qa |
| render samples | shot_a, shot_b, assembly, qa |
| model | geometry, animation, shot_a, shot_b, assembly, qa |

The plan derives expected hashes topologically. A corrupted upstream file also causes downstream revalidation. Matching content-addressed bytes need no overwrite. Unpinned source edits fail validation. Only deliberate repinning can change inputs. The approval history is retained separately from the latest stage snapshot.

### Implementation version limitation

The fixture uses explicit stage versions, expected JSON payload hashes, configuration digests, input hashes and Python version information. A changed payload invalidates its dependent plans. Handler source code is not automatically fingerprinted. A behavior-only edit that leaves the expected JSON unchanged can reuse earlier output. Before introducing production media handlers, require a reliable implementation fingerprint or enforced version bump with compatibility and stale-cache tests.

## Tools and skill boundary

tools.py runs argument arrays with local file protocols, private working directories, reduced environment, return code logs and bounded execution. Reserve 128 MiB plus a 16 MiB margin for the smoke test. Only a trusted developer-selected script whose path and hash are allowlisted is executable. Blender uses factory startup and disabled file autoexecution. FFprobe checks frame count, dimensions and codec. FFmpeg fully decodes temporary outputs before atomic promotion to checksum filenames under media/. Scratch logs and the generated fixture source stay in the ignored workspace. The three-frame clip checks codecs only. See the [original proof](../experiments/render-proof/README.md) for animation and audio validation.

skills.py reads the pinned file explicitly and parses its specific JSON-quoted YAML scalar subset in memory, tolerating the leading LF. It checks name, description presence, A–F, 60 seconds, 185–210 words and six beats without returning the description or executing instructions. In this session the executor catalog listed four built-ins. The complete 45-entry available catalog had no in-this-town entry. This cannot distinguish runtime search roots from delimiter handling. Native invocation remains unverified. Do not remove the LF. Future agent skills may guide premise selection, narrative adaptation, storyboarding, visual direction and creative review after those tasks are defined. Keep validation, hashing, recovery, tool calls and technical QA deterministic. No new skill is necessary for this phase.

## Verification and limitations

    python3 -m unittest discover -v
    STORY_TOOLS=1 python3 -m unittest discover -v
    python3 -m tests.demo

The default suite skips the local binary integration. The second requires the Checkpoint B tools. Tests use temporary workspaces. Approval examples are disposable unit tests only. The demo terminates its own worker after promotion but before checkpointing. It prints JSON evidence of reuse and never records a decision.

Observed in Cloud with Python 3.12.14, Blender 4.3.2, FFmpeg/FFprobe 7.1.5, two-core quota and 8 GiB memory limit. The 50-test integration run took about 6.1 seconds and the isolated demo about 0.20 seconds. A smoke and synthetic workspace occupied about 2.4 MiB. No incremental spending. No production throughput inference.

The original renderer still lacks general partial-frame repair. Apply validated atomic promotion, per-frame decoding, configuration pinning and bounded retry to real shot jobs before scaling. The approval mechanism is local and scoped to this fixture. Cross-session storage, macOS execution, GPU, EEVEE, commercial voice and asset rights remain unverified. The owner confirmed viewing the earlier proof. That does not establish permanent retention. PROMPT-004 can address independent identity and design after owner authorization. The test dummy remains separate.
