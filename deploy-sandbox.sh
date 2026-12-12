#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGENT_DIR="${SCRIPT_DIR}/tf-automation-agent"
ENV_FILE="${AGENT_DIR}/.env"
SBX_ENV_FILE="${SCRIPT_DIR}/sbxenv.yaml"
SANDBOX_NAME="${SANDBOX_NAME:-tf-adk-sbx}"
PORT="${PORT:-8000}"

ensure_env_file() {
  if [[ ! -f "${ENV_FILE}" ]]; then
    cp "${AGENT_DIR}/.env.example" "${ENV_FILE}"
  fi
  if grep -q "your_gemini_api_key_here" "${ENV_FILE}"; then
    read -rp "Enter your GOOGLE_API_KEY (from Google AI Studio): " API_KEY
    sed -i.bak "s|your_gemini_api_key_here|${API_KEY}|g" "${ENV_FILE}" && rm -f "${ENV_FILE}.bak"
  fi
}

ensure_sbx_cli() {
  if command -v sbx >/dev/null 2>&1; then
    return 0
  fi
  echo ""
  echo "Docker Sandboxes CLI ('sbx') is not installed."
  echo "  macOS: brew trust docker/tap && brew install docker/tap/sbx"
  echo "  Linux: curl -fsSL https://get.docker.com | sudo SBX=1 sh"
  exit 1
}

echo ""
echo "================================================================="
echo "  ADK Terraform Agent — Docker Sandboxes (sbx) Launcher (मराठी) "
echo "================================================================="
echo ""
echo "Select how to deploy this project:"
echo "  [1] Docker Sandbox (sbx Local microVM)    -> sbx create + private Docker engine (http://localhost:${PORT})"
echo "  [2] Docker Sandbox (sbx --cloud)          -> Remote Docker Cloud microVM + public URL"
echo "  [3] Declarative sbxenv.yaml               -> sbx env create (uses ./sbxenv.yaml)"
echo "  [4] Remove / Stop sbx Sandbox             -> sbx rm --force ${SANDBOX_NAME}"
echo "  [5] Standard Docker Compose               -> docker compose up --build -d"
echo "  [0] Cancel"
echo ""
read -rp "Choose an option (0-5): " CHOICE

case "${CHOICE}" in
  1)
    ensure_sbx_cli
    ensure_env_file
    sbx create --name "${SANDBOX_NAME}" --publish "${PORT}:8000" shell "${AGENT_DIR}"
    sbx exec "${SANDBOX_NAME}" -- docker compose up --build -d
    sbx port ls "${SANDBOX_NAME}"
    echo "Marathi ADK Agent is LIVE inside Docker Sandbox (sbx) at: http://localhost:${PORT}"
    ;;
  2)
    ensure_sbx_cli
    ensure_env_file
    sbx create --cloud --name "${SANDBOX_NAME}" shell "${AGENT_DIR}"
    sbx exec "${SANDBOX_NAME}" -- docker compose up --build -d
    sbx port publish --cloud "${SANDBOX_NAME}" 8000
    ;;
  3)
    ensure_sbx_cli
    ensure_env_file
    (
      cd "${SCRIPT_DIR}"
      sbx env plan "${SBX_ENV_FILE}"
      sbx env create "${SBX_ENV_FILE}"
      sbx exec terraform-adk-sbx -- docker compose up --build -d
      sbx port ls terraform-adk-sbx
    )
    echo "Declarative sbx sandbox is LIVE at: http://localhost:8000"
    ;;
  4)
    ensure_sbx_cli
    sbx rm --force "${SANDBOX_NAME}"
    ;;
  5)
    ensure_env_file
    (cd "${AGENT_DIR}" && docker compose up --build -d)
    echo "LIVE at: http://localhost:8000"
    ;;
  *)
    echo "Exited."
    ;;
esac
