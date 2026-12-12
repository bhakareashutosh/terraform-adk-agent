<#
.SYNOPSIS
  Self-healing interactive launcher to deploy the Bilingual (Marathi मराठी + English) ADK Terraform Agent
  inside a Docker Sandbox (`sbx` microVM — no host Docker Desktop required!), Docker Cloud (`sbx --cloud`),
  or Google Cloud Run.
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

# Always refresh PATH and include default Windows DockerSandboxes bin folder
$MachinePath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
$UserPath    = [System.Environment]::GetEnvironmentVariable("Path", "User")
$SbxDefault  = Join-Path $env:LOCALAPPDATA "DockerSandboxes\bin"
$env:Path    = "$SbxDefault;$UserPath;$MachinePath"

function Ensure-EnvFile {
    if (-not (Test-Path $EnvFile)) {
        Copy-Item (Join-Path $AgentDir ".env.example") $EnvFile
    }
    $content = Get-Content $EnvFile -Raw
    if ($content -match "your_gemini_api_key_here") {
        $apiKey = Read-Host "Enter your GOOGLE_API_KEY (from Google AI Studio)"
        $content = $content -replace "your_gemini_api_key_here", $apiKey.Trim()
        Set-Content -Path $EnvFile -Value $content -Encoding UTF8
    }
}

function Choose-Language {
    Write-Host ""
    Write-Host "Choose default ADK chat language (all 3 agents also appear in the Web UI dropdown):" -ForegroundColor Yellow
    Write-Host "  [1] Bilingual — Marathi (मराठी) + English [Default]"
    Write-Host "  [2] Marathi Only (मराठी)"
    Write-Host "  [3] English Only"
    $lc = Read-Host "Select language (1-3) [Default: 1]"
    $lang = switch ($lc) {
        "2" { "marathi" }
        "3" { "english" }
        default { "bilingual" }
    }
    $content = Get-Content $EnvFile -Raw
    if ($content -match "(?m)^ADK_CHAT_LANGUAGE=") {
        $content = $content -replace "(?m)^ADK_CHAT_LANGUAGE=.*$", "ADK_CHAT_LANGUAGE=$lang"
    } else {
        $content = $content.TrimEnd() + "`nADK_CHAT_LANGUAGE=$lang`n"
    }
    Set-Content -Path $EnvFile -Value $content -Encoding UTF8
}

function Ensure-SbxReady {
    param([bool]$IsCloud = $false)

    if (-not (Get-Command sbx -ErrorAction SilentlyContinue)) {
        Write-Host ""
        Write-Host "Docker Sandboxes CLI ('sbx') is not installed yet." -ForegroundColor Yellow
        $install = Read-Host "Install Docker.sbx now via winget? (y/n)"
        if ($install -match "^(y|yes|ho|hoy)$") {
            winget install --id Docker.sbx --accept-package-agreements --accept-source-agreements
            $env:Path = "$SbxDefault;" + [System.Environment]::GetEnvironmentVariable("Path", "User") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "Machine")
        }
        if (-not (Get-Command sbx -ErrorAction SilentlyContinue)) {
            Write-Host "Error: 'sbx' still not found. Run: winget install Docker.sbx" -ForegroundColor Red
            return $false
        }
    }

    if (-not $IsCloud) {
        $daemonOut = sbx daemon status 2>&1 | Out-String
        if ($LASTEXITCODE -ne 0 -or $daemonOut -match "not running|not reachable|unavailable|cannot find") {
            Write-Host "-> Starting local Docker Sandboxes daemon (sandboxd) in background..." -ForegroundColor Cyan
            sbx daemon start --detach --policy allow-all
            Start-Sleep -Seconds 3
        }
    }

    $lsOut = if ($IsCloud) { sbx --cloud ls 2>&1 | Out-String } else { sbx ls 2>&1 | Out-String }
    if ($LASTEXITCODE -ne 0 -and $lsOut -match "not signed in to Docker|authentication|login") {
        Write-Host ""
        Write-Host "=================================================================" -ForegroundColor Yellow
        Write-Host "  One-time Docker Account Sign-In Required for 'sbx'             " -ForegroundColor Yellow
        Write-Host "  (Docker Desktop is NOT required — only browser sign-in!)       " -ForegroundColor Yellow
        Write-Host "=================================================================" -ForegroundColor Yellow
        if ($IsCloud) { sbx --cloud login } else { sbx login }
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Error: 'sbx login' did not complete." -ForegroundColor Red
            return $false
        }
        if (-not $IsCloud) { sbx policy init allow-all 2>$null }
    }

    return $true
}

$BootAndVerifyCmd = 'set -e; if [ ! -f docker-compose.yml ] && [ -f /tmp/tf-automation-agent/docker-compose.yml ]; then cd /tmp/tf-automation-agent; elif [ ! -f docker-compose.yml ] && [ -d tf-automation-agent ]; then cd tf-automation-agent; fi; for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do docker info >/dev/null 2>&1 && break; sleep 1; done; docker compose up --build -d; echo "-> Waiting for ADK Web UI (/list-apps) to become ready..."; for i in $(seq 1 30); do APPS=$(curl -sf http://127.0.0.1:8000/list-apps || true); if [ -n "$APPS" ]; then echo "-> Registered ADK Agents: $APPS"; exit 0; fi; sleep 1; done; echo "ERROR: ADK Web server did not respond on port 8000. Logs:"; docker compose logs --tail=60; exit 1'

