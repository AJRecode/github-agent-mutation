#!/usr/bin/env python3

import json
import os
import re
import subprocess
import sys
from pathlib import Path


RESULT_FILE = os.environ.get("MUTATION_RESULT_FILE")


def write_result(message: str) -> None:
    if RESULT_FILE:
        Path(RESULT_FILE).write_text(message.rstrip() + "\n", encoding="utf-8")


def fail(message: str) -> None:
    formatted = f"REJECTED: {message}"
    write_result(formatted)
    print(formatted, file=sys.stderr)
    raise SystemExit(1)


raw = os.environ.get("MUTATION_REQUEST_JSON")
if not raw:
    fail("MUTATION_REQUEST_JSON is empty.")

raw = raw.strip()
fenced = re.fullmatch(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```[ \t]*", raw, flags=re.DOTALL | re.IGNORECASE)
if fenced:
    raw = fenced.group(1)

try:
    request = json.loads(raw)
except json.JSONDecodeError as exc:
    fail(f"Issue body must be valid JSON: {exc}")

if not isinstance(request, dict):
    fail("Issue body must be a JSON object.")

if request.get("version") != 1:
    fail("Only request version 1 is supported.")

if request.get("operation") != "replace_exact":
    fail("Only operation 'replace_exact' is supported.")

path_value = request.get("path")
expected_sha = request.get("expected_blob_sha")
old = request.get("old")
new = request.get("new")

if not all(isinstance(v, str) for v in (path_value, expected_sha, old, new)):
    fail("'path', 'expected_blob_sha', 'old', and 'new' must all be strings.")

if not re.fullmatch(r"[0-9a-f]{40}", expected_sha):
    fail("'expected_blob_sha' must be a 40-character lowercase Git blob SHA.")

if not old:
    fail("'old' must not be empty.")

repo = Path.cwd().resolve()
target = (repo / path_value).resolve()

try:
    relative = target.relative_to(repo)
except ValueError:
    fail("Target path resolves outside the repository.")

if target == repo:
    fail("Target must be a file inside the repository.")

# The mutation mechanism may edit most repository files, but it may not rewrite
# the workflow or executor that define and enforce its own safety boundary.
protected_paths = {
    Path(".github/workflows/agent-mutation.yml"),
    Path("system/scripts/apply_mutation.py"),
}
if relative in protected_paths:
    fail(f"Protected mutation infrastructure may not modify itself: {relative}")

if not target.is_file():
    fail(f"Target does not exist or is not a regular file: {path_value}")

current_sha = subprocess.check_output(
    ["git", "hash-object", "--", str(relative)],
    text=True,
).strip()

if current_sha != expected_sha:
    fail(
        "Revision conflict. "
        f"Expected blob {expected_sha}; current blob is {current_sha}. "
        "No change was made."
    )

data = target.read_bytes()

# Normalize trailing whitespace in replacement text only.
new, normalized_lines = re.subn(
    r"[ \t]+(?=\r?$)", "", new, flags=re.MULTILINE
)

try:
    old_bytes = old.encode("utf-8")
    new_bytes = new.encode("utf-8")
except UnicodeEncodeError as exc:
    fail(f"Mutation text must be UTF-8 encodable: {exc}")

matches = data.count(old_bytes)
if matches != 1:
    fail(
        f"Expected exactly one occurrence of the old text; found {matches}. "
        "No change was made."
    )

updated = data.replace(old_bytes, new_bytes, 1)

# A replacement at the EOF boundary may accidentally add blank lines that
# git diff --check rejects. Normalize only this boundary, never unrelated text.
match_start = data.find(old_bytes)
remaining = data[match_start + len(old_bytes):]
eof_blank_lines_normalized = 0
if remaining.strip(b"\r\n") == b"" and (b"\n" in remaining or new_bytes.endswith(b"\n")):
    before = updated
    updated = updated.rstrip(b"\r\n") + b"\n"
    eof_blank_lines_normalized = max(0, before.count(b"\n") - updated.count(b"\n"))

target.write_bytes(updated)

new_sha = subprocess.check_output(
    ["git", "hash-object", "--", str(relative)],
    text=True,
).strip()

success = (
    "APPLIED: bounded mutation prepared successfully.\n"
    f"Trailing-whitespace lines normalized: {normalized_lines}\n"
    f"EOF blank lines normalized: {eof_blank_lines_normalized}\n"
    f"Path: {relative}\n"
    f"Previous blob: {current_sha}\n"
    f"Result blob: {new_sha}"
)
write_result(success)
print(success)
