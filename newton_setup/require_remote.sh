#!/usr/bin/env bash
# Source this before installing or running the simulation workload.
if [[ "$(hostname -s)" != "pop-os" ]]; then
  echo 'Run this workload on the linked pop-os host through T3 Code, per AGENTS.md.' >&2
  return 1
fi
