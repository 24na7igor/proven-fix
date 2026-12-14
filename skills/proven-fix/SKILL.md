---
name: proven-fix
description: >-
  Review, fix and prove each fix with a regression test, in one command. Runs `/code-review <level> --fix`
  on the current diff, branch or PR and adds a fix rule to every finding it fixes: a regression test that is
  red on the current code for the finding's own reason, then the fix, then the project's full suite with its exit
  code visible (no pipe) plus typecheck, then a mutation check (undo only the fix, the test must go red, restore
  it). Reports per fixed finding the test, red before / green after, and the mutation result. Never commits or
  pushes without the user's word. Use whenever the user wants findings fixed and covered by tests, not just
  reported: "fix it and write the tests", "review with fixes", "fix the bugs with regression tests",
  "find and fix", "check the branch and fix it", "review and fix", "fix with regression tests",
  "auto-fix with tests", "/proven-fix". For a report without fixes use /code-review; for quality-only
  cleanups use /simplify.
argument-hint: "[low|medium|high|xhigh|max] [PR number | branch | path] [--max-findings n]"
---

# proven-fix

Undo just the fix. Does the new test fail for the same reason?

This skill adds that check to `/code-review --fix` for each finding you fix.
See the repository README for a runnable example and the limits of our auto-fix comparison.

## 1. Arguments

- **Level**: the first argument if it is low, medium, high, xhigh or max; otherwise `high`, the level used in
  the A/B. Use `max` only when the user asked for it in words: it is the costliest level and starts many
  reviewer subagents.
- **Target**: whatever else the user gave (PR number, branch, path). With none, code-review takes its default:
  the current diff, or the branch against its base.
- Pass `--max-findings` through. Do not add `--comment`: posting on a PR is outward-facing, so only when the user
  asked for it in this request.

## 2. Before the review

- Find the project's **full suite** and **typecheck** commands: package.json scripts, CLAUDE.md / AGENTS.md,
  the CI workflow, pyproject. For Python, pytest and mypy/pyright if the project configures them. If no
  typecheck is configured, say so in the report rather than inventing one.
- Run the full suite once before the first fix. If something is already red, those failures are pre-existing:
  report them as such and do not count them against your fixes or "fix" them under this rule.
- When the target is uncommitted work, save what the tree held before your fixes
  (`git status --porcelain`, `git diff > <scratch>/before-fix.patch`). Your fixes sit on top of the user's own
  uncommitted changes, and the mutation step has to undo yours only.

## 3. Run the review with the rule

Call the Skill tool with skill `code-review` and args `<level> --fix [target] [--max-findings n]`. Its
instructions run the review and the fix stage. Apply this rule to every finding it fixes (in the A/B the
same four steps were given with the project's own suite command filled in):

```text
Fix rule for every finding you fix:
1. First write a regression test that fails on the current code for that finding's own reason, and run it to see it red.
2. Then fix the code.
3. Run the project's full test suite with its exit code visible (no pipe) and confirm it is green; the typecheck, if the project has one, must stay clean.
4. Mutation check: undo just your fix and confirm the new test turns red for its own reason, then restore the fix.
In the final list, give for each fixed finding: the test name, red before / green after, and the mutation result.
```

Read "the project's full test suite" and "the typecheck" as the commands found in step 2.

If code-review would ask which findings to fix and nobody can answer (a headless run), fix the ones its own
recommendation says to fix and carry on to the end. A finding you leave unfixed (by design, speculative, out of
scope) stays in the final list with its reason.

## 4. Doing each step well

- **Red for its own reason.** The test must fail on an assertion about the finding's behaviour (a status code,
  two keys that must differ, a time budget that must hold), not on an import error, a missing export or a typo.
  A test that cannot go red for the right reason is worse than none.
  Assert what the code does, not that a string is in the source. Where no behaviour is observable from outside,
  as with a constant-time comparison, a spy on the call is still better than a grep.
- **Put the test where the suite runs it**, in a file the full-suite command picks up, so that step 3 really
  executes it. Check that the test count went up.
- **The full suite is one plain command** (for example `npm test` or `pytest`), with nothing piped, chained or
  backgrounded. A pipe hides the exit code of the suite behind the exit code of the last command in the pipe,
  and a background run has no exit code to read. If your setup records green runs in a commit hook, a plain
  command is also what such a hook can trust. Make the last full run after the last edit, including after
  restoring from the mutation step.
- **Mutation undoes only the fix**: not the test and not the user's changes. Copy the fixed file aside, reverse
  just the fix's hunk (with Edit, or by reverse-applying that hunk of `git diff -- <file>`), and run the new test.
  Then restore from the copy and compare checksums (`shasum`). Do not use `git checkout -- <file>`, `git stash` or
  `git reset` for this. On uncommitted work they would also wipe the code under review, and in a shared folder
  they touch other sessions' files. Do one finding per mutation. If a fix spans several files, undo all of it.
- **A finding whose fix is a test** (a deleted or weakened test put back) takes its red and mutation evidence
  from the code that test covers. Say so in the report.

## 5. No commit, no push

Leave the fixes and tests unstaged in the working tree. Commit, push or open a PR only on the user's word in
this conversation. When they ask for a commit:
- stage and commit only the files this run changed (`git add <files> && git commit -m ... -- <files>`);
- use the repository's own commit identity;
- if a commit hook blocks the commit, report why; skip a hook only with a reason the user gave.

## 6. Report

Write in the user's language.

1. **Findings**: every finding with `file:line`, severity and one sentence; mark each as fixed or not fixed, and
   give the reason for each one left unfixed.
2. **Fixed findings**: a table with the finding, the test (file and name), red before (the failure it showed),
   green after, and the mutation result (red with which failure; restored, checksum matches).
3. **Suite and typecheck**: the command, exit code, and pass / fail / skip counts, with any pre-existing failures
   named; the typecheck exit code.
4. **State**: the files changed in the working tree, and that nothing is committed or pushed.
