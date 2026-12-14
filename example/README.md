# Example: a reproducible invoice-pricing fix

A small, deliberately constructed sample: one realistic boundary bug, one behavioral regression test, a minimal
fix, and an executable proof of the red / green / mutation cycle that the `/proven-fix` rule asks for.

Requirements: Python 3.7+ and its standard library, plus a POSIX shell. No packages, network or credentials.

## Run it

From this directory:

```sh
./proof.sh
python3 -m unittest discover -v
```

`./proof.sh` must exit 0. It shows the original 11 tests passing, the regression test failing for the stated
reason, all 12 tests passing after the fix, the same regression failing again with the fix undone, and all 12
passing after restoration. The second command runs the current suite directly. No type checker is configured.

## The finding

**Severity: medium.** The original tax calculation (`sample/before_pricing.py`) rounds with `ROUND_HALF_EVEN`,
but the module's stated contract is `ROUND_HALF_UP`. Exact half-cent ties round down when the retained cent is
even, which undercharges by one cent. The 11 original tests pass, so a green suite alone does not show the bug.

| Step | Exact amount |
| --- | ---: |
| Subtotal | 30.00 |
| Discount at 10% | 3.00 |
| Taxable net | 27.00 |
| Tax at 7.5%, before rounding | 2.025 |
| Original tax / total | 2.02 / 29.02 |
| Required tax / total | 2.03 / 29.03 |

Tax on 26.99 (2.02425) and on 27.01 (2.02575) is already correct under either policy, which is why the
neighboring tests hide the tie. `Decimal` alone does not fix it; the defect is the rounding mode.

The fix changes only the tax's rounding mode and removes the now-unused import. The rounding policy is a sample
business rule, not a jurisdiction-specific tax rule.

## The regression test

`tests.test_pricing.QuoteTests.test_tax_half_cent_after_discount_rounds_up` checks net, tax and total through the
public `quote()` function. On the old code it fails at the tax assertion, not at import or setup:

```text
AssertionError: Decimal('2.02') != Decimal('2.03')
```

## What the proof checks

`proof.sh` runs `scripts/proof.py`, which loads the original code and tests from `sample/`, the fixed code and
tests from the working tree, and runs real `unittest` results in fresh interpreters inside a scratch `.proof-*`
directory. It checks test counts, exit codes, the identity of the failing test and its exact assertion message.
Errors, skips, expected failures, unexpected successes and unrelated failures cannot pass. It also checks that
the code delta is only the rounding fix and the test delta only adds the regression test. The mutation step
reverses the fix hunks while leaving the tests unchanged, restores the fixed bytes in a `finally` block, and
compares SHA-256 before the last full run. The working files are never modified.

## Recorded execution

Output of `./proof.sh` from a clean clone, exit code 0:

<!-- proof-output:start -->
```text
Source: saved snapshots in sample/ (original code and tests)
BEFORE / original suite: exit=0, tests=11, failures=0, errors=0
RED / regression on old code: exit=1, tests=1, failures=1, errors=0
  tests.test_pricing.QuoteTests.test_tax_half_cent_after_discount_rounds_up
  AssertionError: Decimal('2.02') != Decimal('2.03')
RED / full suite on old code: exit=1, tests=12, failures=1, errors=0
  tests.test_pricing.QuoteTests.test_tax_half_cent_after_discount_rounds_up
  AssertionError: Decimal('2.02') != Decimal('2.03')
GREEN / full suite after fix: exit=0, tests=12, failures=0, errors=0
GREEN / regression after fix: exit=0, tests=1, failures=0, errors=0
MUTATION / fix undone: exit=1, tests=1, failures=1, errors=0
  tests.test_pricing.QuoteTests.test_tax_half_cent_after_discount_rounds_up
  AssertionError: Decimal('2.02') != Decimal('2.03')
RESTORE / pricing.py SHA-256 matches: df1309e2834d4f6d0b00bde4ce331fa6cd8744d9814edb868abee319ff35d412
RESTORED / full suite: exit=0, tests=12, failures=0, errors=0
PASS / red -> green -> mutation red -> restored green; checkout unchanged
```
<!-- proof-output:end -->

The evidence covers these inputs only. It does not show that every possible defect has been found.
