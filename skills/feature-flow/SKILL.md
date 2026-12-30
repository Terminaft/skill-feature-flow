---
name: feature-flow
description: Use in repositories managed with Orca whenever the user asks, in any language, to implement or change code or to start, finish, merge, or ship a feature. Also use to finish existing feature worktrees when Orca is absent. A new feature or broad change gets a worktree on a branch prefixed with feature/ that is merged into main and removed after verification. A point fix is committed directly on main.
---

# Feature Flow

Keep `main` in the primary repository folder and create each feature as an Orca child worktree in the background. After verification, queue the merge into local `main`. Remove the worktree and branch automatically once the merged result is verified. Publication (push and deployment) is offered afterwards and runs only on the user's choice, through the project's existing deployment process.

Preserve the user's current workspace, tab, and keyboard focus throughout the flow, even when they are typing in another project. Only switch views when the user explicitly asks. If a task needs an Orca agent or terminal, launch it without `--focus` and use its handle to check progress.

## Language

Talk to the user in the language they write in. Work it out from their messages in this conversation and switch when they switch. This covers everything the user reads: questions, publication options, status notes, the final report.

Keep in English everything that is not addressed to the user: commands, file and branch names, checkpoint fields, and commit messages, which follow the commit rule below.

## Classify the request first

Before any work, decide which kind of change the request is. Explicit `$feature-flow start`/`run` or a request for a branch always means a feature.

- **New feature**: adds a capability or user-visible behaviour, touches several modules or a shared layer (common/core code, DI graph, navigation, build logic), changes an API, data contract, schema, or migration, updates dependencies, is a refactor, or carries risk that deserves separate review or rollback. It goes through a `feature/<name>` child worktree: follow the modes below.
- **Point fix**: corrects or adjusts existing behaviour within one module or feature area (a bug, a wrong text, a layout glitch, a small tweak of a merged feature), adds no capability, changes no contract, schema, dependency, or build configuration, and is small enough to verify in one pass. It goes directly on `main`, with no branch, worktree, or checkpoint: follow "Point fix on main" below.

Decide yourself and state the choice with its reason in one line; ask only when the scope is unknown. If a point fix turns out to need more than planned, stop before committing, say so, and move the work into a new feature worktree.

## Choose the mode

| Request | Outcome | Publication authorization |
| --- | --- | --- |
| `$feature-flow start <name>: <task>` | Create the child, implement, verify, merge into local `main`, remove the child and branch, then offer publication | None until the user picks a publication option |
| `$feature-flow start <name>` (no task) | Create the child and leave it for the work that follows; close it locally the same way once that work is implemented and verified | None until the user picks a publication option |
| `$feature-flow finish [name]` | Close locally if still open, then push, monitor deployment, delete the remote feature branch | This invocation authorizes that sequence for this feature |
| `$feature-flow run <name>: <task>` | Start, implement, verify, close locally, push, deploy | This invocation authorizes the complete sequence |

Natural-language requests can select the same modes. Automatic skill selection grants no publication permission. Explicit limits from the user win in every mode: a request to leave the feature for review or not to merge keeps the child open after verification; a request not to push stops after the local close even in `run`. Recognise these by meaning, in whatever language the user writes. Reuse existing authorization without asking again. Ask only for information or scope that cannot be established from the project and conversation.

## Execute

- Use the [repository merge queue](references/queue.md) for every feature merge, primary fast-forward, point fix on `main` and push. Run the bundled `scripts/merge_queue.py` with Python 3.9+ on Linux or macOS. Never bypass it with a direct merge or push. Each repository serializes its own merges and integration checks. Keep implementation and child checks outside the queue.
- Compare Git trees. Rerun tests after a merge only when the integrated tree differs from the verified content. A failed or interrupted merge blocks further merges and publication until recovery.
- For `start` or the beginning of `run`, read [start.md](references/start.md).
- When the implementation is verified, read [finish.md](references/finish.md). Its first part closes the feature locally; its second part publishes and runs only with publication authorization.
- Use the `orca-cli` skill for the session's executable and current command guide when it is available. Without that skill, find the `orca` executable on `PATH` and read `orca --help` and `orca worktree --help` before the first command. New feature worktrees require Orca. If Orca is absent, report the missing dependency when a new child is needed. When closing an existing feature worktree without Orca, follow the Git cleanup steps in [finish.md](references/finish.md). Keep ownership in the current agent unless the user requests a handoff.
- Name every branch this flow creates `feature/<name>`, where `<name>` is a short kebab-case name, for example `feature/report-export`. This applies to large corrections too. Never use `feat/`, `fix/`, or Orca's default `Username/<name>`.
- Name commits with the `commit-naming` skill when it is available. Without it: `feat: {text}` for new behaviour, `fix: {text}` for corrections, `docs: {text}` for documentation only, `chore: {text}` for maintenance without behaviour change; a merge commit takes the type of the merged work. Describe the completed change in English in the past tense, for example `feat: added report export`, unless the user or the project's instructions explicitly require another language; the type prefix stays English.

## Point fix on main

1. If the fix belongs to a feature whose worktree is still open, make it there and let that feature close as usual.
2. Otherwise work in the primary checkout. It must be on `main`; if it is on another branch, stop and ask instead of switching. Preserve unrelated working files and stop if the fix would touch them.
3. Follow [queue.md](references/queue.md) to apply the fix, run the relevant checks and the affected scenario, stage only this change, and commit it with `fix: {text}`. Leave the commit local.
4. Report the commit SHA and checks, then offer publication exactly as in step 8 of [finish.md](references/finish.md); a chosen option continues with its Part B.

## Resume reliably

Keep one checkpoint at `<absolute-git-common-dir>/feature-flow/<name>.json`, outside tracked project files. Record the repository and full Orca worktree IDs when available, primary/child paths, branch, whether this flow created the child, mode, phase, initial main and remote SHAs, pre-existing unpublished main commits, tested feature SHA and tree, merge SHA and tree, integration check outcome and last verified SHA, cleanup state, publication state (`not-offered`, `offered`, `declined`, `published`), published SHA, and deployment identity when known. Update after consequential steps. Saved state helps recovery; current Git/Orca/deployment state and the latest user instructions determine the next action.

Report the outcome, verification (including any test reuse), merge SHA, cleanup state, and, when published, the published SHA and deployment result concisely.
