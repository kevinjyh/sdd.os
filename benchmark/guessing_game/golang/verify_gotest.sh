#!/bin/bash

# BDD Go Test Runner for SDD.os
# This script runs Go tests and outputs standardized [PASS] or [FAIL] format

# BDD test code base path is src/tests
TEST_BASE_PATH="src/tests"

# Run go test and capture output
GOTEST_OUTPUT=$(mktemp)
if cd "$TEST_BASE_PATH" && go test ./... -v -count=1 > "$GOTEST_OUTPUT" 2>&1; then
    GOTEST_EXIT=0
else
    GOTEST_EXIT=$?
fi

# Print test output
cat "$GOTEST_OUTPUT"

# Parse test statistics from go test output
PASS_COUNT=$(grep "^--- PASS:" "$GOTEST_OUTPUT" 2>/dev/null | wc -l)
FAIL_COUNT=$(grep "^--- FAIL:" "$GOTEST_OUTPUT" 2>/dev/null | wc -l)

# Trim whitespace and ensure counts are valid numbers
PASS_COUNT=$(echo "$PASS_COUNT" | tr -d ' ')
FAIL_COUNT=$(echo "$FAIL_COUNT" | tr -d ' ')
PASS_COUNT=${PASS_COUNT:-0}
FAIL_COUNT=${FAIL_COUNT:-0}
TOTAL=$((PASS_COUNT + FAIL_COUNT))

# If no test results found, check for build failures
if [ "$TOTAL" -eq 0 ]; then
    if grep -q "build failed" "$GOTEST_OUTPUT" 2>/dev/null; then
        TOTAL=1
        FAIL_COUNT=1
        ERRORS=1
    else
        TOTAL=0
        ERRORS=0
    fi
else
    ERRORS=0
fi

# Clean up temp file
rm -f "$GOTEST_OUTPUT"

# Output standardized format matching test_runner.py expectations
echo ""
if [ $GOTEST_EXIT -eq 0 ] && [ $TOTAL -gt 0 ]; then
    # Format: [PASS] $TOTAL tests passed
    echo "[PASS] $TOTAL tests passed"
    exit 0
else
    # Format: [FAIL] {language}_exit=$MVN_EXIT total=$TOTAL fail=$FAILURES err=$ERRORS
    echo "[FAIL] go_exit=$GOTEST_EXIT total=$TOTAL fail=$FAIL_COUNT err=$ERRORS"
    exit 1
fi
