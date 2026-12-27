# Persistence and Validation

## Bounded mutation procedure

This engine supports only operation `replace_exact` with numeric `version: 1`, fields `path`, `expected_blob_sha`, `old` and `new`. See the [README](../../../../README.md) for installation and example. The path is relative to the default-branch checkout. The expected SHA is the target file's Git blob SHA, not a commit SHA. Old text must be nonempty and match exactly once. Insertion uses an existing unique anchor plus the inserted text; deletion uses a unique phrase with surrounding context and leaves the desired remainder.

1. Confirm user authorization, current source revision, exact match, intended replacement, repository/branch and appropriate verification. Any missing prerequisite blocks execution.
2. Serialize the exact request as a JSON object, not prose or a Markdown code block. Parse the serialized payload and verify field types, revision and approved contents before submission.
3. Open an issue whose title begins `[agent-mutation]` under the configured authorized account. The issue body may be visible to others; exclude secrets and sensitive content.
4. Check GitHub Actions workflow status and result comment. The engine checks the blob SHA, unique replacement and protected paths. Replacement trailing spaces and EOF blank lines are normalized; untouched text remains intact. The workflow runs `git diff --check` and rejects a no-op before committing and pushing. No force push.
5. Independently retrieve the committed target, compare its exact intended text and blob hash, and confirm the branch state. Record success, commit SHA and any limitations.

## Revision and recovery rules

A stale SHA or incorrect occurrence count must be rejected without modifying the target. Do not blindly resubmit. Fetch the current version, re-evaluate the approved change against the source, and obtain approval if the requested intent or scope changes. If the status is uncertain, inspect the branch and issue before retrying; failed reporting does not establish that a push failed. An issue edit does not necessarily retrigger a workflow configured for issue creation.

For a whole-file update, use another reviewed method only after verifying complete source coverage, expected revision, preservation of unrelated content and remote readback. This engine currently supports a single file per request, and its concurrency checks do not promise a branch-wide compare-and-swap. Do not change branch protections or use a force push to resolve a rejection.

## Validation and limitations

Run the existing regression tests from the repository root. GitHub Actions logs show job and step status and timing; no separate metrics system is required. Repository-specific structural validation is not included in this standalone release. Agent instructions cannot enforce the host's tool selection or per-change approval; the workflow's authorized-account check and Python guards are executable checks. The requester must still verify the outcome.
