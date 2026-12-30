# github-agent-mutation

<!-- Proposal-196 temporary mutation verification -->

Safe file mutations for AI-assisted GitHub workflows.

A small GitHub Actions workflow supporting direct dispatch and issue-triggered submission for bounded, revision-checked exact-text edits to existing files. It avoids asking an agent to reconstruct an entire file to change a small passage.

## Background

I developed this tool after encountering the risks of whole-file replacement in AI-assisted GitHub workflows. Over several months, I've used and refined the underlying mechanism across a variety of real-world knowledge-management and documentation use cases, addressing revision conflicts, unintended changes, ambiguous matches and formatting edge cases along the way.

The mutation engine has been refined through months of practical use. This repository packages that experience into a reusable, independently installable workflow.

## How it works

1. An authorized GitHub account dispatches the workflow on the default branch with the `mutation_request` JSON input, or opens an issue titled with the prefix `[agent-mutation]`, supplying the same JSON.
2. GitHub Actions checks the requester, checks out the current default branch and runs the Python executor.
3. The executor rejects stale revisions, empty or ambiguous matches, invalid paths and protected infrastructure. It changes only the unique old-text match and normalizes replacement whitespace.
4. Actions checks the diff, rejects no-op changes, commits and pushes without force, then records the commit in workflow history. Issue-based requests also receive a result comment and are closed on success.
5. The requester independently reads back the resulting file and revision.

## MCP compatibility and submission mechanisms

The mutation engine addresses the risks of whole-file replacement independently of the client or transport mechanism. Issue-based submission was introduced for clients that can create issues but cannot directly dispatch workflows.

GitHub's Actions API supports direct workflow dispatch. GitHub's official MCP server also offers workflow-triggering capabilities; availability depends on the client, toolset and authentication. Other clients, such as Claude Code, can use an appropriately configured GitHub MCP integration or authenticated GitHub CLI.

**Verified ChatGPT compatibility (December 29, 2026):** Configure a custom GitHub MCP integration with the Actions-specific endpoint `https://api.githubcopilot.com/mcp/x/actions`. The general endpoint and built-in ChatGPT GitHub integration did not expose the workflow-dispatch tool in testing. Selecting the Actions toolset made `actions_run_trigger` (method `run_workflow`), `actions_list`, `actions_get` and `get_job_logs` available. Toolset selection controls which operations are exposed; OAuth authorization separately controls whether those operations are permitted. The authenticated connection needs permission to dispatch workflows in the target repository; GitHub's `notifications` scope was not required.

A live ChatGPT session successfully dispatched the mutation workflow with `mutation_request`, verified workflow completion and the resulting commit, and independently read back the exact edited file. This demonstrates an end-to-end bounded mutation without an intermediary issue; compatibility may vary by client configuration and repository permissions.

Related upstream work: [GitHub MCP server PR #3232 — Add patch-safe exact file update tool](https://github.com/github/github-mcp-server/pull/3232) proposes native bounded exact-text editing.

Direct dispatch is preferred when available. Successful direct submissions create no issue; authorized direct runs that reach failure reporting create a diagnostic issue containing a run link and commit status, not the request payload. Unauthorized direct requests create no diagnostic issue. Issue-based submission remains a compatibility fallback and uses the same executor.

## Installation

Copy `.github/workflows/agent-mutation.yml` and `system/scripts/apply_mutation.py` into the target repository at those exact paths, commit them to its default branch, and enable GitHub Actions if necessary. In Settings → Secrets and variables → Actions → Variables, create a repository variable named `AGENT_MUTATION_AUTHORIZED_ACTOR` containing the GitHub login permitted to submit mutations. An empty variable rejects all requests. Ensure repository/organization policies permit the workflow token to write contents and issues. Test on a private repository first. Default-branch rules may block direct pushes.

## Request example

For direct dispatch, select **Run workflow** in GitHub Actions on the default branch and supply the raw JSON below as `mutation_request`. Alternatively, save the JSON as `mutation.json` and run:

```sh
gh workflow run agent-mutation.yml --ref main -f mutation_request="$(cat mutation.json)"
```

Replace `main` with the repository's default branch if different. The caller needs Actions write permission for API dispatch.

For issue-based submission, use issue title: `[agent-mutation] Example edit`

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

The current protocol edits one existing file at a time; it cannot create/delete files or atomically update multiple files. It checks the target blob, not an exact branch-head lease; Actions serializes its own runs and normal non-force pushes reject divergent branch updates. A GitHub issue is an audit trail, **not a private payload channel in a public repository**. Never put credentials or sensitive content in an issue or workflow input; workflow logs and metadata may also be visible in public repositories. Actor authorization is a repository-level gate; it does not establish human approval of each proposed change. Review inputs and results independently. If workflow reporting fails, reconcile actual branch state before retrying. The standalone package does not include a repository-specific structural validator.

**Notification noise:** Issue-based submissions create issue comments for auditing, which can generate unwanted email notifications during frequent use. Direct dispatch avoids success issues; cancellations or infrastructure failures may prevent diagnostic issue creation, so check workflow history.

For agent guidance, see [GitHub Project Workflow](.agents/skills/github-project-workflow/SKILL.md) and [Persistence and Validation](.agents/skills/github-project-workflow/references/PersistenceAndValidation.md).

License: see [LICENSE](LICENSE).
