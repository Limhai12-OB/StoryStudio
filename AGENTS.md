# StoryStudio operating instructions

Build toward one original, publish-ready short with mostly automated production. Read [A01–A15](docs/APPROVED_DECISIONS.md) and the [workflow](docs/PRODUCTION_WORKFLOW.md) before work. Keep approved decisions fixed. Document any verified blocker and obtain owner authorization for changes.

- Work only in the requested phase. Foundation scope ends at review. Require separate explicit authority for PROMPT-002, dependencies, commits, pushes, spending and publication. The owner publishes manually.
- Preserve user changes. Check branch, status and diff before and after work. Never reset a dirty checkout. Report paths, tests, failures, skipped checks, costs and remaining risks with evidence.
- Protect .agents/skills/in-this-town/SKILL.md byte for byte, including whitespace. Check SHA-256 against [the audit](docs/SKILL_AUDIT.md) and stop on drift. No edits, translations, replacement, deletion, duplication or redistribution. Treat source examples and identity as references only.
- Discover repository skills under .agents/skills/<name>/SKILL.md. Check YAML name and description and verify runtime availability separately. Never claim activation from a path alone. Resolve storytelling exceptions per the audit outside the source. Do not invent missing dependencies.
- Use Codex Web first. Prefer versioned manifests, Blender Python and FFmpeg for repeatable steps. Preserve approved inputs, validate outputs, resume only verified stages and record manual work honestly. Require owner review for creative changes, voice substitution, final cut and release.
- Keep incremental cost at $0. No paid calls, subscriptions or LFS activation without approval. Keep credentials in authorized secret storage outside Git, prompts, manifests and logs. Redact diagnostics.
- Use independent characters, sound and branding. Follow [asset policy](docs/ASSET_AND_LICENSING_POLICY.md) for rights, storage and release. Block unclear rights. Never publish a source bundle by default.
