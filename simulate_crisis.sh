#!/usr/bin/env bash
set -euo pipefail

# ANSI colour codes
RED='\033[1;31m'
YELLOW='\033[1;33m'
GREEN='\033[1;32m'
CYAN='\033[1;36m'
RESET='\033[0m'
BOLD='\033[1m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FORCE_CRISIS_FILE="${SCRIPT_DIR}/daemon/.force_crisis"

echo ""
echo -e "${RED}██████████████████████████████████████████████████████${RESET}"
echo -e "${RED}█                                                    █${RESET}"
echo -e "${RED}█   [SABOTAGE] Injecting fake critical disk anomaly  █${RESET}"
echo -e "${RED}█              to Node-A...                          █${RESET}"
echo -e "${RED}█                                                    █${RESET}"
echo -e "${RED}██████████████████████████████████████████████████████${RESET}"
echo ""

echo -e "${YELLOW}[*] Writing force-crisis trigger to: ${FORCE_CRISIS_FILE}${RESET}"
echo "FORCE_CRISIS=true" > "${FORCE_CRISIS_FILE}"
echo "injected_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "${FORCE_CRISIS_FILE}"
echo -e "${YELLOW}[*] .force_crisis file created — daemon will mock disk at 93%${RESET}"

echo ""
echo -e "${CYAN}${BOLD}┌──────────────────────────────────────────────────────┐${RESET}"
echo -e "${CYAN}${BOLD}│         CSPR-SENTINEL CRISIS SIMULATION STARTED      │${RESET}"
echo -e "${CYAN}${BOLD}└──────────────────────────────────────────────────────┘${RESET}"
echo ""
echo -e "${BOLD}Watch the Daemon logs — Phi-3 will detect the crisis and act autonomously!${RESET}"
echo ""
echo -e "  ${CYAN}[Daemon Log]${RESET}   → disk=93.0%  threshold exceeded!"
echo -e "  ${CYAN}[Ollama]${RESET}       → POSTing to Phi-3..."
echo -e "  ${CYAN}[Phi-3 Decision]${RESET} → {\"action\": \"TRIGGER_FAILOVER\", \"reason\": \"Disk space is critically full\"}"
echo -e "  ${CYAN}[x402]${RESET}         → On-chain payment started — generating deploy hash..."
echo -e "  ${CYAN}[Gateway]${RESET}      → .trigger_signal detected → docker compose up casper-node-b"
echo -e "  ${GREEN}[SUCCESS]${RESET}      → casper-node-b LIVE! x402 Payment Verified."
echo ""
echo -e "${YELLOW}[!] The daemon's next poll cycle will trigger within seconds.${RESET}"
echo -e "${YELLOW}[!] To reset the simulation: rm -f daemon/.force_crisis daemon/.trigger_signal${RESET}"
echo ""
