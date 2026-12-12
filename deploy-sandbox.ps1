<#
.SYNOPSIS
  Interactive launcher to deploy or manage the Marathi ADK Terraform Docker Sandbox
  locally (Docker Compose) or remotely on Google Cloud Run (no local Docker needed).
#>

param(
    [ValidateSet("menu", "local-docker", "gcp-cloudrun", "gcp-destroy")]
    [string]$Mode = "menu",
    [string]$ProjectId = "",
    [string]$Region = "us-central1"
)

$AgentDir = Join-Path $PSScriptRoot "tf-automation-agent"
$EnvFile  = Join-Path $AgentDir ".env"

Write-Host ""
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  ADK Terraform Docker Sandbox Launcher (Marathi AI Mode) " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

if ($Mode -eq "menu") {
    Write-Host ""
    Write-Host "Choose how you want to deploy this Docker Sandbox:" -ForegroundColor Yellow
    Write-Host "  [1] Local Docker Sandbox      (docker compose up -> http://localhost:8000)"
    Write-Host "  [2] GCP Cloud Run Sandbox     (Remote Cloud Build + GCS Workspace — no local Docker needed)"
    Write-Host "  [3] Destroy GCP Sandbox       (Remove Cloud Run service, workspace bucket, SA & secret)"
    Write-Host "  [0] Cancel"
    Write-Host ""
    $choice = Read-Host "Select an option (0-3)"
    switch ($choice) {
        "1" { $Mode = "local-docker" }
        "2" { $Mode = "gcp-cloudrun" }
        "3" { $Mode = "gcp-destroy" }
        default { Write-Host "Exited."; exit 0 }
    }
}