Write-Host ""
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "  ADK Terraform Agent — Docker Sandboxes (sbx) Launcher (मराठी + EN) " -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

if ($Mode -eq "menu") {
    Write-Host ""
    Write-Host "Select how to deploy this project:" -ForegroundColor Yellow
    Write-Host "  [1] Docker Sandbox (sbx Local microVM)    -> Runs via sbx microVM (NO Docker Desktop needed!) [Recommended]"
    Write-Host "  [2] Docker Sandbox (sbx --cloud)          -> Remote Docker Cloud microVM + public URL"
    Write-Host "  [3] Declarative sbxenv.yaml               -> sbx env create (uses ./sbxenv.yaml)"
    Write-Host "  [4] Remove / Stop sbx Sandbox             -> sbx rm --force $SandboxName"
    Write-Host "  [5] Host Docker Compose                   -> Requires Docker Desktop installed on host"
    Write-Host "  [6] Google Cloud Run                      -> Remote GCP Cloud Build + Cloud Run"
    Write-Host "  [0] Cancel"
    Write-Host ""
    $choice = Read-Host "Choose an option (0-6) [Default: 1]"
    if ([string]::IsNullOrWhiteSpace($choice)) { $choice = "1" }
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

if ($Mode -eq "docker-compose" -and -not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host ""
    Write-Host "Host Docker Desktop ('docker') is not installed on this machine." -ForegroundColor Yellow
    Write-Host "Switching automatically to Option [1] Docker Sandbox ('sbx' microVM)!" -ForegroundColor Cyan
    $Mode = "sbx-local"
}

switch ($Mode) {
    "sbx-local" {
        if (-not (Ensure-SbxReady -IsCloud $false)) { exit 1 }
        Ensure-EnvFile
        Choose-Language

        $existing = sbx ls 2>&1 | Out-String
        if ($existing -notmatch "\b$([regex]::Escape($SandboxName))\b") {
            Write-Host "-> Creating isolated local microVM sandbox [$SandboxName] via 'sbx'..." -ForegroundColor Cyan
            sbx create --name $SandboxName --publish "${Port}:8000" shell $AgentDir
            if ($LASTEXITCODE -ne 0) { exit 1 }
        } else {
            Write-Host "-> Reusing existing microVM sandbox [$SandboxName] (ensuring port $Port -> 8000 is published)..." -ForegroundColor Cyan
            sbx port publish $SandboxName "${Port}:8000" 2>$null
        }

        Write-Host "-> Building & starting Bilingual (Marathi + English) ADK Agents inside microVM..." -ForegroundColor Cyan
        sbx exec $SandboxName sh -lc $BootAndVerifyCmd
        if ($LASTEXITCODE -ne 0) { exit 1 }

        Write-Host ""
        sbx port ls $SandboxName
        Write-Host ""
        Write-Host "SUCCESS! Open http://localhost:$Port" -ForegroundColor Green
        Write-Host "Agents in dropdown: terraform_agent (Marathi + English), terraform_agent_marathi (मराठी), terraform_agent_english (English)" -ForegroundColor Cyan
    }
    "sbx-cloud" {
        if (-not (Ensure-SbxReady -IsCloud $true)) { exit 1 }
        Ensure-EnvFile
        Choose-Language

        $existing = sbx --cloud ls 2>&1 | Out-String
        if ($existing -notmatch "\b$([regex]::Escape($SandboxName))\b") {
            Write-Host "-> Creating remote Docker Cloud microVM sandbox [$SandboxName] (sbx --cloud)..." -ForegroundColor Cyan
            sbx --cloud create --name $SandboxName shell
            if ($LASTEXITCODE -ne 0) { exit 1 }
        }

        Write-Host "-> Uploading tf-automation-agent into cloud sandbox..." -ForegroundColor Cyan
        sbx --cloud exec $SandboxName sh -lc "rm -rf /tmp/tf-automation-agent" 2>$null
        sbx --cloud cp $AgentDir "${SandboxName}:/tmp/tf-automation-agent"
        if ($LASTEXITCODE -ne 0) { exit 1 }

        Write-Host "-> Building & verifying ADK Web UI inside cloud microVM..." -ForegroundColor Cyan
        sbx --cloud exec $SandboxName sh -lc $BootAndVerifyCmd
        if ($LASTEXITCODE -ne 0) { exit 1 }

        Write-Host "-> Publishing cloud port 8000..." -ForegroundColor Cyan
        sbx --cloud port publish $SandboxName 8000
    }
    "sbx-env" {
        if (-not (Ensure-SbxReady -IsCloud $false)) { exit 1 }
        Ensure-EnvFile
        Choose-Language
        Push-Location $PSScriptRoot
        sbx env plan $SbxEnvFile
        sbx env create $SbxEnvFile
        if ($LASTEXITCODE -eq 0) {
            sbx exec terraform-adk-sbx sh -lc $BootAndVerifyCmd
            sbx port ls terraform-adk-sbx
            Write-Host "Declarative sbx sandbox is LIVE at: http://localhost:8000" -ForegroundColor Green
        }
        Pop-Location
    }
    "sbx-remove" {
        if (-not (Ensure-SbxReady -IsCloud $false)) { exit 1 }
        Write-Host "-> Removing Docker Sandbox [$SandboxName]..." -ForegroundColor Yellow
        sbx rm --force $SandboxName
    }
    "docker-compose" {
        Ensure-EnvFile
        Choose-Language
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
        Choose-Language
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
