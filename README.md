<a id="top"></a>

<div align="center">

<img src="assets/hero-banner.svg" alt="ADK Terraform Automation Agent Animated Banner" width="100%" />

<br />

<!-- TECH STACK BADGES -->
[![Google ADK](https://img.shields.io/badge/Google_ADK-1.0%2B-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://google.github.io/adk-docs/)
[![Gemini AI](https://img.shields.io/badge/Gemini_AI-Powered-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)](https://aistudio.google.com/)
[![Marathi + English AI](https://img.shields.io/badge/%E0%A4%AE%E0%A4%B0%E0%A4%BE%E0%A4%A0%E0%A5%80_%2B_English-Dual_Language_AI-F97316?style=for-the-badge)](#overview)
[![Terraform](https://img.shields.io/badge/Terraform-HCL_IaC-844FBA?style=for-the-badge&logo=terraform&logoColor=white)](https://developer.hashicorp.com/terraform)
[![Docker Sandboxes sbx](https://img.shields.io/badge/Docker_Sandboxes-sbx_microVM-2496ED?style=for-the-badge&logo=docker&logoColor=white)](#sandbox-launcher)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)

<!-- ONE-CLICK DOCKER SANDBOX DEPLOYMENT -->
### 🚀 Deploy in Docker Sandbox (`sbx` microVM) or Cloud

[![Deploy with Docker sbx](https://img.shields.io/badge/%F0%9F%93%A6_Deploy_in_Docker_Sandbox_(sbx)-2496ED?style=for-the-badge&logo=docker&logoColor=white)](#sandbox-launcher)
[![Declarative sbxenv.yaml](https://img.shields.io/badge/%F0%9F%93%84_Declarative_sbxenv.yaml-10B981?style=for-the-badge)](#sandbox-launcher)

[![Run on Google Cloud](https://deploy.cloud.run/button.svg)](https://deploy.cloud.run/?git_repo=https://github.com/bhakareashutosh/terraform-adk-agent&dir=tf-automation-agent)
[![Open in Cloud Shell](https://img.shields.io/badge/%E2%96%B6_Open_in_Cloud_Shell-1A73E8?style=for-the-badge&logo=googlecloud&logoColor=white)](https://ssh.cloud.google.com/cloudshell/editor?cloudshell_git_repo=https://github.com/bhakareashutosh/terraform-adk-agent&cloudshell_working_dir=tf-automation-agent)

<!-- INTERACTIVE QUICK-NAVIGATION ACTION BUTTONS -->
### ⚡ Quick Navigation

[![What Is This?](https://img.shields.io/badge/%F0%9F%A7%A0_What_We_Are_Building-1E293B?style=for-the-badge)](#overview)
[![How It Works](https://img.shields.io/badge/%E2%9A%99%EF%B8%8F_Architecture_%26_Flow-1E293B?style=for-the-badge)](#architecture)
[![File Breakdown](https://img.shields.io/badge/%F0%9F%93%82_Every_File_Explained-1E293B?style=for-the-badge)](#project-structure)
[![Local Setup](https://img.shields.io/badge/%F0%9F%92%BB_Local_Setup-0EA5E9?style=for-the-badge&logo=docker&logoColor=white)](#local-setup)
[![GCP Setup](https://img.shields.io/badge/%E2%98%81%EF%B8%8F_GCP_Setup-4285F4?style=for-the-badge&logo=googlecloud&logoColor=white)](#gcp-setup)
[![AWS Setup](https://img.shields.io/badge/%F0%9F%9F%A7_AWS_Setup-FF9900?style=for-the-badge&logo=amazonwebservices&logoColor=white)](#aws-setup)
[![Sample Prompts](https://img.shields.io/badge/%F0%9F%9A%80_Try_Prompts-10B981?style=for-the-badge)](#prompts)

</div>

<img src="assets/section-divider.svg" width="100%" alt="divider" />

<a id="overview"></a>

## 🧠 What Are We Doing in This Project?

Writing Terraform Infrastructure-as-Code (IaC) manually takes time, deep provider knowledge, and repetitive debugging cycles (`fmt` → `init` → `validate` → `plan`). On the flip side, letting an AI blindly execute `terraform apply` against production cloud accounts is **dangerous**.

**ADK Terraform Automation Agent** solves both problems by combining **autonomous AI code generation** with a **strict Human-in-the-Loop safety gate**:

| Problem Today | How This Project Solves It |
| :--- | :--- |
| 🐢 **Slow IaC authoring** across AWS, GCP, and local providers | 🤖 **Gemini + Google ADK** translates plain-English architecture requests into clean, modular `.tf` HCL files in seconds. |
| 💥 **Hallucinated or invalid Terraform syntax** | 🔍 **Automated Verification Loop** runs `terraform fmt`, `init`, `validate`, and `plan` automatically—and self-corrects errors before showing you results. |
| 🚨 **Risk of unapproved cloud changes or deletions** | 🛡️ **Mandatory Human Approval Gate** summarizes every resource addition/modification/deletion in **Marathi (मराठी)** and blocks `terraform apply` / `destroy` until you explicitly reply **`हो`**, **`मंजूर`**, or **`approve`**. |
| 🗣️ **Language flexibility in cloud DevOps tooling** | 🇮🇳🇬🇧 **Dual Language Options (Marathi मराठी & English)** — choose **`terraform_agent`** *(Bilingual)*, **`terraform_agent_marathi`** *(मराठी)*, or **`terraform_agent_english`** *(English)* directly in the ADK Web UI dropdown, or switch languages mid-chat anytime! |
| 🧩 **Unsafe host access & CLI conflicts** | 📦 **Docker Sandboxes (`sbx`) microVM Isolation** — runs inside a dedicated microVM with its own private kernel and private Docker daemon (`sbx create` / `sbxenv.yaml`), never exposing your host Docker socket. |

<br />

<div align="center">
  <img src="assets/terminal-demo.svg" alt="Animated Terminal Demo of ADK Terraform Agent" width="96%" />
</div>

<img src="assets/section-divider.svg" width="100%" alt="divider" />

<a id="architecture"></a>

## ⚙️ How It Works — Architecture & Safety Pipeline

<div align="center">
  <img src="assets/workflow-pipeline.svg" alt="Animated Agent Execution Pipeline" width="100%" />
</div>

### 🔄 Detailed Sequence Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as 👤 Engineer
    participant UI as 🌐 ADK Web UI / CLI (:8000)
    participant Agent as 🧠 root_agent (Gemini)
    participant FS as 📁 Sandboxed Workspace
    participant TF as ⚙️ Terraform CLI
    participant Cloud as ☁️ Local / GCP / AWS

    User->>UI: "Create a VPC and storage bucket..."
    UI->>Agent: Forward prompt & conversation context
    Agent->>FS: write_tf_file("main.tf", hcl_content)
    FS-->>Agent: Wrote main.tf (path-traversal verified)
    Agent->>TF: verify_terraform() [fmt → init → validate → plan]
    alt Validation or Plan Fails
        TF-->>Agent: stderr diagnostics
        Agent->>FS: Rewrite fixed .tf configuration
        Agent->>TF: Re-run verify_terraform()
    end
    TF-->>Agent: VERIFICATION PASSED + Execution Plan Diff
    Agent-->>UI: Summarize resources (+add / ~change / -destroy) & ask approval
    UI-->>User: Display plan & pause for "yes" / "approve"
    User->>UI: "approve"
    UI->>Agent: Explicit user confirmation received
    Agent->>TF: apply_terraform(user_confirmed=True)
    TF->>Cloud: Provision infrastructure & persist .tfstate
    Cloud-->>TF: Provisioning complete
    TF-->>Agent: APPLY SUCCESSFUL + outputs
    Agent-->>User: Final infrastructure report
```

### 🛡️ Built-in Security & Operational Guardrails

* **Workspace Jail (`_safe_path`)**: Every file write resolves paths against `WORKSPACE_DIR` (`/app/workspace`) and blocks path traversal (`../`) outside the sandbox.
* **Strict `.tf` File Filter**: `write_tf_file` only writes `.tf` Terraform configuration files—preventing arbitrary script or binary drops.
* **Subprocess Timeouts**: `verify_terraform` enforces a `180s` timeout per CLI stage and `apply_terraform` enforces a `300s` timeout so hung network/provider calls never freeze the container.
* **Two-Layer Approval Gate**: Both the system prompt instructions and the `if not user_confirmed:` Python check inside `apply_terraform()` prevent unconfirmed provisioning.

<div align="right">
  <a href="#top"><img src="https://img.shields.io/badge/%E2%AC%86_Back_to_Top-1E293B?style=flat-square" alt="Back to Top" /></a>
</div>

<img src="assets/section-divider.svg" width="100%" alt="divider" />

<a id="project-structure"></a>

## 📂 Project Structure — Every File Explained

```text
terraform-adk-agent-main/
├── 📄 README.md                              # Complete visual guide, architecture & multi-cloud setup docs
├── 📦 sbxenv.yaml                            # Declarative Docker Sandboxes (`sbx env`) microVM specification
├── 🙈 .gitignore                             # Root Git rules excluding .env secrets, .tfstate & Python caches
├── 🎨 assets/                                # Animated SVG diagrams & visual components for documentation
│   ├── hero-banner.svg                       # Animated neon hero banner & live command bar
│   ├── workflow-pipeline.svg                 # Animated 5-stage agent execution & approval pipeline
│   ├── terminal-demo.svg                     # Animated Marathi + `sbx` interactive session walkthrough
│   └── section-divider.svg                   # Animated gradient section divider
└── 📦 tf-automation-agent/                   # Dockerized ADK application root
    ├── 🐳 Dockerfile                         # Builds Python 3.12 + HashiCorp Terraform CLI + ADK Web server
    ├── 🧩 docker-compose.yml                 # Service definition run inside `sbx` microVM's private Docker engine
    ├── ☁️ app.json                           # 1-click "Run on Google Cloud" button deployment descriptor
    ├── 📋 requirements.txt                   # Python dependencies (google-adk>=2.0.0)
    ├── 📝 .env.example                       # Ready-to-copy template for Gemini & Cloud credentials
    ├── 🔐 .env                               # (You create this) Gemini API / Vertex AI & Cloud credentials
    ├── 🙈 .gitignore                         # App-level exclusions for local Terraform state & bytecode
    ├── 🛠️ shared_tools.py                    # Shared Terraform & `sbx` tools + Bilingual/Marathi/English agent builder
    ├── 📁 workspace/                         # Sandboxed persistence directory mounted to /app/workspace
    │   └── .gitkeep                          # Keeps the empty workspace folder tracked in Git
    ├── 🧠 terraform_agent/                   # Bilingual (Marathi मराठी + English) ADK Agent package
    │   ├── __init__.py
    │   └── agent.py
    ├── 🧠 terraform_agent_marathi/           # Dedicated Marathi (मराठी) ADK Agent package
    │   ├── __init__.py
    │   └── agent.py
    └── 🧠 terraform_agent_english/           # Dedicated English ADK Agent package
        ├── __init__.py
        └── agent.py
```

### 🔍 Deep Dive Into Each Core File

<details open>
<summary><b>1️⃣ <code>tf-automation-agent/terraform_agent/agent.py</code> — The Agent Brain & Tools</b> (Click to collapse/expand)</summary>
<br />

This is the core implementation file containing the Marathi conversational instructions and eight tools (Terraform + Docker Sandboxes `sbx`):

* **Workspace Initialization**: Resolves `WORKSPACE_DIR` (`/app/workspace` inside Docker/`sbx`, or `tf-automation-agent/workspace` locally) and blocks path traversal via `target.is_relative_to(WORKSPACE_DIR)`.
* **`list_tf_files()` & `write_tf_file(filename, content)`**: Lists and writes validated `.tf` HCL configurations safely inside `WORKSPACE_DIR`.
* **`verify_terraform()`**: Runs `terraform fmt -recursive`, `terraform init -input=false`, `terraform validate`, and `terraform plan -input=false -no-color`.
* **`check_sbx_status()`**: Checks `sbx --version` & `sbx ls` to inspect active **Docker Sandboxes (`sbx`)** microVMs (or returns OS-specific `sbx` install instructions).
* **`deploy_to_sbx_sandbox(user_confirmed, sandbox_name, use_cloud, ...)` & `remove_sbx_sandbox(...)`**: Human-gated tools (`"sbx मंजूर"` required) that spin up an isolated **`sbx` microVM** (`sbx create`), execute infrastructure provisioning inside the microVM's private kernel/Docker engine (`sbx exec`), and publish ports (`sbx port publish`).
* **`apply_terraform(user_confirmed)` & `destroy_terraform(user_confirmed)`**: Human-gated tools (`"हो"` / `"मंजूर"` / `"approve"` required) for direct Terraform provisioning and teardown.
* **`root_agent`**: Instantiates `google.adk.agents.Agent` (`gemini-2.5-flash`) configured to always chat in **Marathi (मराठी)** and always offer **Option 1: Deploy in Docker Sandbox (`sbx`)** alongside **Option 2: Direct Terraform Apply**.

</details>

<details>
<summary><b>2️⃣ <code>tf-automation-agent/terraform_agent/__init__.py</code> — ADK Discovery Entrypoint</b></summary>
<br />

Exports `from .agent import root_agent`. When you run `adk web` or `adk run terraform_agent` from `/app`, Google ADK scans subdirectories for Python packages exporting `root_agent` and automatically registers `terraform_agent` in the UI dropdown.

</details>

<details>
<summary><b>3️⃣ <code>tf-automation-agent/Dockerfile</code> — Reproducible Runtime Container</b></summary>
<br />

Starts from `python:3.12-slim`, installs `curl`, `gnupg`, `git`, and the official **HashiCorp Terraform CLI** from `apt.releases.hashicorp.com`, installs `requirements.txt`, copies `terraform_agent/`, prepares `/app/workspace`, exposes port `8000`, and launches:
```dockerfile
CMD ["adk", "web", "--host", "0.0.0.0", "--port", "8000"]
```

</details>

<details>
<summary><b>4️⃣ <code>tf-automation-agent/workspace/</code> — Persistent State Volume</b></summary>
<br />

Mounted from your host machine (`./workspace:/app/workspace`) when running in Docker. All generated `.tf` files, `.terraform.lock.hcl`, and `terraform.tfstate` live here so your infrastructure state survives container restarts—while `.gitignore` ensures state files and secrets are never committed to Git.

</details>

<div align="right">
  <a href="#top"><img src="https://img.shields.io/badge/%E2%AC%86_Back_to_Top-1E293B?style=flat-square" alt="Back to Top" /></a>
</div>

<img src="assets/section-divider.svg" width="100%" alt="divider" />

<a id="sandbox-launcher"></a>
<a id="local-setup"></a>

## 📦 Setup Guide 0: Deploy with Docker Sandboxes (`sbx` microVM)

**Docker Sandboxes (`sbx`)** runs AI agents inside an **isolated microVM** with its own kernel and private Docker engine—either locally via hardware hypervisor or remotely on Docker Cloud (`--cloud`) without exposing your host Docker daemon.

### 1. Install `sbx` CLI & Authenticate
```powershell
# Windows (WinGet):
winget install Docker.sbx

# macOS (Homebrew):
brew trust docker/tap && brew install docker/tap/sbx

# Linux:
curl -fsSL https://get.docker.com | sudo SBX=1 sh
```
Then start the daemon & authenticate once:
```bash
sbx daemon start --detach --policy allow-all
sbx login
```

### 2. Allow All Outbound Network Traffic in `sbx` (Prevent Blocked Packages & Providers)

> [!IMPORTANT]
> By default, `sbx` restricts outbound network traffic (`deny-all` or `balanced`), which can block `apt.releases.hashicorp.com`, `registry.terraform.io`, `pypi.org`, or cloud provider APIs (GCP / AWS). Note that `sbx` requires **`"**"`** (double asterisk) to match all hosts—a single `"*"` is rejected.

```bash
# A) Live Allow-All (works immediately WITHOUT stopping running sandboxes):
sbx policy allow network --protocol tcp,udp "**"
sbx policy refresh

#    (Optional) Scope Allow-All ONLY to one specific sandbox:
sbx policy allow network --sandbox tf-adk-sbx --protocol tcp,udp "**"

# B) If you previously selected 'balanced' or 'deny-all', reset global policy to 'allow-all':
sbx --no-input policy reset --force && sbx policy init allow-all

# C) For Docker Cloud Sandboxes (--cloud):
sbx --cloud policy init allow-all
#    Or for a single cloud sandbox:
sbx --cloud policy init allow-all --sandbox tf-adk-sbx

# D) Check active rules or inspect what got blocked:
sbx policy ls
sbx policy log
```

### 3. Deploy Inside `sbx` MicroVM

<details open>
<summary><b>⚡ Direct <code>sbx</code> CLI Commands (Local microVM &amp; Cloud microVM)</b></summary>

```bash
# Option A: Local microVM Sandbox (port 8000 forwarded to localhost:8000)
sbx create --name tf-adk-sbx --publish 8000:8000 shell ./tf-automation-agent
sbx exec tf-adk-sbx sh -lc "docker compose up --build -d"
sbx port ls tf-adk-sbx

# Option B: Remote Docker Cloud Sandbox (--cloud) with Public URL
sbx --cloud create --name tf-adk-sbx shell
sbx --cloud cp ./tf-automation-agent tf-adk-sbx:/tmp/tf-automation-agent
sbx --cloud exec tf-adk-sbx sh -lc "cd /tmp/tf-automation-agent && docker compose up --build -d"
sbx --cloud port publish tf-adk-sbx 8000

# Option C: Declarative sbxenv.yaml
sbx env plan sbxenv.yaml
sbx env create sbxenv.yaml
sbx exec terraform-adk-sbx sh -lc "docker compose up --build -d"

# Manage / Tear Down anytime:
sbx ls
sbx rm --force tf-adk-sbx
```
</details>

---

## 💻 Manual Setup Guide 1: Local Machine (Standard Docker or Native Python)

[![Option A: Docker](https://img.shields.io/badge/Option_A-Docker_(Recommended)-2496ED?style=for-the-badge&logo=docker&logoColor=white)](#local-docker)
[![Option B: Native Python](https://img.shields.io/badge/Option_B-Native_Python_CLI-3776AB?style=for-the-badge&logo=python&logoColor=white)](#local-python)

### Prerequisites
* **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/apikey)
* **Docker Desktop** *(for Option A)* **OR** **Python 3.12+ & [Terraform CLI](https://developer.hashicorp.com/terraform/install)** *(for Option B)*

---

<a id="local-docker"></a>
### 🐳 Option A: Run Locally with Docker (Recommended)

#### Step 1 — Create `tf-automation-agent/.env`
Navigate into `tf-automation-agent/` and create a `.env` file:

```env
# Gemini Model Configuration (Google AI Studio)
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_API_KEY=your_gemini_api_key_here
MODEL_NAME=gemini-2.5-flash
```

#### Step 2 — Build the Container Image
```bash
cd tf-automation-agent
docker build -t adk-terraform-agent .
```

#### Step 3 — Launch the Agent Container

<details open>
<summary><b>🪟 Windows (PowerShell)</b></summary>

```powershell
docker run -it --rm `
  -p 8000:8000 `
  --env-file .env `
  -v "${PWD}/workspace:/app/workspace" `
  adk-terraform-agent
```
</details>

<details>
<summary><b>🍎 macOS / 🐧 Linux (Bash / Zsh)</b></summary>

```bash
docker run -it --rm \
  -p 8000:8000 \
  --env-file .env \
  -v "$(pwd)/workspace:/app/workspace" \
  adk-terraform-agent
```
</details>

#### Step 4 — Open the ADK Web Studio
Click below once the container is running:

[![Open Local Web UI](https://img.shields.io/badge/%F0%9F%8C%90_Open_ADK_Web_UI-http%3A%2F%2Flocalhost%3A8000-10B981?style=for-the-badge)](http://localhost:8000)

Select **`terraform_agent`** in the top-left agent selector and test with zero cloud credentials needed:
> 💬 *"Use the Terraform `local` and `random` providers to generate a random 16-character deployment ID and write it to `deployment-id.txt`."*

---

<a id="local-python"></a>
### 🐍 Option B: Run Locally Without Docker (Native Python)

> [!IMPORTANT]
> **Windows Users:** Always set `WORKSPACE_DIR` explicitly when running outside Docker on Windows so Python writes to `./workspace` rather than `C:\app\workspace`.

```powershell
cd tf-automation-agent

# 1. Create and activate virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# 2. Install Google ADK
pip install -r requirements.txt

# 3. Set workspace path (PowerShell example; use `export` on macOS/Linux)
$env:WORKSPACE_DIR = "$PWD\workspace"

# 4. Launch Web UI (http://localhost:8000) OR Interactive CLI
adk web --port 8000
# Or CLI mode:
# adk run terraform_agent
```

<div align="right">
  <a href="#top"><img src="https://img.shields.io/badge/%E2%AC%86_Back_to_Top-1E293B?style=flat-square" alt="Back to Top" /></a>
</div>

<img src="assets/section-divider.svg" width="100%" alt="divider" />

<a id="gcp-setup"></a>

## ☁️ Setup Guide 2: Google Cloud Platform (GCP)

[![Provision GCP Infra](https://img.shields.io/badge/Part_1-Provision_GCP_Resources-4285F4?style=for-the-badge&logo=googlecloud&logoColor=white)](#gcp-provision)
[![Deploy Agent on Cloud Run](https://img.shields.io/badge/Part_2-Host_Agent_on_GCP_Cloud_Run-34A853?style=for-the-badge&logo=googlecloud&logoColor=white)](#gcp-deploy)

<a id="gcp-provision"></a>
### Part 1: Configure the Agent to Provision GCP Infrastructure

#### 1. Authenticate with GCP & Create Service Account (or ADC)
```bash
# Authenticate gcloud CLI
gcloud auth login
gcloud config set project YOUR_GCP_PROJECT_ID

# Option 1 (Local Dev): Generate Application Default Credentials (ADC)
gcloud auth application-default login
```
*(Alternatively, create a Service Account with the IAM roles needed by your Terraform configs—such as `roles/storage.admin` or `roles/compute.admin`—and download `gcp-sa-key.json` outside the Git repo).*

#### 2. Configure `tf-automation-agent/.env` for GCP
You can power Gemini using **either** a Google AI Studio key **or** enterprise **Vertex AI**:

```env
# --- Option A: Use Vertex AI (No API key needed; uses GCP IAM!) ---
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=your-gcp-project-id
GOOGLE_CLOUD_LOCATION=us-central1
MODEL_NAME=gemini-2.5-flash

# --- Terraform Google Provider Defaults ---
GOOGLE_PROJECT=your-gcp-project-id
GOOGLE_REGION=us-central1
```

#### 3. Run Docker with GCP Credentials Mounted

<details open>
<summary><b>🔑 Mounting a Service Account Key JSON</b></summary>

```bash
docker run -it --rm \
  -p 8000:8000 \
  --env-file .env \
  -e GOOGLE_APPLICATION_CREDENTIALS=/gcp/creds.json \
  -v "/absolute/path/to/gcp-sa-key.json:/gcp/creds.json:ro" \
  -v "$(pwd)/workspace:/app/workspace" \
  adk-terraform-agent
```
</details>

<details>
<summary><b>🪪 Mounting Local <code>gcloud</code> Application Default Credentials (ADC)</b></summary>

```bash
# Linux / macOS (~/.config/gcloud/application_default_credentials.json)
# Windows (%APPDATA%/gcloud/application_default_credentials.json)
docker run -it --rm \
  -p 8000:8000 \
  --env-file .env \
  -e GOOGLE_APPLICATION_CREDENTIALS=/gcp/adc.json \
  -v "$HOME/.config/gcloud/application_default_credentials.json:/gcp/adc.json:ro" \
  -v "$(pwd)/workspace:/app/workspace" \
  adk-terraform-agent
```
</details>

---

<a id="gcp-deploy"></a>
### Part 2: Deploy & Host the Agent on GCP (Cloud Run)

Want your whole team to access the ADK Terraform Agent via HTTPS on Google Cloud? Deploy the container directly to **Cloud Run**:

> [!TIP]
> **State Persistence on Cloud Run:** Because Cloud Run containers are ephemeral, mount a **Cloud Storage FUSE volume** onto `/app/workspace` (shown below) **or** instruct the agent in your prompts to include a `backend "gcs" { bucket = "..." }` block in `main.tf`!

```bash
cd tf-automation-agent

# 1. Enable required GCP APIs
gcloud services enable run.googleapis.com cloudbuild.googleapis.com aiplatform.googleapis.com storage.googleapis.com

# 2. Create a GCS bucket to persist /app/workspace (.tf files & state)
gcloud storage buckets create gs://YOUR_GCP_PROJECT_ID-tf-workspace --location=us-central1

# 3. Build & Deploy directly to Cloud Run with Vertex AI + GCS Volume Mount
gcloud run deploy adk-terraform-agent \
  --source . \
  --region us-central1 \
  --port 8000 \
  --memory 2Gi \
  --cpu 2 \
  --timeout 600 \
  --no-allow-unauthenticated \
  --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_CLOUD_PROJECT=YOUR_GCP_PROJECT_ID,GOOGLE_CLOUD_LOCATION=us-central1,MODEL_NAME=gemini-2.5-flash" \
  --add-volume=name=tf-workspace,type=cloud-storage,bucket=YOUR_GCP_PROJECT_ID-tf-workspace \
  --add-volume-mount=volume=tf-workspace,mount-path=/app/workspace
```

Access your private Cloud Run agent securely via IAM proxy:
```bash
gcloud run services proxy adk-terraform-agent --region us-central1 --port 8000
```

<div align="right">
  <a href="#top"><img src="https://img.shields.io/badge/%E2%AC%86_Back_to_Top-1E293B?style=flat-square" alt="Back to Top" /></a>
</div>

<img src="assets/section-divider.svg" width="100%" alt="divider" />

<a id="aws-setup"></a>

## 🟧 Setup Guide 3: Amazon Web Services (AWS)

[![Provision AWS Infra](https://img.shields.io/badge/Part_1-Provision_AWS_Resources-FF9900?style=for-the-badge&logo=amazonwebservices&logoColor=white)](#aws-provision)
[![Deploy Agent on AWS](https://img.shields.io/badge/Part_2-Host_Agent_on_AWS_(ECR_%2B_EC2%2FECS)-232F3E?style=for-the-badge&logo=amazonwebservices&logoColor=white)](#aws-deploy)

<a id="aws-provision"></a>
### Part 1: Configure the Agent to Provision AWS Infrastructure

#### 1. Configure `tf-automation-agent/.env` with AWS Credentials
```env
# Gemini API Key
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_API_KEY=your_gemini_api_key_here
MODEL_NAME=gemini-2.5-flash

# AWS Provider Credentials (or mount ~/.aws below instead)
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_DEFAULT_REGION=us-east-1
# Optional if using temporary STS / SSO session tokens:
# AWS_SESSION_TOKEN=...
```

#### 2. Run the Container (Env Keys OR Mounted `~/.aws` Profile)

<details open>
<summary><b>🔑 Using <code>.env</code> Credentials</b></summary>

```bash
cd tf-automation-agent
docker run -it --rm \
  -p 8000:8000 \
  --env-file .env \
  -v "$(pwd)/workspace:/app/workspace" \
  adk-terraform-agent
```
</details>

<details>
<summary><b>🛡️ Using AWS SSO / Named Profile (<code>~/.aws</code> Read-Only Mount)</b></summary>

```bash
docker run -it --rm \
  -p 8000:8000 \
  --env-file .env \
  -e AWS_PROFILE=your-profile-name \
  -e AWS_SDK_LOAD_CONFIG=1 \
  -v "$HOME/.aws:/root/.aws:ro" \
  -v "$(pwd)/workspace:/app/workspace" \
  adk-terraform-agent
```
</details>

---

<a id="aws-deploy"></a>
### Part 2: Deploy & Host the Agent on AWS (ECR + EC2 / ECS)

#### Step 1 — Push Image to Amazon ECR
```bash
cd tf-automation-agent
export AWS_REGION=us-east-1
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# 1. Create ECR repository
aws ecr create-repository --repository-name adk-terraform-agent --region $AWS_REGION

# 2. Authenticate Docker to ECR
aws ecr get-login-password --region $AWS_REGION | \
  docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

# 3. Build, tag & push image
docker build -t adk-terraform-agent .
docker tag adk-terraform-agent:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/adk-terraform-agent:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/adk-terraform-agent:latest
```

#### Step 2 — Run on an EC2 Instance (with IAM Instance Profile & Persistent EBS Workspace)

> [!NOTE]
> Attaching an **IAM Role (Instance Profile)** to your EC2 host or ECS Task Role lets Terraform provision AWS resources **without storing any static `AWS_ACCESS_KEY_ID` secrets**! Terraform automatically discovers EC2/ECS metadata credentials.

```bash
# On your Amazon Linux 2023 / Ubuntu EC2 instance:
mkdir -p ~/tf-workspace

# Store Gemini API key securely (or pull from AWS Secrets Manager / SSM)
cat <<EOF > ~/.agent.env
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_API_KEY=your_gemini_api_key_here
MODEL_NAME=gemini-2.5-flash
AWS_DEFAULT_REGION=us-east-1
EOF

# Pull from ECR & run detached with automatic restart and persistent EBS volume
docker run -d --name adk-terraform-agent \
  --restart unless-stopped \
  -p 8000:8000 \
  --env-file ~/.agent.env \
  -v "$HOME/tf-workspace:/app/workspace" \
  $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/adk-terraform-agent:latest
```
*(For **ECS Fargate**, mount an **Amazon EFS** filesystem to `/app/workspace` or instruct the agent to configure `backend "s3"` in Terraform so state persists in S3 + DynamoDB locking).*

<div align="right">
  <a href="#top"><img src="https://img.shields.io/badge/%E2%AC%86_Back_to_Top-1E293B?style=flat-square" alt="Back to Top" /></a>
</div>

<img src="assets/section-divider.svg" width="100%" alt="divider" />

<a id="prompts"></a>

## 🚀 Ready-to-Use Example Prompts

Click any target environment below to copy a test prompt into the ADK Web UI:

<details open>
<summary><b>💻 Local Zero-Cloud Test Prompt (No AWS/GCP Account Needed)</b></summary>

```text
Create a Terraform configuration using the hashicorp/random and hashicorp/local providers that generates a random pet name and writes a JSON manifest file inside the workspace with the generated ID and timestamp. Run verification and show me the plan.
```
</details>

<details>
<summary><b>☁️ Google Cloud (GCP) Infrastructure Prompt</b></summary>

```text
Write modular Terraform files (providers.tf, variables.tf, main.tf, outputs.tf) for GCP in project "my-gcp-project" (us-central1) that creates a private Google Cloud Storage bucket with uniform bucket-level access, object versioning enabled, and a 30-day lifecycle rule to transition objects to Nearline storage. Verify the plan and wait for my approval.
```
</details>

<details>
<summary><b>🟧 Amazon Web Services (AWS) Infrastructure Prompt</b></summary>

```text
Generate Terraform code (providers.tf, main.tf, variables.tf, outputs.tf) in us-east-1 to provision a VPC (10.0.0.0/16) with two public subnets across two availability zones, an Internet Gateway, route table associations, and a locked-down S3 bucket with server-side AES256 encryption and public access blocked. Verify and show me the plan summary first.
```
</details>

---

## 🛠️ Troubleshooting & FAQ

<details open>
<summary><b>❓ Network requests, <code>apt-get</code>, or Terraform providers get blocked inside <code>sbx</code></b></summary>
<br />

Docker Sandboxes (`sbx`) blocks unlisted domains when initialized with `balanced` or `deny-all`. Allow all outbound traffic with:
```bash
# Without stopping running sandboxes (note: "**" is required, not "*"):
sbx policy allow network --protocol tcp,udp "**"
sbx policy refresh

# Or reset global local policy completely to allow-all:
sbx --no-input policy reset --force && sbx policy init allow-all

# For Cloud Sandboxes (--cloud):
sbx --cloud policy init allow-all
```
Use `sbx policy log` anytime to view blocked hostname requests.
</details>

<details>
<summary><b>❓ <code>Terraform CLI not found</code> when running locally</b></summary>
<br />

If running outside Docker (`adk web` / `adk run`), install Terraform and verify `terraform -version` works in your terminal, or use the **Docker** setup which pre-installs HashiCorp Terraform automatically.
</details>

<details>
<summary><b>❓ Files appear in <code>C:\app\workspace</code> on Windows</b></summary>
<br />

When running natively on Windows without Docker, set `$env:WORKSPACE_DIR = "$PWD\workspace"` before launching `adk web` so `agent.py` uses your project's `workspace/` folder.
</details>

<details>
<summary><b>❓ Changing the Gemini Model (e.g., Gemini 2.5 Pro or Flash)</b></summary>
<br />

Set `MODEL_NAME=gemini-2.5-pro` (or `gemini-2.5-flash`) in `tf-automation-agent/.env`. `agent.py` dynamically reads `os.getenv("MODEL_NAME", "gemini-2.0-flash")` at startup.
</details>

<br />

<div align="center">

<img src="assets/section-divider.svg" width="100%" alt="divider" />

### Built with ❤️ using **Google ADK**, **Gemini**, **Terraform**, and **Docker**

[![Back to Top](https://img.shields.io/badge/%E2%AC%86_Return_to_Top-844FBA?style=for-the-badge)](#top)

</div>
