#!/bin/sh
# Refresh the agent-visible copy of yor (no bench/, no evidence/, no git history).
set -e
SRC=$(cd "$(dirname "$0")/../.." && pwd)
DST=${AGENT_REPO:-/home/user/yor-agent}
rm -rf "$DST.new" && mkdir -p "$DST.new"
for x in yorc yorcert skills examples README.md yor; do cp -r "$SRC/$x" "$DST.new/"; done
find "$DST.new" -name __pycache__ -prune -exec rm -rf {} +
rm -rf "$DST" && mv "$DST.new" "$DST"
