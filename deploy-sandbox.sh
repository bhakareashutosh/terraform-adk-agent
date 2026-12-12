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

choose_language() {
  echo ""
  echo "Choose default ADK chat language (all 3 agents also appear in the Web UI dropdown):"
  echo "  [1] Bilingual — Marathi (मराठी) + English [Default]"
  echo "  [2] Marathi Only (मराठी)"
  echo "  [3] English Only"
  read -rp "Select language (1-3) [Default: 1]: " LANG_CHOICE
  case "${LANG_CHOICE:-1}" in
    2) ADK_LANG="marathi" ;;
    3) ADK_LANG="english" ;;
    *) ADK_LANG="bilingual" ;;
  esac
  if grep -q "^ADK_CHAT_LANGUAGE=" "${ENV_FILE}" 2>/dev/null; then
    sed -i.bak "s|^ADK_CHAT_LANGUAGE=.*|ADK_CHAT_LANGUAGE=${ADK_LANG}|" "${ENV_FILE}" && rm -f "${ENV_FILE}.bak"
  else
    printf "\nADK_CHAT_LANGUAGE=%s\n" "${ADK_LANG}" >> "${ENV_FILE}"
  fi
}

ensure_sbx_ready() {
  local is_cloud="${1:-false}"
  if ! command -v sbx >/dev/null 2>&1; then
    echo ""
    echo "Docker Sandboxes CLI ('sbx') is not installed."
    echo "  macOS: brew trust docker/tap && brew install docker/tap/sbx"
    echo "  Linux: curl -fsSL https://get.docker.com | sudo SBX=1 sh"
    exit 1
  fi

  if [[ "${is_cloud}" != "true" ]]; then
    if ! sbx daemon status >/dev/null 2>&1; then
      echo "-> Starting local Docker Sandboxes daemon (sandboxd) in background..."
      sbx daemon start --detach --policy allow-all
      sleep 3
    fi
  fi

  if [[ "${is_cloud}" == "true" ]]; then
    if ! sbx --cloud ls >/dev/null 2>&1; then
      echo "-> One-time Docker Account sign-in required (opens browser)..."
      sbx --cloud login
    fi
  else
    if ! sbx ls >/dev/null 2>&1; then
      echo "-> One-time Docker Account sign-in required (opens browser; Docker Desktop NOT required)..."
      sbx login
      sbx policy init allow-all >/dev/null 2>&1 || true
    fi
  fi
}

BOOT_AND_VERIFY_CMD='
set -e
if [ ! -f docker-compose.yml ] && [ -f /tmp/tf-automation-agent/docker-compose.yml ]; then
  cd /tmp/tf-automation-agent
elif [ ! -f docker-compose.yml ] && [ -d tf-automation-agent ]; then
  cd tf-automation-agent
fi
for i in $(seq 1 15); do
  docker info >/dev/null 2>&1 && break
  sleep 1
done
docker compose up --build -d
echo "-> Waiting for ADK Web UI (/list-apps) to become ready..."
for i in $(seq 1 30); do
  APPS=$(curl -sf "http://127.0.0.1:8000/list-apps" || true)
  if [ -n "$APPS" ]; then
    echo "-> Registered ADK Agents: $APPS"
    exit 0
  fi
  sleep 1
done
echo "ERROR: ADK Web server did not respond on port 8000. Container logs:"
docker compose logs --tail=60
exit 1
'

echo ""
echo "======================================================================"
echo "  ADK Terraform Agent — Docker Sandboxes (sbx) Launcher (मराठी + EN) "
echo "======================================================================"
echo ""
echo "Select how to deploy this project:"
echo "  [1] Docker Sandbox (sbx Local microVM)    -> Runs via sbx microVM (NO Docker Desktop needed!) [Recommended]"
echo "  [2] Docker Sandbox (sbx --cloud)          -> Remote Docker Cloud microVM + public URL"
echo "  [3] Declarative sbxenv.yaml               -> sbx env create (uses ./sbxenv.yaml)"
echo "  [4] Remove / Stop sbx Sandbox             -> sbx rm --force ${SANDBOX_NAME}"
echo "  [5] Host Docker Compose                   -> Requires Docker installed on host"
echo "  [0] Cancel"
echo ""
read -rp "Choose an option (0-5) [Default: 1]: " CHOICE
CHOICE="${CHOICE:-1}"

if [[ "${CHOICE}" == "5" ]] && ! command -v docker >/dev/null 2>&1; then
  echo "Host 'docker' is not installed. Switching automatically to [1] Docker Sandbox ('sbx' microVM)!"
  CHOICE="1"
fi

case "${CHOICE}" in
  1)
    ensure_sbx_ready false
    ensure_env_file
    choose_language
    if ! sbx ls | grep -qw "${SANDBOX_NAME}"; then
      sbx create --name "${SANDBOX_NAME}" --publish "${PORT}:8000" shell "${AGENT_DIR}"
    fi
    sbx exec -w "${AGENT_DIR}" "${SANDBOX_NAME}" sh -lc "${BOOT_AND_VERIFY_CMD}" || \
      sbx exec "${SANDBOX_NAME}" sh -lc "${BOOT_AND_VERIFY_CMD}"
    sbx port ls "${SANDBOX_NAME}"
    echo ""
    echo "SUCCESS! Open http://localhost:${PORT}"
    echo "Agents available in dropdown: terraform_agent (Bilingual), terraform_agent_marathi (मराठी), terraform_agent_english (English)"
    ;;
  2)
    ensure_sbx_ready true
    ensure_env_file
    choose_language
    if ! sbx --cloud ls | grep -qw "${SANDBOX_NAME}"; then
      sbx --cloud create --name "${SANDBOX_NAME}" shell
    fi
    echo "-> Uploading tf-automation-agent files into cloud sandbox..."
    sbx --cloud exec "${SANDBOX_NAME}" sh -lc "rm -rf /tmp/tf-automation-agent" || true
    sbx --cloud cp "${AGENT_DIR}" "${SANDBOX_NAME}:/tmp/tf-automation-agent"
    sbx --cloud exec "${SANDBOX_NAME}" sh -lc "${BOOT_AND_VERIFY_CMD}"
    sbx --cloud port publish "${SANDBOX_NAME}" 8000
    ;;
  3)
    ensure_sbx_ready false
    ensure_env_file
    choose_language
    (
      cd "${SCRIPT_DIR}"
      sbx env plan "${SBX_ENV_FILE}"
      sbx env create "${SBX_ENV_FILE}"
      sbx exec terraform-adk-sbx sh -lc "${BOOT_AND_VERIFY_CMD}"
      sbx port ls terraform-adk-sbx
    )
    echo "Declarative sbx sandbox is LIVE at: http://localhost:8000"
    ;;
  4)
    ensure_sbx_ready false
    sbx rm --force "${SANDBOX_NAME}"
    ;;
  5)
    ensure_env_file
    choose_language
    (cd "${AGENT_DIR}" && docker compose up --build -d)
    echo "LIVE at: http://localhost:8000"
    ;;
  *)
    echo "Exited."
    ;;
esac
