# Changelog

## v0.1.0 — 2026-12-15

- `/proven-fix` skill for Claude Code: each fixed finding comes with a regression test that was red before the fix,
  a full test run with a visible exit code, and a mutation check that undoes only the fix.
- Runnable rounding example (`./example/proof.sh`, standard library only) and CI that replays it on Linux and macOS.
- README with the November 9, 2026 comparison against gstack's auto-fix, including where gstack did better.
