#!/bin/bash
LOG_LEVEL="INFO"

if [ "$1" = "--log-level" ] && [ -n "$2" ]; then
  LOG_LEVEL="$2"
fi

export PYTHONPATH=../../../src

python3 -m sdd.cli --cwd "." -tr "../../../src/sdd/scripts/verify_mvn.sh" \
  --main-dev-prompt-path "prompts/dev/do-implement.md" \
  --system-prompt-path "prompts/dev/now-implement-system.md" \
  --log-level $LOG_LEVEL \
  --ai-provider "Claude Code SDK" \
  --model-key "claude-sonnet-4-5-20250929"
