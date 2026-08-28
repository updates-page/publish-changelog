#!/usr/bin/env python3
"""
Validates the workflow YAML this repo hands people, and the action itself.

Three findings in this repo's first review were the same shape: examples/
correct, README wrong, both describing one workflow. The example file is
checked in and the README is prose, so only one of them was ever exercised.
A fourth — a README block that was not valid YAML at all — turned up only
because a reviewer's comment prompted parsing them instead of reading them.
"""
import re
import sys
from pathlib import Path

import yaml

failures = []
def fail(msg): failures.append(msg)
def ok(msg): print(f"  ok   {msg}")

# ------------------------------------------------- every YAML block in the docs
readme = Path("README.md").read_text()
blocks = re.findall(r"```yaml\n(.*?)```", readme, re.S)
if not blocks:
    fail("README.md contains no ```yaml blocks — did the fence language change?")
for i, block in enumerate(blocks, 1):
    try:
        yaml.safe_load(block)
    except yaml.YAMLError as e:
        first = str(e).splitlines()[0]
        fail(f"README.md yaml block {i} is not valid YAML: {first}\n"
             f"       A copied workflow would fail to load. Common cause: an "
             f"unquoted scalar containing ': '.")
if len(blocks) and not any("yaml block" in f for f in failures):
    ok(f"all {len(blocks)} README yaml blocks parse")

examples = sorted(Path("examples").glob("*.yml"))
for path in examples:
    try:
        yaml.safe_load(path.read_text())
    except yaml.YAMLError as e:
        fail(f"{path} is not valid YAML: {str(e).splitlines()[0]}")
if examples and not any("examples/" in f for f in failures):
    ok(f"all {len(examples)} example workflows parse")

# -------------------------------------------- the docs agree with each other
docs = readme + "\n".join(p.read_text() for p in examples)

# A release can be published with no display name; a bare `.name` sends an
# empty title, which the action rejects when creating.
bare = [ln.strip() for ln in docs.splitlines()
        if "github.event.release.name" in ln and "tag_name" not in ln]
if bare:
    fail("release.name used without the `|| github.event.release.tag_name` fallback:\n" +
         "\n".join(f"         {b}" for b in bare))
else:
    ok("every release.name falls back to the tag")

# Markdown wrapped in <p> is not conversion; it publishes literal ** markers.
wrapped = [ln.strip() for ln in docs.splitlines()
           if re.search(r"<p>\s*\$\{\{\s*github\.event\.release\.body", ln)]
if wrapped:
    fail("a Markdown release body is wrapped in <p> rather than converted:\n" +
         "\n".join(f"         {w}" for w in wrapped))
else:
    ok("no release body is wrapped instead of converted")

# npx executes whatever is latest at run time, in the job holding the token.
unpinned = [ln.strip() for ln in docs.splitlines()
            if re.search(r"npx\s+(--yes\s+)?(?!.*@\d)[a-z@][\w@/-]*", ln) and "npx" in ln]
if unpinned:
    fail("an unpinned `npx` invocation — it runs whatever is latest, beside your token:\n" +
         "\n".join(f"         {u}" for u in unpinned))
else:
    ok("every npx invocation pins a version")

# ---------------------------------------------------------------- the action
action = yaml.safe_load(Path("action.yml").read_text())
for key in ("name", "description", "runs"):
    if key not in action:
        fail(f"action.yml is missing `{key}`")
if action.get("runs", {}).get("using") != "composite":
    fail("action.yml runs.using is not `composite`")

# GitHub evaluates ${{ }} in `run:` before bash, a backslash does not escape
# it, and a composite action has no `secrets` context — so an expression there
# is an unrecognized named value, not the literal text you meant to print.
# Comments inside the block count: they are part of the same string.
for step in action.get("runs", {}).get("steps", []):
    if "${{" in (step.get("run") or ""):
        fail("action.yml has a GitHub expression inside a `run:` block "
             "(comments count). Pass values through `env:` instead.")
if not any("run:" in f for f in failures):
    ok("no GitHub expressions inside run blocks")

# Declared inputs and env mappings must match in BOTH directions, across every
# step. One direction alone misses the worse bug: drop the mapping for `title`
# and the input keeps existing, keeps being documented, and is silently
# ignored at runtime. Collecting from one step also missed `cli-version`,
# which is mapped in the install step.
declared = set(action.get("inputs", {}))
mapped = set()
for step in action.get("runs", {}).get("steps", []):
    for value in step.get("env", {}).values():
        for name in re.findall(r"inputs\.([\w-]+)", str(value)):
            mapped.add(name)

undeclared = mapped - declared
unmapped = declared - mapped
if undeclared:
    fail(f"action.yml env maps inputs that are not declared: {', '.join(sorted(undeclared))}")
if unmapped:
    fail(f"declared inputs never reach the script: {', '.join(sorted(unmapped))}\n"
         f"       They are documented and accepted, then silently ignored.")
if not undeclared and not unmapped:
    ok(f"all {len(declared)} declared inputs are mapped, and vice versa")

print()
if failures:
    for f in failures:
        print(f"  FAIL {f}", file=sys.stderr)
    sys.exit(1)
print("Docs and action.yml are consistent.")
