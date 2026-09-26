#!/usr/bin/env bash
set -euo pipefail
agentcore add memory --name ComprehensiveAgentMemory --strategies SEMANTIC,SUMMARIZATION,USER_PREFERENCE
agentcore deploy
