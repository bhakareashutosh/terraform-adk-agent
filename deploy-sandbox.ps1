<#
.SYNOPSIS
  Interactive launcher to deploy the Marathi ADK Terraform Agent inside a
  Docker Sandbox (`sbx` microVM — Local or Docker Cloud), Docker Compose, or GCP Cloud Run.
#>

param(
    [ValidateSet("menu", "sbx-local", "sbx-cloud", "sbx-env", "sbx-remove", "docker-compose", "gcp-cloudrun")]
    [string]$Mode = "menu",
    [string]$SandboxName = "tf-adk-sbx",
    [int]$Port = 8000,
    [string]$ProjectId = "",
    [string]$Region = "us-central1"
)

$AgentDir   = Join-Path $PSScriptRoot "tf-automation-agent"
$EnvFile    = Join-Path $AgentDir ".env"
$SbxEnvFile = Join-Path $PSScriptRoot "sbxenv.yaml"

function Ensure-EnvFile {
    if (-not (Test-Path $EnvFile)) {
        Copy-Item (Join-Path $AgentDir ".env.example") $EnvFile
    }
    $content = Get-Content $EnvFile -Raw
    if ($content -match "your_gemini_api_key_here") {
        $apiKey = Read-Host "Enter your GOOGLE_API_KEY (from Google AI Studio)"
        $content = $content -replace "your_gemini_api_key_here", $apiKey
        Set-Content -Path $EnvFile -Value $content -Encoding UTF8
    }
}

function Ensure-SbxCli {
    if (Get-Command sbx -ErrorAction SilentlyContinue) {
        return $true
    }
    Write-Host ""
    Write-Host "Docker Sandboxes CLI ('sbx') is not installed yet." -ForegroundColor Yellow
    $install = Read-Host "Install Docker.sbx now via winget? (y/n)"
    if ($install -match "^(y|yes|ho|hoy)$") {
        winget install Docker.sbx
        Write-Host "Installed! Please open a new PowerShell window (or run 'sbx login') if PATH refresh is needed." -ForegroundColor Green
        return [bool](Get-Command sbx -ErrorAction SilentlyContinue)
    }
    Write-Host "Install manually anytime with: winget install Docker.sbx" -ForegroundColor Gray
    return $false
}

Write-Host ""
Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "  ADK Terraform Agent — Docker Sandboxes (sbx) Launcher (मराठी) " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

if ($Mode -eq "menu") {
    Write-Host ""
    Write-Host "Select how to deploy this project:" -ForegroundColor Yellow
    Write-Host "  [1] Docker Sandbox (sbx Local microVM)    -> sbx create + private Docker engine (http://localhost:$Port)"
    Write-Host "  [2] Docker Sandbox (sbx --cloud)          -> Remote Docker Cloud microVM + public URL"
    Write-Host "  [3] Declarative sbxenv.yaml               -> sbx env create (uses ./sbxenv.yaml)"
    Write-Host "  [4] Remove / Stop sbx Sandbox             -> sbx rm --force $SandboxName"
    Write-Host "  [5] Standard Docker Compose               -> docker compose up --build -d"
    Write-Host "  [6] Google Cloud Run                      -> Remote Cloud Build + Cloud Run"
    Write-Host "  [0] Cancel"
    Write-Host ""
    $choice = Read-Host "Choose an option (0-6)"
    switch ($choice) {
        "1" { $Mode = "sbx-local" }
        "2" { $Mode = "sbx-cloud" }
        "3" { $Mode = "sbx-env" }
        "4" { $Mode = "sbx-remove" }
        "5" { $Mode = "docker-compose" }
        "6" { $Mode = "gcp-cloudrun" }
        default { Write-Host "Exited."; exit 0 }
    }
}

switch ($Mode) {
    "sbx-local" {
        if (-not (Ensure-SbxCli)) { exit 1 }
        Ensure-EnvFile
        Write-Host "-> Creating isolated local microVM sandbox [$SandboxName] via 'sbx'..." -ForegroundColor Cyan
        sbx create --name $SandboxName --publish "${Port}:8000" shell $AgentDir
        Write-Host "-> Building & starting Marathi ADK Terraform Agent inside microVM's private Docker engine..." -ForegroundColor Cyan
        sbx exec $SandboxName -- docker compose up --build -d
        sbx port ls $SandboxName
        Write-Host ""
        Write-Host "Marathi ADK Agent is LIVE inside Docker Sandbox (sbx) at: http://localhost:$Port" -ForegroundColor Green
        Write-Host "Inspect anytime: sbx ls | Shell: sbx exec -it $SandboxName bash | Remove: sbx rm --force $SandboxName" -ForegroundColor Gray
    }
    "sbx-cloud" {
        if (-not (Ensure-SbxCli)) { exit 1 }
        Ensure-EnvFile
        Write-Host "-> Creating remote Docker Cloud microVM sandbox [$SandboxName] (sbx --cloud)..." -ForegroundColor Cyan
        sbx create --cloud --name $SandboxName shell $AgentDir
        Write-Host "-> Building & launching Marathi ADK Terraform Agent in cloud microVM..." -ForegroundColor Cyan
        sbx exec $SandboxName -- docker compose up --build -d
        Write-Host "-> Publishing cloud port 8000..." -ForegroundColor Cyan
        sbx port publish --cloud $SandboxName 8000
    }
    "sbx-env" {
        if (-not (Ensure-SbxCli)) { exit 1 }
        Ensure-EnvFile
        Push-Location $PSScriptRoot
        sbx env plan $SbxEnvFile
        sbx env create $SbxEnvFile
        sbx exec terraform-adk-sbx -- docker compose up --build -d
        sbx port ls terraform-adk-sbx
        Pop-Location
        Write-Host "Declarative sbx sandbox is LIVE at: http://localhost:8000" -ForegroundColor Green
    }
    "sbx-remove" {
        if (-not (Ensure-SbxCli)) { exit 1 }
        Write-Host "-> Removing Docker Sandbox [$SandboxName]..." -ForegroundColor Yellow
        sbx rm --force $SandboxName
    }
    "docker-compose" {
        Ensure-EnvFile
        Push-Location $AgentDir
        docker compose up --build -d
        Pop-Location
        Write-Host "LIVE at: http://localhost:8000" -ForegroundColor Green
    }
    "gcp-cloudrun" {
        if (-not $ProjectId) {
            $defaultProj = (gcloud config get-value project 2>$null)
            $inputProj = Read-Host "Enter GCP Project ID [$defaultProj]"
            $ProjectId = if ($inputProj) { $inputProj } else { $defaultProj }
        }
        Ensure-EnvFile
        $match = Select-String -Path $EnvFile -Pattern "^GOOGLE_API_KEY=(.+)$"
        $apiKey = $match.Matches[0].Groups[1].Value.Trim()
        Push-Location $AgentDir
        gcloud run deploy adk-terraform-agent `
          --source . `
          --project=$ProjectId `
          --region=$Region `
          --execution-environment=gen2 `
          --port=8000 `
          --memory=2Gi `
          --cpu=2 `
          --timeout=600 `
          --max-instances=1 `
          --session-affinity `
          --allow-unauthenticated `
          --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=FALSE,GOOGLE_API_KEY=$apiKey,MODEL_NAME=gemini-2.5-flash,WORKSPACE_DIR=/app/workspace,TF_DATA_DIR=/tmp/.terraform" `
          --quiet
        Pop-Location
    }
}
