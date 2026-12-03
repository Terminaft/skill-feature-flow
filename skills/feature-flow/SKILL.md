---
name: feature-flow
description: Use when the user starts or finishes an Orca feature, requests a feature/<name> worktree in the sidebar, asks for a full feature implementation and rollout through main, or asks to fix an already merged feature.
---

# Feature Flow

Keep `main` in the primary repository folder and make each feature visible as an Orca child worktree. Once the feature is implemented and verified, merge it into local `main` and remove its worktree and branch automatically. Publication (push and deployment) is offered afterwards and runs only on the user's choice, through the project's existing deployment process.

## Choose the mode

| Request | Outcome | Publication authorization |
| --- | --- | --- |
| `$feature-flow start <name>: <task>` | Create the child, implement, verify, merge into local `main`, remove the child and branch, then offer publication | None until the user picks a publication option |
| `$feature-flow start <name>` (no task) | Create the child and leave it for the work that follows; close it locally the same way once that work is implemented and verified | None until the user picks a publication option |
| `$feature-flow finish [name]` | Close locally if still open, then push, monitor deployment, delete the remote feature branch | This invocation authorizes that sequence for this feature |
| `$feature-flow run <name>: <task>` | Start, implement, verify, close locally, push, deploy | This invocation authorizes the complete sequence |

Natural-language requests can select the same modes. Automatic skill selection grants no publication permission. Explicit limits from the user win in every mode: “оставь на ревью” or “не мержи” keeps the child open after verification; “без пуша” stops after the local close even in `run`. Reuse existing authorization without asking again. Ask only for information or scope that cannot be established from the project and conversation.

## Execute

- For `start` or the beginning of `run`, read [start.md](references/start.md).
- When the implementation is verified, read [finish.md](references/finish.md). Its first part closes the feature locally; its second part publishes and runs only with publication authorization.
- Use the available `orca-cli` skill for the session's executable and current command guide. Create, reveal, and remove worktrees through Orca, so its sidebar stays consistent. Keep ownership in the current agent unless the user requests a handoff.
- Name every branch this flow creates `feature/<name>`, where `<name>` is a short kebab-case name, for example `feature/report-export`. This applies to large corrections too. Never use `feat/`, `fix/`, or Orca's default `Username/<name>`.
- Use `feat: {text}` for feature commits and `fix: {text}` for corrections, including merge commits. Describe the completed change in English by default, for example `feat: added report export`. If the project's applicable `AGENTS.md` specifies a commit-message language, use that language instead.

## After the feature is closed

The merged feature has no branch or worktree any more. Choose where follow-up work goes:

- **Directly on `main`** in the primary checkout, as a `fix:` commit, when the change corrects or adjusts the merged feature and stays local: one module or feature area, no new capability, no API, data-contract, schema, or migration change, no dependency or build-configuration change, and small enough to verify in one pass.
- **A new child worktree** on a `feature/<name>` branch when the change adds a capability, touches several modules or a shared layer (common/core code, DI graph, navigation, build logic), changes a contract, schema, or migration, updates dependencies, is a refactor, carries risk that deserves separate review or rollback, or the user asks for a branch.

Decide yourself and state the choice with its reason in one line; ask only when the change's scope is unknown. Work on `main` follows the same rules as a feature close: commit only this change, run the relevant checks, leave the commit local, and offer publication as described in finish.md.

## Resume reliably

Keep one checkpoint at `<absolute-git-common-dir>/feature-flow/<name>.json`, outside tracked project files. Record repository and full Orca worktree IDs, primary/child paths, branch, whether this flow created the child, mode, phase, initial main and remote SHAs, pre-existing unpublished main commits, last verified SHA, merge SHA, publication state (`not-offered`, `offered`, `declined`, `published`), published SHA, and deployment identity when known. Update after consequential steps. Saved state helps recovery; current Git/Orca/deployment state and the latest user instructions determine the next action.

Report the outcome, verification, merge SHA, cleanup state, and, when published, the published SHA and deployment result concisely.
