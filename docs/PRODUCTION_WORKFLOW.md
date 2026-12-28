# One-video workflow proposal

1. Verify rights and budget. Create a versioned workspace with project settings. Obtain approval of one premise.
2. Use the protected methodology only within cleared permissions. Preserve raw output separately. Validate the [story contract](SKILL_AUDIT.md), then lock the reviewed English script.
3. Resolve canonical cast, locations and props. Obtain approval for new identities and the storyboard. Build provisional shot spans and a low-cost animation preview.
4. Approve the voice profile and take. Fit animation, camera, subtitles and mix to measured cues. Preview changes before committing render time. A provisional preview may precede voice production in PROMPT-007.
5. Render approved shots independently. Verify each segment before retiring disposable frames. Assemble with FFmpeg. Blender VSE is an optional reviewed exception for complex edits. Record any manual intervention and revalidate the export.
6. Run technical checks, owner playback and rights review. Lock the accepted master hash. Prepare four platform packages, collect separate release authorization and leave publication to the owner.

## State and recovery

Pending waits for inputs. Ready means prerequisites and rights checks pass. Running holds the single active stage lock. Successful work enters Review required for gated outputs or Completed for validated automatic results. Owner acceptance records Approved, followed by Completed after hash verification. Rejection or validation error enters Failed with evidence. Failed returns to Ready after correction and prerequisite checks. Never infer approval from a timeout.

Write attempts to distinct temporary paths and atomically promote validated outputs. Log attempts, tool versions, input hashes, output checksums and completed frame ranges after each shot. After interruption confirm the worker stopped, reconcile saved outputs and mark unfinished work Failed. Skip completed results only when dependencies, settings and hashes still match. Reuse valid frames. Retry a transient local failure once, then surface the cause. Never retry a potentially billable request without reconciling its receipt and authorization.

Keep previous approvals immutable. Fork revisions on changes and invalidate dependent approvals. A voice change invalidates timing, animation alignment, mix, subtitles, assembly and QA. A camera change affects its shot and downstream assembly and review. A caption metadata correction need not rerender frames. Never substitute a missing approved asset, script or voice automatically.
