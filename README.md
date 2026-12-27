# github-agent-mutation

Safe file mutations for AI-assisted GitHub workflows.

A small issue-triggered GitHub Actions workflow for bounded, revision-checked exact-text edits to existing files. It avoids asking an agent to reconstruct an entire file to change a small passage.

## Background

I developed this tool after encountering the risks of whole-file replacement in AI-assisted GitHub workflows. Over several months, I've used and refined the underlying mechanism across a variety of real-world knowledge-management and documentation use cases, addressing revision conflicts, unintended changes, ambiguous matches and formatting edge cases along the way.

The mutation engine has been refined through months of practical use. This repository packages that experience into a reusable, independently installable workflow.

## How it works

1. An authorized GitHub account opens an issue titled with the prefix `[agent-mutation]`, supplying the target path, expected Git blob SHA and exact old/new text.
2. GitHub Actions checks the requester, checks out the current default branch and runs the Python executor.
3. The executor rejects stale revisions, empty or ambiguous matches, invalid paths and protected infrastructure. It changes only the unique old-text match and normalizes replacement whitespace.
4. Actions checks the diff, rejects no-op changes, commits and pushes without force, then reports the result and commit SHA on the issue.
5. The requester independently reads back the resulting file and revision.

## Installation

Copy `.github/workflows/agent-mutation.yml` and `system/scripts/apply_mutation.py` into the target repository at those exact paths, commit them to its default branch, and enable GitHub Actions if necessary. In Settings → Secrets and variables → Actions → Variables, create a repository variable named `AGENT_MUTATION_AUTHORIZED_ACTOR` containing the GitHub login permitted to submit mutations. An empty variable rejects all requests. Ensure repository/organization policies permit the workflow token to write contents and issues. Test on a private repository first. Default-branch rules may block direct pushes.

## Request example

Issue title: `[agent-mutation] Example edit`

Issue body: raw JSON (not Markdown fences). Replace the example SHA with the actual blob SHA retrieved for your target file.

```json
{
  "version": 1,
  "operation": "replace_exact",
  "path": "example.md",
  "expected_blob_sha": "0000000000000000000000000000000000000000",
  "old": "Original sentence.",
  "new": "Updated sentence."
}
```

Locally, the current blob SHA is available with `git hash-object -- example.md`. A remote client can retrieve the file's blob SHA through the GitHub Contents API. A commit SHA is not a blob SHA.

## Tests

Run `python3 -m unittest system/scripts/tests/test_apply_mutation_whitespace.py` from the repository root. Python 3 and Git are required.

## Scope and caveats

The current protocol edits one existing file at a time; it cannot create/delete files or atomically update multiple files. It checks the target blob, not an exact branch-head lease; Actions serializes its own runs and normal non-force pushes reject divergent branch updates. A GitHub issue is an audit trail, **not a private payload channel in a public repository**. Never put credentials or sensitive content in an issue. Actor authorization is a repository-level gate; it does not establish human approval of each proposed change. Review inputs and results independently. If workflow reporting fails, reconcile actual branch state before retrying. The standalone package does not include a repository-specific structural validator.

**Notification noise:** Each mutation creates an issue comment for auditing, which can generate unwanted email notifications during frequent use.

For agent guidance, see [GitHub Project Workflow](.agents/skills/github-project-workflow/SKILL.md) and [Persistence and Validation](.agents/skills/github-project-workflow/references/PersistenceAndValidation.md).

License: see [LICENSE](LICENSE).
