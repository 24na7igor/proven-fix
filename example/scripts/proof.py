"""Reproduce the finding in isolated copies, without changing the checkout."""

import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent.parent
TEST = "tests.test_pricing.QuoteTests.test_tax_half_cent_after_discount_rounds_up"
REASON = "AssertionError: Decimal('2.02') != Decimal('2.03')"
OLD_TAX = b"tax = (net * tax_rate).quantize(CENT, rounding=ROUND_HALF_EVEN)"
NEW_TAX = b"tax = (net * tax_rate).quantize(CENT, rounding=ROUND_HALF_UP)"

# Each phase runs in a new interpreter. JSON reports actual unittest outcomes;
# an import error or a different assertion cannot qualify as the expected red.
RUNNER = r'''
import json, sys, unittest
sys.path.insert(0, '.')
loader = unittest.TestLoader()
suite = (loader.discover('tests', top_level_dir='.') if sys.argv[1] == 'all'
         else loader.loadTestsFromName(sys.argv[1]))
result = unittest.TestResult()
suite.run(result)
print(json.dumps({
    'run': result.testsRun,
    'failures': [(test.id(), trace) for test, trace in result.failures],
    'errors': [(test.id(), trace) for test, trace in result.errors],
    'skipped': len(result.skipped),
    'expected_failures': len(result.expectedFailures),
    'unexpected_successes': len(result.unexpectedSuccesses),
}))
sys.exit(0 if result.wasSuccessful() else 1)
'''


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


@contextmanager
def scratch_directory():
    directory = Path(tempfile.mkdtemp(prefix=".proof-", dir=ROOT))
    try:
        yield directory
    finally:
        # Some managed workspaces allow file removal but deny rmdir. Avoid
        # TemporaryDirectory's recursive permission-repair retry in that case.
        retained = False
        for path in sorted(directory.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            if path.is_dir():
                try:
                    path.rmdir()
                except PermissionError:
                    retained = True
            else:
                path.unlink()
        try:
            directory.rmdir()
        except PermissionError:
            retained = True
        if retained:
            print("CLEANUP / sandbox denied rmdir; empty scratch directories retained", flush=True)


def run_tests(directory, label, count, red=False, target="all"):
    process = subprocess.run([sys.executable, "-I", "-B", "-c", RUNNER, target],
                             cwd=directory, capture_output=True, text=True, timeout=15)
    require(not process.stderr, f"{label}: unexpected stderr: {process.stderr}")
    result = json.loads(process.stdout)
    print(f"{label}: exit={process.returncode}, tests={result['run']}, "
          f"failures={len(result['failures'])}, errors={len(result['errors'])}", flush=True)
    require(result["run"] == count, f"{label}: wrong test count")
    require(not any(result[key] for key in
                    ("errors", "skipped", "expected_failures", "unexpected_successes")),
            f"{label}: errors/skips/unexpected results: {result}")
    require(process.returncode == (1 if red else 0), f"{label}: wrong exit code")
    if red:
        require(len(result["failures"]) == 1, f"{label}: expected exactly one failure")
        name, trace = result["failures"][0]
        require(name == TEST and trace.strip().splitlines()[-1] == REASON,
                f"{label}: failed for the wrong reason: {trace}")
        print(f"  {name}\n  {REASON}", flush=True)
    else:
        require(not result["failures"], f"{label}: unexpected failure")


def load_states():
    current = (ROOT / "pricing.py").read_bytes()
    tests = (ROOT / "tests/test_pricing.py").read_bytes()
    old = (ROOT / "sample/before_pricing.py").read_bytes()
    old_tests = (ROOT / "sample/before_tests.py").read_bytes()
    print("Source: saved snapshots in sample/ (original code and tests)", flush=True)

    require(old.count(OLD_TAX) == 1, "Expected one tax rounding expression")
    expected = old.replace(b"Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP",
                           b"Decimal, ROUND_HALF_UP").replace(OLD_TAX, NEW_TAX)
    require(expected == current, "Fix must change only tax rounding and its unused import")
    start = tests.index(b"    def test_tax_half_cent_after_discount_rounds_up")
    end = tests.index(b"    def test_discount_then_tax", start)
    require(tests[:start] + tests[end:] == old_tests,
            "Test change must add only the regression case")
    return old, old_tests, current, tests


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    old, old_tests, fixed, tests = load_states()
    # All writes remain inside the project; no checkout/reset/stash is used.
    with scratch_directory() as directory:
        source = directory / "pricing.py"
        test_dir = directory / "tests"
        test_dir.mkdir()
        (test_dir / "__init__.py").write_bytes(b"")
        test_file = test_dir / "test_pricing.py"
        source.write_bytes(old)
        test_file.write_bytes(old_tests)
        run_tests(directory, "BEFORE / original suite", 11)

        test_file.write_bytes(tests)
        run_tests(directory, "RED / regression on old code", 1, red=True, target=TEST)
        run_tests(directory, "RED / full suite on old code", 12, red=True)

        source.write_bytes(fixed)
        run_tests(directory, "GREEN / full suite after fix", 12)
        run_tests(directory, "GREEN / regression after fix", 1, target=TEST)

        backup = source.read_bytes()
        try:
            # Reverse just the two fix hunks. Keep every test byte unchanged.
            mutant = backup.replace(NEW_TAX, OLD_TAX).replace(
                b"Decimal, ROUND_HALF_UP", b"Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP")
            require(mutant == old, "Mutation does not exactly reverse the fix")
            source.write_bytes(mutant)
            require(test_file.read_bytes() == tests, "Mutation altered tests")
            run_tests(directory, "MUTATION / fix undone", 1, red=True, target=TEST)
        finally:
            source.write_bytes(backup)
        require(digest(source.read_bytes()) == digest(fixed), "Restoration checksum mismatch")
        print(f"RESTORE / pricing.py SHA-256 matches: {digest(fixed)}", flush=True)
        run_tests(directory, "RESTORED / full suite", 12)
    require((ROOT / "pricing.py").read_bytes() == fixed, "Working code changed")
    require((ROOT / "tests/test_pricing.py").read_bytes() == tests, "Working tests changed")
    print("PASS / red -> green -> mutation red -> restored green; checkout unchanged", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
        print(f"PROOF FAILED: {error}", file=sys.stderr)
        sys.exit(1)
