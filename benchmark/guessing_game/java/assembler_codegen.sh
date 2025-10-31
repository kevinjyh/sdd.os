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

export PYTHONPATH=../../src

python3 -m gherkin_spec.gherkin_runner \
  -d "$FEATURE_PATH" \
  --isa "isa_codegen.yml" \
  --log-level $LOG_LEVEL \
  --executor-kwargs \
    app_pkg_path="tw.waterballsa.bddworkshop" \
    repo_subpkg_path="repository" \
    entity_subpkg_path="entity" \
    stepdef_pkg_path="stepdefs" \
    api_yaml_path="spec/api/api.yml" \
    entity_specs_path="spec/entities" \
    test_root_path="src/test/java" \
    api_subpkg="api" \
    entity_setup_subpkg="given" \
    entity_validate_subpkg="then" \
    step_fake_delay_sec=0