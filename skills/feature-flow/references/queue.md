# Repository merge queue

Use the installed `scripts/merge_queue.py` from this skill. Set `QUEUE` to its absolute path. Run it from any worktree of the target repository. It finds the primary checkout and keeps FIFO tickets under the shared Git directory in `feature-flow/queue/`. Each repository has its own queue. Work in children stays parallel subject to the project's test isolation and resource limits.

## Submit a feature

1. Record the full commit ID and tree ID of the exact feature content that passed the required checks. Verify that staged changes, generated files or hooks did not change that content. Reuse an existing successful check for that tree when it covers the required scope. If evidence is missing, verify the child before joining the queue.
2. Choose a real, non-interactive check command for the integrated result. Include the affected scenario, project runner, isolation and any required full suites. Run independent steps in the order the project requires and propagate failures. For a diff-based selector, use the common ancestor supplied as `FEATURE_FLOW_BASE`, so both concurrent changes are in scope. `FEATURE_FLOW_HEAD` is the exact integrated commit. Both variables are set inside the check process.
3. Pass the tested commit, merge message and command in **one invocation**. For a project with an npm test script this might be

   ```sh
   python3 "$QUEUE" merge feature/report-export --tested "$tested_sha" \
     -m "feat: added report export" -- npm test
   ```

   A project that supports Composer's `test:changed` with an explicit base can use this check argument when appropriate, including its host runner when required.

   ```sh
   -- sh -ec 'composer run test:changed -- --base="$FEATURE_FLOW_BASE"'
   ```

The helper waits its turn, checks for a clean primary on `main`, verifies the feature tip and merges the pinned SHA with `--no-ff`. It keeps the turn until verification ends. Git tree IDs cover all tracked files, modes and submodule references. A match with the tested feature or the queue's verified pre-merge `main` skips the repeat run. A different tree runs the supplied checks once in primary, even on a conflict-free merge. Never replace checks with a no-op. Wait for the process to exit and record the result. A new commit ID alone requires no rerun.

## Other operations on main

For a fast-forward, a point fix in primary or an authorized push, use `run` with the full `main` SHA whose scope you reviewed. The helper rechecks it after waiting. If it changed, review the new state and authorization before retrying. Examples for a reviewed fast-forward and a separately authorized push are

```sh
python3 "$QUEUE" run --expect "$reviewed_main" -- git merge --ff-only "$reviewed_remote"
python3 "$QUEUE" run --expect "$approved_main" -- git push origin "$approved_main:refs/heads/main"
```

For a point fix prepare the patch outside primary and apply, test and commit it in one queued command. Keep unrelated files intact. If the command leaves changes, finish or recover the fix before the next queued operation. Never nest queue calls, run a background check or hold a turn while waiting for user input. Do not use `run` for feature merges.

## Failure and recovery

- A dirty primary, stale tip or wrong checkout stops the operation before merging. Preserve local work. Wait for its owner or coordinate the necessary fix.
- A conflict, failed check or interruption can leave `pending.json`. Further merges and publication through this queue stop. Keep the child, branch and checkpoint. Inspect the recorded branch, commits, Git status and history. Only the owner of the interrupted merge should resume it. Leave live tickets alone. The OS releases locks on exit and the next waiter retires abandoned tickets.
- Resolve mechanical conflicts in primary and commit the merge using the original message. Ask about competing behavior. For a failed integration test, diagnose it and commit any necessary correction on top of the pending merge. Run `python3 "$QUEUE" resume --tested "$tested_sha" -- <checks>` with the required command. Use the original tested feature SHA. The helper validates the original parents, compares trees and checks the current result. Resume does not merge again. A clean, already aborted attempt at the original HEAD clears the pending record and reports that the feature still needs to be queued.
- Never delete the pending record by hand or bypass the queue. After verification succeeds, resume cleanup and resubmit operations that stopped. On a missing helper or unsupported platform, preserve the work and report the dependency.
