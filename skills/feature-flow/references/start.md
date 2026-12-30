# Start a feature in the background

1. Resolve the repository from the requested project or current directory. Read its applicable instructions and discover the test and deployment entrypoints relevant to this task. Identify the primary checkout with Git and Orca metadata, not the currently highlighted sidebar row. Use the real IDs returned by `repo list`, `worktree list`, or `worktree current`. If the repository is not registered, register its existing primary folder through Orca.

2. Inspect primary branch, working changes, and local/remote history. Fetch the configured publication remote; use `origin` when that is the project's remote. Keep the primary checkout on `main`. When a fast-forward is appropriate, use the [queue](queue.md) with the reviewed main and remote SHAs. Recheck the base before creating the child. Preserve existing local changes and commits. If this adopts an implementation already in progress, move only that task's work into its child before returning the primary folder to `main`. Record pre-existing unpublished main commits so they cannot silently expand a later feature publication. Never reset or rewrite them to make the checkout look clean.

3. Choose a short kebab-case name from the task when the user did not supply one. The branch is always named `feature/<name>`, including for a large correction of a merged feature; never use `feat/`, `fix/`, or the Orca default `Username/<name>`. Validate it with `git check-ref-format --branch`. Check local branches, remote branches, and Orca worktrees for collisions. Resume an existing child only when it demonstrably belongs to this task; preserve unrelated branches and workspaces.

4. Use the resolved Orca executable to create the child under the **primary** checkout in the background. Replace `ORCA` with that executable and fill in the discovered values.

   ```text
   ORCA worktree create --repo id:<repoId> --name <name> --base-branch main --parent-worktree id:<primaryWorktreeId> --json
   ```

   The primary ID is the entire `<repoId>::<primaryPath>` value. Pass an explicit primary parent even when invoked from another feature. Orca lists the child in the sidebar automatically. Omit `--agent`. Add `--activate` only if the user explicitly asks to switch to the new workspace. Keep the repository's default setup policy. If setup must run explicitly, use `--setup run` because the legacy `--run-hooks` also switches workspaces.

5. Read the returned child ID and path. Orca may create a branch named `Username/<name>`. For this newly created child only, normalize the branch without overwriting an existing one:

   ```text
   git -C <childPath> branch -m feature/<name>
   ORCA worktree set --worktree id:<childWorktreeId> --display-name feature/<name> --workspace-status in-progress --comment "<feature goal>" --json
   ```

   Skip the rename if the actual branch already matches. Use the configured equivalent status if the project has customized its board columns. If Orca created a separate default branch (for example `Username/<name>`) instead of the one now checked out, delete it with `git branch -d` once it is confirmed to have no commits of its own.

6. Verify via `worktree show` or `worktree list` that the child is unarchived, has the expected branch and display name, and names the primary as its parent. Verify the primary still uses `main`. Create the checkpoint described in `SKILL.md` and mark the child as created by this flow.

7. Perform all implementation edits and checks in the returned **child path**, using explicit working directories or absolute paths. Target the returned child ID for Orca updates. Keep the child's Orca comment and status aligned with progress.

8. Once implementation and relevant checks are complete, continue to the finish reference and close the feature locally. Stop before closing only when the user asked to keep the child for review; then leave the verified result visible and set its status accordingly.
