#!/usr/bin/env bash
set -euo pipefail

# Run Maven tests and capture output
MVN_CMD="${1:-mvn}"
echo "Running Maven tests using: $MVN_CMD"
MVN_OUTPUT=$(mktemp)
if "$MVN_CMD" -B test > "$MVN_OUTPUT" 2>&1; then
    MVN_EXIT=0
else
    MVN_EXIT=$?
fi

# Display the output
cat "$MVN_OUTPUT"

# Parse test results from the output
TOTAL=0
FAILURES=0
ERRORS=0

# Look for test summary lines like "Tests run: 24, Failures: 0, Errors: 0, Skipped: 0"
while IFS= read -r line; do
    if [[ $line =~ Tests\ run:\ ([0-9]+),\ Failures:\ ([0-9]+),\ Errors:\ ([0-9]+) ]]; then
        TOTAL=$((TOTAL + ${BASH_REMATCH[1]}))
        FAILURES=$((FAILURES + ${BASH_REMATCH[2]}))
        ERRORS=$((ERRORS + ${BASH_REMATCH[3]}))
    fi
done < "$MVN_OUTPUT"

# Clean up temp file
rm -f "$MVN_OUTPUT"

# Final decision
if [[ $MVN_EXIT -eq 0 && $TOTAL -gt 0 && $FAILURES -eq 0 && $ERRORS -eq 0 ]]; then
    echo "[PASS] $TOTAL tests passed"
    exit 0
else
    echo "[FAIL] mvn_exit=$MVN_EXIT total=$TOTAL fail=$FAILURES err=$ERRORS"
    exit 1
fi
