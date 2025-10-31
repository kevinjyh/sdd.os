#!/usr/bin/env bash
set -euo pipefail

# Run unittest and capture output
UNITTEST_OUTPUT=$(mktemp)
if python -m unittest tests.features.executors.test_executor.JsonTestCaseBasedCodeGenerator.test_all_json_cases > "$UNITTEST_OUTPUT" 2>&1; then
    UNITTEST_EXIT=0
else
    UNITTEST_EXIT=$?
fi

# Display the output
cat "$UNITTEST_OUTPUT"

# Parse test results from the output of unittest
TOTAL=0
FAILURES=0
ERRORS=0

# Check for "OK" at the end for success
if grep -q "OK" "$UNITTEST_OUTPUT" && [ "$UNITTEST_EXIT" -eq 0 ]; then
    # For unittest, if it's OK, we assume 1 test was run and passed.
    # This is a simplification, a more robust parser would count actual tests.
    TOTAL=1
    echo "[PASS] $TOTAL tests passed"
    exit 0
else
    # Look for failures/errors in unittest output
    if grep -q "FAIL:" "$UNITTEST_OUTPUT"; then
        FAILURES=1
    fi
    if grep -q "ERROR:" "$UNITTEST_OUTPUT"; then
        ERRORS=1
    fi
    # If either FAIL or ERROR, assume 1 test was run and failed/errored
    if [ "$FAILURES" -gt 0 ] || [ "$ERRORS" -gt 0 ]; then
        TOTAL=1
    fi

    echo "[FAIL] unittest_exit=$UNITTEST_EXIT total=$TOTAL fail=$FAILURES err=$ERRORS"
    exit 1
fi

# Clean up temp file
rm -f "$UNITTEST_OUTPUT"