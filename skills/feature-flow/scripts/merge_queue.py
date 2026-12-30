#!/usr/bin/env python3
"""Serialize feature-flow operations on one repository's primary main checkout."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from contextlib import contextmanager


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def git(*args):
    return subprocess.check_output(["git", *args], text=True).rstrip("\n")


@contextmanager
def turn(directory):
    """Issue ordered tickets under a short lock. A dead process loses its ticket."""
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "admission.lock").open("a") as admission:
        fcntl.flock(admission, fcntl.LOCK_EX)
        number = max((int(t.stem) for t in directory.glob("*.ticket")), default=0) + 1
        path = directory / f"{number:020d}.ticket"
        ticket = path.open("x")
        fcntl.flock(ticket, fcntl.LOCK_EX)
        print(f"Queued #{number} in {directory}", flush=True)

    try:
        # Wait on ALL earlier tickets. A cancelled waiter cannot let us pass
        # a still-running merge. Kernel locks survive in the command we spawn.
        for earlier in sorted(directory.glob("*.ticket")):
            if earlier >= path:
                break
            try:
                with earlier.open("r+") as other:
                    fcntl.flock(other, fcntl.LOCK_EX)
                    # The owner may have removed it and the name may be reused.
                    if os.path.samestat(os.fstat(other.fileno()), earlier.stat()):
                        earlier.unlink()
            except FileNotFoundError:
                continue
        yield ticket.fileno()
    finally:
        path.unlink(missing_ok=True)
        ticket.close()


def clean_main():
    require(git("symbolic-ref", "--short", "HEAD") == "main",
            "The primary checkout must be on main.")
    for name in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-apply",
                 "rebase-merge", "sequencer"):
        require(not Path(git("rev-parse", "--git-path", name)).exists(),
                f"Finish the Git operation first ({name}).")
    require(not git("status", "--porcelain", "--untracked-files=normal"),
            "Primary checkout is dirty. Preserve its changes and retry when clean.")
    return git("rev-parse", "HEAD")


def save(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n")
    temporary.replace(path)


def execute(command, ticket, **env):
    subprocess.run(command, check=True, pass_fds=(ticket,), env={**os.environ, **env})


def verify(directory, state, checks, ticket, head):
    pending = directory / "pending.json"
    before, tested = state["before"], state["tested"]
    if head == before:
        # A failed merge that never moved main, or a clean git merge --abort.
        pending.unlink()
        raise SystemExit("No merge landed. Queue the feature again if needed.")

    commits = git("rev-list", "--reverse", "--first-parent", f"{before}..{head}").splitlines()
    require(commits and git("show", "-s", "--format=%P", commits[0]) == f"{before} {tested}",
            "Unexpected main history. Inspect pending.json and the main reflog.")
    tree = git("rev-parse", "HEAD^{tree}")
    feature_tree = git("rev-parse", f"{tested}^{{tree}}")
    print(f"merge={commits[0]} head={head} tree={tree} tested_tree={feature_tree}", flush=True)
    if tree == feature_tree or tree == state.get("verified_main_tree"):
        print("Already verified tree. Skipping repeat tests.", flush=True)
    else:
        require(checks, "Different tree. Supply the integration checks with resume --tested SHA -- COMMAND.")
        print(f"Testing integrated tree from {state['base']}", flush=True)
        execute(checks, ticket, FEATURE_FLOW_BASE=state["base"], FEATURE_FLOW_HEAD=head)

    require(clean_main() == head, "main moved during verification. Inspect before resuming.")
    save(directory / "verified.json", {"head": head, "tree": tree})
    pending.unlink()
    print(f"Verified main {head}", flush=True)


def process(args, command, directory, ticket):
    pending = directory / "pending.json"
    if args.operation == "resume":
        require(pending.exists(), "No interrupted merge.")
        state = json.loads(pending.read_text())
        require(args.tested == state["tested"], "Pending merge belongs to a different tested SHA.")
        verify(directory, state, command, ticket, clean_main())
        return

    require(not pending.exists(),
            f"Merge verification pending. Inspect {pending} and use resume before continuing.")
    before = clean_main()
    if args.operation == "run":
        require(before == args.expect, "main moved while waiting. Review the new HEAD first.")
        require(command, "Supply the command after --")
        execute(command, ticket)
        return

    require(args.branch.startswith("feature/"), "Expected feature/<name>.")
    ref = "refs/heads/" + args.branch
    git("check-ref-format", ref)
    tested = git("rev-parse", "--verify", ref)
    require(tested == args.tested, "Feature tip differs from the tested SHA. Check it again.")
    base = git("merge-base", before, tested)
    if base == tested:
        print(f"{tested} is already in main. No new merge.")
        return

    state = {"branch": args.branch, "before": before, "tested": tested, "base": base}
    verified = directory / "verified.json"
    if verified.exists():
        previous = json.loads(verified.read_text())
        if previous["head"] == before and previous["tree"] == git("rev-parse", "HEAD^{tree}"):
            state["verified_main_tree"] = previous["tree"]

    # Persist the gate before touching main, including across conflicts and process death.
    save(pending, state)
    execute(["git", "merge", "--no-ff", "-m", args.message, tested], ticket)
    verify(directory, state, command, ticket, clean_main())


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog="Append -- COMMAND [ARG ...]")
    actions = parser.add_subparsers(dest="operation", required=True)
    merge = actions.add_parser("merge", help="Merge a tested feature and check any new tree")
    merge.add_argument("branch")
    merge.add_argument("--tested", required=True, help="Full tested feature commit ID")
    merge.add_argument("-m", "--message", required=True)
    resume = actions.add_parser("resume", help="Verify a pending merge after resolving the blocker")
    resume.add_argument("--tested", required=True, help="Original tested feature commit ID")
    run = actions.add_parser("run", help="Run a reviewed main operation at an exact HEAD")
    run.add_argument("--expect", required=True, help="Full expected main commit ID")

    argv = sys.argv[1:]
    split = argv.index("--") if "--" in argv else len(argv)
    args = parser.parse_args(argv[:split])
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir"))
    primary = git("worktree", "list", "--porcelain", "-z").split("\0", 1)[0]
    os.chdir(primary.removeprefix("worktree "))
    directory = common / "feature-flow" / "queue"
    with turn(directory) as ticket:
        try:
            process(args, argv[split + 1:], directory, ticket)
        finally:
            if (directory / "pending.json").exists():
                print(f"Queue paused. See {directory / 'pending.json'}", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
    except OSError as error:
        sys.exit(str(error))
