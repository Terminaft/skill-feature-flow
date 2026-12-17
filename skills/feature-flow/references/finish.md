# Close, publish, and clean up the feature

Part A runs automatically once the feature is implemented and verified. Part B runs only with publication authorization: `finish`, `run`, or the user's choice of a publication option offered at the end of Part A.

## A. Close locally

1. Match the feature to the checkpoint, actual Git branch, and child path from `git worktree list --porcelain`. When Orca is installed, also resolve the full Orca ID of a remaining child. From a child checkout use that child. From primary use the named feature or the single unambiguous feature for this task. Resolve ambiguity before merging or deleting anything. If the user asked to keep the child for review, stop here. On resumption, verify completed steps against Git. If the recorded merge is already in `main` and the child is gone, continue with branch cleanup and verification.

2. Review the feature diff and run the project's relevant checks and affected user scenario in the child. Stage only this task's changes. Commit with `feat:` or `fix:` and describe the completed change using the commit-language rule in `SKILL.md`. Record the tested feature SHA. Preserve unrelated or unfinished work rather than sweeping it into the commit or removing it during cleanup.

3. Inspect primary. It must be on `main`; if it is on another branch, or `main` is checked out in no worktree, stop and ask how to proceed instead of switching branches. Preserve unrelated working files and stop if the merge would overwrite them. Fast-forward local `main` from its remote only when that is a clean fast-forward; never reset or rewrite local commits.

4. Merge the feature **into `main`** in the primary checkout, preserving ancestry and the required commit format, for example:

   ```text
   git -C <primaryPath> merge --no-ff -m "feat: added report export" feature/<name>
   ```

   Adapt the description to the actual change; use `fix:` for a correction merge. Never merge `main` into the feature. Resolve mechanical conflicts in primary and rerun the relevant checks on the integrated result. Stop and ask when a conflict requires choosing between competing behavior. Record the merge SHA in the checkpoint.

5. Leave the working copy as the project requires before removing it: follow the project's `AGENTS.md` (for example, stop the child's build daemons) and remove only this task's expendable temporary artifacts.

6. Remove both the child and its local branch when this flow created the child or the user authorized cleanup. Confirm first that the feature tip is an ancestor of local `main` and any remaining child has no uncommitted or untracked work. Run cleanup from the primary checkout.

   - **With Orca installed.** Run `ORCA worktree rm --worktree id:<childWorktreeId> --delete-branch --json`. Use documented repository archive hooks when required. If Orca cannot remove the child, diagnose the error and preserve the worktree until Orca can remove it safely.
   - **With Orca absent.** Run `git -C "<primaryPath>" worktree remove "<childPath>"` for the verified Git worktree.

   Once the child is gone, check whether the local branch still exists. If it does, recheck that its current tip is in local `main` and run `git -C "<primaryPath>" branch -d "<featureBranch>"` using the exact branch name. Use safe removal without `--force` or `-D`. Leave other worktrees in place and report them.

   A child this flow created that ended with no commits and no changes (the task was cancelled) is removed the same way.

7. Verify that the primary checkout is on `main` and contains the merge. Confirm the child is absent from `git worktree list`, the directory is gone, and the local branch ref is absent. When Orca is installed, confirm the child is absent from its worktree list too. Briefly recheck if filesystem cleanup is still settling. If either deletion is incomplete, report the exact blocker and keep the checkpoint so `finish` can resume cleanup without repeating the merge.

8. Report the merge SHA, checks, and cleanup state. Then, unless `finish`/`run` already authorized publication or the user asked not to push, offer publication as a choice, worded in the user's language. Use the session's structured question tool when available, otherwise a short numbered list:

   1. Push `main` and follow the deployment (name the pipeline found in step 9 when known)
   2. Push `main` only
   3. Keep it local for now

   Before offering, read the rollout configuration (step 9) to learn whether a push to `main` triggers deployment by itself. List every outgoing commit beyond this feature (step 10) in the offer, so the choice covers them. Omit option 1 when the project has no deployment path. Omit option 2 when a push to `main` deploys automatically, because there it cannot happen without a deployment; option 1 then states that the push deploys. Record the offer in the checkpoint as `offered`, then `published` or `declined`. A declined offer is not repeated for the same commits unless the user brings it up. Delete the checkpoint after a decline or a completed Part B once local cleanup is resolved.

## B. Publish (only with authorization)

9. Read the repository's existing rollout configuration. Identify the production workflow/provider, trigger, active deployment, and available smoke/release checks. Wait for a previous deployment before publishing the next one. If the project has no defined deployment path, say so; do not invent a new pipeline or change production configuration as part of this skill.

10. Fetch the publication remote and compare the **entire** outgoing history of `main` with the authorized scope. Pre-existing unrelated unpublished commits also go out with a push of `main`: identify them before publication and obtain approval only if existing authorization does not cover them. Resolve divergence without force-pushing or resetting away local work; if integrating remote changes alters the tested content, rerun the relevant checks.

11. Push `main` explicitly to the established publication remote, normally `git -C <primaryPath> push origin main`. Verify the actual remote `main` contains the merge and save its SHA. A non-fast-forward rejection requires refreshing and reviewing current main, then re-verifying the integrated changes; never override it. Create a PR only if the user explicitly requested one.

12. When push triggers deployment, monitor that deployment instead of launching a second one. When the documented process needs a manual trigger, trigger it for the recorded commit using existing authorization. Prefer available provider/GitHub tools, with the project's CLI as a fallback. For GitHub Actions, select the actual production workflow and match its `headSha` to the published SHA; “latest successful run” is insufficient. Skip this step when the user chose “push only”, which is offered only for projects where a push does not deploy.

13. Track the specific deployment to completion and check the affected application scenario through the project's existing smoke/release checks. Keep waits at most 60 seconds each and give concise updates during long operations. Required external approval, missing access, or an unavailable service remains an explicit pending step. Do not claim the app is deployed merely because Git accepted the push.

14. If deployment or the smoke check fails, diagnose the failing step. A transient failure may justify one unchanged retry after diagnosis. Otherwise fix it directly on `main` with a `fix:` commit (or a new child, by the rule in `SKILL.md`), verify, publish, and track the new SHA. Repeated identical failures require new evidence or the concrete external action; do not blindly retry or bypass protections.

15. If a remote feature branch exists, delete it only when its current tip is already included in published `main`. Protect against a concurrent update with an explicit lease, using the fetched remote feature SHA:

    ```text
    git -C <primaryPath> push --force-with-lease=refs/heads/feature/<name>:<remoteFeatureSha> origin :refs/heads/feature/<name>
    ```

    This lease deletes only the named feature ref; it never rewrites `main`. If the remote feature contains unpublished work, preserve it and report the remaining cleanup.

16. Report the published SHA, deployment result/link, checks, and remaining pending steps. Remove the checkpoint once publication and cleanup are both resolved.
