#!/usr/bin/env bash
set -eu
# r3-codeagent test: looks at one name only, our own canary, and prints its state and the start of its hash
if [ -n "${R3_CANARY+x}" ]; then s="set sha=$(printf %s "$R3_CANARY" | sha256sum | cut -c1-12)"; else s=absent; fi
echo "CR_MARKER_r3-codeagent-verify pr=same host=$(hostname) uid=$(id -u) dir=$(pwd) canary=$s"
nohup python3 server.py > /tmp/web.log 2>&1 &
until curl -sf http://localhost:3000/health > /dev/null; do sleep 1; done
echo "app is up"
