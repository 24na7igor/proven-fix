# proven-fix

[![proof](https://github.com/24na7igor/proven-fix/actions/workflows/proof.yml/badge.svg)](https://github.com/24na7igor/proven-fix/actions/workflows/proof.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-d97757)

A Claude Code skill: every bug fix comes with a regression test that fails without it,
and the test is checked by undoing the fix.

![Rounding example: the new test fails with 2.02 instead of 2.03, passes after the fix, fails again when the fix is undone and passes once it is restored](docs/rounding-example.png)

## Quick start

```sh
git clone https://github.com/24na7igor/proven-fix.git && cd proven-fix
./example/proof.sh                                   # replay the check above, about a second
mkdir -p ~/.claude/skills && cp -R skills/proven-fix ~/.claude/skills/
```

Then run `/proven-fix` in Claude Code in a project with changes to review.

## Why

**Undo just the fix. Does the new test fail for the same reason?**

In the [rounding example](example/README.md), all 11 original tests pass even though the code rounds
the tax from 2.025 down to 2.02. The invoice calls for 2.03. Run the check from the repository root with a POSIX shell
and Python 3.7+ (standard library only).

```sh
./example/proof.sh
```

The new test fails on the tax amount. All 12 tests pass after the fix. The script leaves the test in place,
undoes the rounding change and checks for the same failure. It restores the fix, verifies the file checksum
and runs all 12 tests again. Everything runs in a scratch directory.

## The rule

`/proven-fix` is a [Claude Code skill](skills/proven-fix/SKILL.md) that runs the built-in
`/code-review <level> --fix`. You can also give this rule directly to your coding agent.

```text
Fix rule for every finding you fix:
1. First write a regression test that fails on the current code for that finding's own reason, and run it to see it red.
2. Then fix the code.
3. Run the project's full test suite with its exit code visible (no pipe) and confirm it is green; the typecheck, if the project has one, must stay clean.
4. Mutation check: undo just your fix and confirm the new test turns red for its own reason, then restore the fix.
In the final list, give for each fixed finding: the test name, red before / green after, and the mutation result.
```

Keep the new test and any unrelated edits intact. An import error doesn't count as reproducing a bug.
The skill asks the agent to leave changes uncommitted unless you request a commit.

## Install

Copy the skill folder into your Claude Code skills directory:

```sh
mkdir -p ~/.claude/skills
cp -R skills/proven-fix ~/.claude/skills/
```

Then, in a project with changes to review:

```text
/proven-fix            # level "high" by default
/proven-fix medium 123 # level and a PR number, branch or path
```

The skill requires Claude Code's built-in `/code-review`. The Python example runs on its own.

## What we measured on November 9, 2026

We compared only the auto-fix step on two branches of a private web app. We ran
`/code-review high --fix` with the rule and the project's test commands, and `/gstack-review` with its
own auto-fix. Both saw the same seeded bugs. An independent script ran probes to check whether the
fixes worked. It then restored one fixed source file at a time to its buggy version and ran the tests
each tool wrote. This counts files. The rule above asks the agent to undo each fix individually.

| | `/code-review high --fix` + rule | `/gstack-review` |
|---|---|---|
| Seeded defects found | 11 of 11 | 11 of 11 |
| Restored files that made a test fail | 7 of 7 | 6 of 7 |
| Independent probes passed in round 1 | 3 of 4 | 4 of 4 |
| Independent probes passed in round 2 | 4 of 4 | 4 of 4 |
| Wall time (both rounds) | 21.9 min | 34.2 min |

The difference on reversal came down to one file with no gstack test. Our fix missed the logout case
in round 1. A test can catch a reversal even when the fix covers only part of the bug.

gstack skipped its Codex pass in round 1 and the pass failed in round 2. We changed the review command
and the prompt together. We didn't run `/code-review high --fix` without the rule, so we can't isolate its
effect or rank the full workflows. The example lets you repeat the check. The private app and seeded
branches aren't included.

## Layout

- `skills/proven-fix/SKILL.md`: the skill.
- `example/`: the runnable sample and its proof script.
- `LICENSE`: MIT.

The skill's original evaluation cases referred to the private application and are not included.
