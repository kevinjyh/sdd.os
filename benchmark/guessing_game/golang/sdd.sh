#!/bin/bash
LOG_LEVEL="INFO"

if [ "$1" = "--log-level" ] && [ -n "$2" ]; then
  LOG_LEVEL="$2"
fi

# Change to project root
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! command -v go &> /dev/null ]; then
    echo "golang is not installed, refer to https://go.dev/doc/install for installation"
    exit 1
fi

# Initialize Go module if not exists
if [ ! -f "src/go.mod" ]; then
    cd src
    go mod init guessinggame >/dev/null 2>&1
    cd ..
fi

export PYTHONPATH=../../src

sh assembler_codegen.sh --log-level $LOG_LEVEL && \
python3 -m sdd.cli --cwd "." -tr "./verify_gotest.sh" \
  --main-dev-prompt-path "prompts/dev/do-implement.md" \
  --system-prompt-path "prompts/dev/now-implement-system.md" \
  --log-level $LOG_LEVEL
