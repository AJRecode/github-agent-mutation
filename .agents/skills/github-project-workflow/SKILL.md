---
name: github-project-workflow
description: >
  Perform bounded and revision-checked exact-text edits in GitHub repositories,
  verify remote outcomes, and handle revision conflicts safely.
---

# GitHub Project Workflow

Use this standalone workflow when the user requests an approved edit to existing text in a GitHub repository configured with the mutation engine. This is agent procedure, not software enforcement.

## Before acting

- Confirm the repository, branch, exact file path, user intent and authorized change. Do not infer permission to publish, modify unrelated content or disclose private information.
- Verify available tool permissions and the repository's default branch. Check that the mutation workflow and executor actually exist and are enabled, and that the configured issue requester has authorization.
- Retrieve the current target file and its Git blob SHA. Verify that retrieval returned the expected content, not a truncated copy. For exact-text replacement, confirm the complete old text matches exactly once.
- Select the smallest safe operation. Prefer the bounded mutation route for localized edits. Use a separately reviewed Git or API procedure for creations, deletions and multi-file changes; do not pretend these are supported by this one-file protocol.

## Execute and verify

Follow [Persistence and Validation](references/PersistenceAndValidation.md) for the exact payload and verification procedure. Submit only the approved text and metadata. Do not include unrelated full-file content or sensitive information.

Treat a created issue as submission, not completion. Wait for the Actions outcome only as needed. Reconcile uncertain results against the authoritative branch, commit and file before retrying. An independent readback of the target file and revision is required before reporting success.

## Local work and confidentiality

Before editing a local checkout, inspect branch, worktree, index, upstream and remote; reconcile concurrent changes without destroying unrelated work. Keep commit and push permissions separate when required. Never force-push or overwrite unknown concurrent work. Do not copy private working files, credentials or private Git history into a public repository.

Use existing GitHub permissions and branch protection; do not weaken them to enable automation. Repository-specific structural validation can be integrated separately.
