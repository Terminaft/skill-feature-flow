# feature-flow

A skill for Codex and Claude Code: every feature is built in its own Orca worktree and merges into `main` by itself once it is implemented.

The agent talks to you in the language you write in. Commands, branch names, and commits stay in English.

## How it works

1. `start <name>: <task>` creates an Orca child worktree on the `feature/<name>` branch and implements the task. The worktree appears in the sidebar. Your current chat stays selected unless you ask to switch.
2. After the checks the feature enters the repository's merge queue. It merges into local `main` with `--no-ff`. Once the result is verified, the worktree and branch are removed.
3. The skill then offers publication as a choice: push and deploy, push only (when a push does not deploy by itself), or keep it local.

The skill also works without an explicit call. It first decides what kind of request it is: a new feature (new functionality, several modules, contracts, dependencies, a refactor) goes through `feature/<name>`; a point fix (a bug, a text, a small adjustment in one module) goes straight to `main` as a `fix:` commit, with no branch or worktree. After a fix, a push is offered as a choice too.

Modes:

| Command | What it does |
| --- | --- |
| `start <name>: <task>` | Implementation, local merge, cleanup, publication offer |
| `start <name>` | Only creates the worktree; it is closed the same way after the work is done |
| `finish [name]` | Local merge if not done yet, then push, deployment, and removal of the remote branch |
| `run <name>: <task>` | Everything at once, including push and deployment |

Asking to leave the feature for review keeps the worktree without a merge; asking not to push cancels publication in any mode. Details are in [SKILL.md](skills/feature-flow/SKILL.md).

## Parallel worktrees

Each repository has a [FIFO merge queue](skills/feature-flow/references/queue.md) shared by its worktrees. Suppose A and B started from the same commit and passed their tests separately. When A merges first, its Git tree is unchanged, so the queue skips repeat tests. When B merges, the new A+B tree runs the relevant checks before another merge can start. If the result matches the tested feature or the previously verified main tree, the queue reuses that verification.

A conflict, failed integration check or interrupted merge pauses later merges and pushes until the owner resolves it and runs `resume`. The queue coordinates callers of this skill in one local repository. Other clones, direct Git commands and remote writers are outside its scope.

## Requirements

- Orca creates and removes its worktrees through its CLI. When Orca is absent, the skill can close an existing feature worktree with Git.
- The `orca-cli` skill supplies the command guide when available. Otherwise, Feature Flow reads `orca --help` if the executable is installed.
- A clean primary checkout on `main`, Git 2.35+ and Python 3.9+ with `fcntl` (Linux or macOS).

## Installation

### Codex

```sh
git clone https://github.com/Terminaft/skill-feature-flow.git ~/Projects/Skills/feature-flow
ln -s ~/Projects/Skills/feature-flow/skills/feature-flow ~/.codex/skills/feature-flow
```

Call: `$feature-flow start <name>: <task>`.

### Claude Code

```text
/plugin marketplace add Terminaft/skill-feature-flow
/plugin install feature-flow@feature-flow
```

The skill is picked up from the task description or called as `/feature-flow:feature-flow`.

## Updating

- Codex: `git -C ~/Projects/Skills/feature-flow pull`. The symlink points at the new version at once.
- Claude Code: `/plugin marketplace update feature-flow`, then `/plugin update feature-flow@feature-flow`. Claude Code caches a plugin by version, so raise `version` in `.claude-plugin/plugin.json` with every change to the skill.
- Codex and Claude Code sessions that are already running do not see the new version: start a new one.

## Layout

```text
skills/feature-flow/
  SKILL.md              modes, branch and commit rules, where fixes go
  references/start.md   creating the worktree
  references/finish.md  local close and publication
  references/queue.md   merge, recovery and publication commands
  scripts/merge_queue.py  shared queue and tree checks
  agents/openai.yaml    the skill card for Codex
.claude-plugin/         plugin and marketplace manifests for Claude Code
```

## Tests

Run `python3 -B -m unittest discover -s tests -v` from the repository root. Tests use disposable repositories.

## License

[MIT](LICENSE)