if ($Mode -eq "local-docker") {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Write-Host "Error: Docker is not installed locally. Use Option [2] to deploy the Docker Sandbox remotely on GCP Cloud Run!" -ForegroundColor Red
        exit 1
    }
    if (-not (Test-Path $EnvFile)) {
        Copy-Item (Join-Path $AgentDir ".env.example") $EnvFile
        $apiKey = Read-Host "Enter your GOOGLE_API_KEY (from Google AI Studio)"
        (Get-Content $EnvFile) -replace "your_gemini_api_key_here", $apiKey | Set-Content $EnvFile
    }
    Push-Location $AgentDir
    docker compose up --build -d
    Pop-Location
    Write-Host ""
    Write-Host "Docker Sandbox is LIVE at: http://localhost:8000" -ForegroundColor Green
    Write-Host "Stop anytime with: cd tf-automation-agent; docker compose down" -ForegroundColor Gray
}
elseif ($Mode -eq "gcp-cloudrun") {
    if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) {
        Write-Host "Error: gcloud CLI is not installed." -ForegroundColor Red
        exit 1
    }
    if (-not $ProjectId) {
        $defaultProj = (gcloud config get-value project 2>$null)
        $inputProj = Read-Host "Enter GCP Project ID [$defaultProj]"
        $ProjectId = if ($inputProj) { $inputProj } else { $defaultProj }
    }
    $apiKey = ""
    if (Test-Path $EnvFile) {
        $match = Select-String -Path $EnvFile -Pattern "^GOOGLE_API_KEY=(.+)$"
        if ($match) { $apiKey = $match.Matches[0].Groups[1].Value.Trim() }
    }
    if (-not $apiKey -or $apiKey -eq "your_gemini_api_key_here") {
        $apiKey = Read-Host "Enter your GOOGLE_API_KEY"
    }

    $bucket = "gs://$ProjectId-tf-workspace"
    $saName = "terraform-adk-sa"
    $saEmail = "$saName@$ProjectId.iam.gserviceaccount.com"
    $secretName = "adk-gemini-api-key"

    Write-Host "-> Enabling required GCP APIs on $ProjectId..." -ForegroundColor Cyan
    gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com storage.googleapis.com secretmanager.googleapis.com iam.googleapis.com --project=$ProjectId

    gcloud storage buckets describe $bucket --project=$ProjectId >$null 2>&1
    if ($LASTEXITCODE -ne 0) {
        gcloud storage buckets create $bucket --project=$ProjectId --location=$Region --uniform-bucket-level-access
    }

    gcloud iam service-accounts describe $saEmail --project=$ProjectId >$null 2>&1
    if ($LASTEXITCODE -ne 0) {
        gcloud iam service-accounts create $saName --display-name="ADK Terraform Sandbox SA" --project=$ProjectId
        Start-Sleep -Seconds 5
    }
    gcloud projects add-iam-policy-binding $ProjectId --member="serviceAccount:$saEmail" --role="roles/editor" --condition=None --quiet >$null
    gcloud projects add-iam-policy-binding $ProjectId --member="serviceAccount:$saEmail" --role="roles/secretmanager.secretAccessor" --condition=None --quiet >$null

    gcloud secrets describe $secretName --project=$ProjectId >$null 2>&1
    if ($LASTEXITCODE -ne 0) {
        gcloud secrets create $secretName --replication-policy="automatic" --project=$ProjectId
    }
    $tmpKey = Join-Path $env:TEMP "adk_key_deploy.txt"
    [System.IO.File]::WriteAllBytes($tmpKey, [System.Text.Encoding]::UTF8.GetBytes($apiKey))
    gcloud secrets versions add $secretName --data-file=$tmpKey --project=$ProjectId
    Remove-Item $tmpKey -Force

    Write-Host "-> Building & deploying Docker Sandbox to Cloud Run ($Region)..." -ForegroundColor Cyan
    Push-Location $AgentDir
    gcloud run deploy adk-terraform-agent `
      --source . `
      --project=$ProjectId `
      --region=$Region `
      --execution-environment=gen2 `
      --service-account=$saEmail `
      --port=8000 `
      --memory=2Gi `
      --cpu=2 `
      --timeout=600 `
      --max-instances=1 `
      --session-affinity `
      --allow-unauthenticated `
      --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=FALSE,MODEL_NAME=gemini-2.5-flash,WORKSPACE_DIR=/app/workspace,TF_DATA_DIR=/tmp/.terraform,GOOGLE_PROJECT=$ProjectId,GOOGLE_REGION=$Region" `
      --set-secrets="GOOGLE_API_KEY=${secretName}:latest" `
      --add-volume="name=tf-workspace,type=cloud-storage,bucket=$ProjectId-tf-workspace" `
      --add-volume-mount="volume=tf-workspace,mount-path=/app/workspace" `
      --quiet
    Pop-Location
}
elseif ($Mode -eq "gcp-destroy") {
    if (-not $ProjectId) {
        $defaultProj = (gcloud config get-value project 2>$null)
        $inputProj = Read-Host "Enter GCP Project ID to clean up [$defaultProj]"
        $ProjectId = if ($inputProj) { $inputProj } else { $defaultProj }
    }
    $saEmail = "terraform-adk-sa@$ProjectId.iam.gserviceaccount.com"
    Write-Host "-> Tearing down GCP Docker Sandbox in $ProjectId..." -ForegroundColor Yellow
    gcloud run services delete adk-terraform-agent --region=$Region --project=$ProjectId --quiet
    gcloud storage rm --recursive "gs://$ProjectId-tf-workspace" --project=$ProjectId --quiet
    gcloud secrets delete adk-gemini-api-key --project=$ProjectId --quiet
    gcloud projects remove-iam-policy-binding $ProjectId --member="serviceAccount:$saEmail" --role="roles/editor" --condition=None --quiet >$null 2>&1
    gcloud projects remove-iam-policy-binding $ProjectId --member="serviceAccount:$saEmail" --role="roles/secretmanager.secretAccessor" --condition=None --quiet >$null 2>&1
    gcloud iam service-accounts delete $saEmail --project=$ProjectId --quiet
    Write-Host "Cleanup complete!" -ForegroundColor Green
}
