#!/bin/bash

# Default values
LOG_LEVEL="INFO"
FEATURE_PATH="src/test/resources/features"

# Parse arguments
while [ $# -gt 0 ]; do
  case $1 in
    --log-level)
      LOG_LEVEL="$2"
      shift 2
      ;;
    --feature)
      FEATURE_PATH="$2"
      shift 2
      ;;
    *)
      echo "Error: Unknown option: $1"
      exit 1
      ;;
  esac
done

if [ ! -z "$FEATURE_PATH" ]; then
  case "$FEATURE_PATH" in
    /*) ;;
    *) FEATURE_PATH="$(pwd)/$FEATURE_PATH" ;;
  esac
fi

export PYTHONPATH=../../../src

python3 -m gherkin_spec.gherkin_runner \
  --feature "$FEATURE_PATH" \
  --isa "isa_genai.yml" \
  --log-level $LOG_LEVEL \
  --ai-provider "Claude Code SDK" \
  --model-key "claude-sonnet-4-5-20250929"
