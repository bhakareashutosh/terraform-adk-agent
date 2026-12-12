#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGENT_DIR="${SCRIPT_DIR}/tf-automation-agent"
ENV_FILE="${AGENT_DIR}/.env"
REGION="${REGION:-us-central1}"

echo ""
echo "=========================================================="
echo "  ADK Terraform Docker Sandbox Launcher (Marathi AI Mode) "
echo "=========================================================="
echo ""
echo "Choose how you want to deploy this Docker Sandbox:"
echo "  [1] Local Docker Sandbox      (docker compose up -> http://localhost:8000)"
echo "  [2] GCP Cloud Run Sandbox     (Remote Cloud Build + GCS Workspace)"
echo "  [3] Destroy GCP Sandbox       (Remove Cloud Run service, bucket, SA & secret)"
echo "  [0] Cancel"
echo ""
read -rp "Select an option (0-3): " CHOICE

case "${CHOICE}" in
  1)
    if [[ ! -f "${ENV_FILE}" ]]; then
      cp "${AGENT_DIR}/.env.example" "${ENV_FILE}"
      read -rp "Enter your GOOGLE_API_KEY: " API_KEY
      sed -i.bak "s|your_gemini_api_key_here|${API_KEY}|g" "${ENV_FILE}" && rm -f "${ENV_FILE}.bak"
    fi
    (cd "${AGENT_DIR}" && docker compose up --build -d)
    echo "Docker Sandbox is LIVE at: http://localhost:8000"
    ;;
  2)
    DEFAULT_PROJ="$(gcloud config get-value project 2>/dev/null || true)"
    read -rp "Enter GCP Project ID [${DEFAULT_PROJ}]: " INPUT_PROJ
    PROJECT_ID="${INPUT_PROJ:-$DEFAULT_PROJ}"
    API_KEY=""
    if [[ -f "${ENV_FILE}" ]]; then
      API_KEY="$(grep -E '^GOOGLE_API_KEY=' "${ENV_FILE}" | cut -d'=' -f2- || true)"
    fi
    if [[ -z "${API_KEY}" || "${API_KEY}" == "your_gemini_api_key_here" ]]; then
      read -rp "Enter your GOOGLE_API_KEY: " API_KEY
    fi

    BUCKET="gs://${PROJECT_ID}-tf-workspace"
    SA_NAME="terraform-adk-sa"
    SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
    SECRET_NAME="adk-gemini-api-key"

    gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com storage.googleapis.com secretmanager.googleapis.com iam.googleapis.com --project="${PROJECT_ID}"
    gcloud storage buckets describe "${BUCKET}" --project="${PROJECT_ID}" >/dev/null 2>&1 || \
      gcloud storage buckets create "${BUCKET}" --project="${PROJECT_ID}" --location="${REGION}" --uniform-bucket-level-access

    gcloud iam service-accounts describe "${SA_EMAIL}" --project="${PROJECT_ID}" >/dev/null 2>&1 || \
      { gcloud iam service-accounts create "${SA_NAME}" --display-name="ADK Terraform Sandbox SA" --project="${PROJECT_ID}"; sleep 5; }

    gcloud projects add-iam-policy-binding "${PROJECT_ID}" --member="serviceAccount:${SA_EMAIL}" --role="roles/editor" --condition=None --quiet >/dev/null
    gcloud projects add-iam-policy-binding "${PROJECT_ID}" --member="serviceAccount:${SA_EMAIL}" --role="roles/secretmanager.secretAccessor" --condition=None --quiet >/dev/null

    gcloud secrets describe "${SECRET_NAME}" --project="${PROJECT_ID}" >/dev/null 2>&1 || \
      gcloud secrets create "${SECRET_NAME}" --replication-policy="automatic" --project="${PROJECT_ID}"
    printf "%s" "${API_KEY}" | gcloud secrets versions add "${SECRET_NAME}" --data-file=- --project="${PROJECT_ID}"

    (
      cd "${AGENT_DIR}"
      gcloud run deploy adk-terraform-agent \
        --source . \
        --project="${PROJECT_ID}" \
        --region="${REGION}" \
        --execution-environment=gen2 \
        --service-account="${SA_EMAIL}" \
        --port=8000 \
        --memory=2Gi \
        --cpu=2 \
        --timeout=600 \
        --max-instances=1 \
        --session-affinity \
        --allow-unauthenticated \
        --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=FALSE,MODEL_NAME=gemini-2.5-flash,WORKSPACE_DIR=/app/workspace,TF_DATA_DIR=/tmp/.terraform,GOOGLE_PROJECT=${PROJECT_ID},GOOGLE_REGION=${REGION}" \
        --set-secrets="GOOGLE_API_KEY=${SECRET_NAME}:latest" \
        --add-volume="name=tf-workspace,type=cloud-storage,bucket=${PROJECT_ID}-tf-workspace" \
        --add-volume-mount="volume=tf-workspace,mount-path=/app/workspace" \
        --quiet
    )
    ;;
  3)
    DEFAULT_PROJ="$(gcloud config get-value project 2>/dev/null || true)"
    read -rp "Enter GCP Project ID to clean up [${DEFAULT_PROJ}]: " INPUT_PROJ
    PROJECT_ID="${INPUT_PROJ:-$DEFAULT_PROJ}"
    SA_EMAIL="terraform-adk-sa@${PROJECT_ID}.iam.gserviceaccount.com"
    gcloud run services delete adk-terraform-agent --region="${REGION}" --project="${PROJECT_ID}" --quiet
    gcloud storage rm --recursive "gs://${PROJECT_ID}-tf-workspace" --project="${PROJECT_ID}" --quiet
    gcloud secrets delete adk-gemini-api-key --project="${PROJECT_ID}" --quiet
    gcloud projects remove-iam-policy-binding "${PROJECT_ID}" --member="serviceAccount:${SA_EMAIL}" --role="roles/editor" --condition=None --quiet >/dev/null 2>&1 || true
    gcloud projects remove-iam-policy-binding "${PROJECT_ID}" --member="serviceAccount:${SA_EMAIL}" --role="roles/secretmanager.secretAccessor" --condition=None --quiet >/dev/null 2>&1 || true
    gcloud iam service-accounts delete "${SA_EMAIL}" --project="${PROJECT_ID}" --quiet
    echo "Cleanup complete!"
    ;;
  *)
    echo "Exited."
    ;;
esac
