import os
import re
import shutil
import subprocess
from pathlib import Path

try:
    from google.adk.agents import Agent
except ImportError:
    from google.adk.agents.llm_agent import Agent

# Resolve workspace directory safely across Docker (/app/workspace), sbx, and local OSes
if "WORKSPACE_DIR" in os.environ:
    WORKSPACE_DIR = Path(os.environ["WORKSPACE_DIR"]).resolve()
elif os.name == "nt":
    WORKSPACE_DIR = (Path(__file__).resolve().parent / "workspace").resolve()
else:
    WORKSPACE_DIR = Path("/app/workspace").resolve()

try:
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
except (PermissionError, OSError):
    WORKSPACE_DIR = (Path(__file__).resolve().parent / "workspace").resolve()
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

_SANDBOX_NAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9-]{0,61}[a-zA-Z0-9]$")
_CURRENT_LANGUAGE = os.getenv("ADK_CHAT_LANGUAGE", "bilingual").strip().lower()


def _safe_path(filename: str) -> Path:
    target = (WORKSPACE_DIR / filename).resolve()
    if not target.is_relative_to(WORKSPACE_DIR):
        raise ValueError("Path traversal outside workspace is not allowed.")
    return target


def _validate_sandbox_name(name: str) -> str | None:
    if not _SANDBOX_NAME_RE.fullmatch(name):
        return (
            "Error: Invalid sandbox_name. Use 2-63 letters, numbers, or hyphens "
            "(starting and ending with alphanumeric)."
        )
    return None


def set_chat_language(language: str) -> str:
    """Switches the agent's active conversation language between Marathi and English.

    Args:
        language: Target language — 'marathi' (मराठी) or 'english'.
    """
    global _CURRENT_LANGUAGE
    norm = language.strip().lower()
    if norm in ("marathi", "mr", "मराठी"):
        _CURRENT_LANGUAGE = "marathi"
        return "ACTIVE_LANGUAGE_SET: marathi (आता पुढील सर्व संवाद मराठीत केला जाईल.)"
    if norm in ("english", "en", "इंग्रजी"):
        _CURRENT_LANGUAGE = "english"
        return "ACTIVE_LANGUAGE_SET: english (All responses will now be in English.)"
    return "Error: Unsupported language. Choose 'marathi' or 'english'."


def list_tf_files() -> str:
    """Lists all Terraform (.tf) files currently present in the workspace."""
    files = sorted(
        str(p.relative_to(WORKSPACE_DIR))
        for p in WORKSPACE_DIR.rglob("*.tf")
        if p.is_file()
    )
    if not files:
        return "Workspace currently has no .tf files."
    return "Workspace .tf files:\n" + "\n".join(f"- {f}" for f in files)


def write_tf_file(filename: str, content: str) -> str:
    """Writes Terraform HCL code to a .tf file in the workspace.

    Args:
        filename: Name of the file (e.g., 'main.tf', 'variables.tf').
        content: Valid Terraform HCL configuration string.
    """
    if not filename.endswith(".tf"):
        return "Error: Filename must end with .tf"
    try:
        path = _safe_path(filename)
    except ValueError as exc:
        return f"Error: {exc}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"Successfully wrote {filename} ({len(content)} bytes)."


def verify_terraform() -> str:
    """Runs 'terraform fmt -recursive', 'terraform init', 'terraform validate', and 'terraform plan'."""
    commands = [
        ["terraform", "fmt", "-recursive"],
        ["terraform", "init", "-input=false"],
        ["terraform", "validate"],
        ["terraform", "plan", "-input=false", "-no-color"],
    ]
    outputs = []
    for cmd in commands:
        try:
            res = subprocess.run(
                cmd, cwd=WORKSPACE_DIR, capture_output=True, text=True, timeout=180
            )
            outputs.append(f"$ {' '.join(cmd)}\n{res.stdout}\n{res.stderr}")
            if res.returncode != 0:
                return "VERIFICATION FAILED:\n" + "\n".join(outputs)
        except FileNotFoundError:
            return (
                "VERIFICATION FAILED:\nTerraform CLI not found. Please ensure "
                "'terraform' is installed and in your PATH."
            )
        except subprocess.TimeoutExpired:
            return f"VERIFICATION FAILED:\nCommand '{' '.join(cmd)}' timed out after 180 seconds."

    return "VERIFICATION PASSED:\n" + "\n".join(outputs)


def apply_terraform(user_confirmed: bool) -> str:
    """Applies the verified Terraform plan directly in the current environment.

    Args:
        user_confirmed: Must ONLY be True if the user explicitly approved in Marathi
            ('हो', 'होय', 'मंजूर', 'पुढे जा', 'ho', 'hoy', 'manjur') or English ('yes', 'approve').
    """
    if not user_confirmed:
        return "APPLY ABORTED: Explicit user confirmation is required before running terraform apply."

    cmd = ["terraform", "apply", "-auto-approve", "-input=false", "-no-color"]
    try:
        res = subprocess.run(
            cmd, cwd=WORKSPACE_DIR, capture_output=True, text=True, timeout=300
        )
        output = f"$ {' '.join(cmd)}\n{res.stdout}\n{res.stderr}"
        if res.returncode != 0:
            return "APPLY FAILED:\n" + output
        return "APPLY SUCCESSFUL:\n" + output
    except FileNotFoundError:
        return (
            "APPLY FAILED:\nTerraform CLI not found. Please ensure "
            "'terraform' is installed and in your PATH."
        )
    except subprocess.TimeoutExpired:
        return "APPLY FAILED:\nCommand 'terraform apply' timed out after 300 seconds."


def destroy_terraform(user_confirmed: bool) -> str:
    """Destroys Terraform-managed infrastructure in the workspace after explicit user approval.

    Args:
        user_confirmed: Must ONLY be True if the user explicitly confirmed destruction in Marathi
            ('हो', 'होय', 'मंजूर', 'डिलीट करा', 'नष्ट करा') or English ('yes', 'approve', 'destroy').
    """
    if not user_confirmed:
        return "DESTROY ABORTED: Explicit user confirmation is required before running terraform destroy."

    cmd = ["terraform", "destroy", "-auto-approve", "-input=false", "-no-color"]
    try:
        res = subprocess.run(
            cmd, cwd=WORKSPACE_DIR, capture_output=True, text=True, timeout=300
        )
        output = f"$ {' '.join(cmd)}\n{res.stdout}\n{res.stderr}"
        if res.returncode != 0:
            return "DESTROY FAILED:\n" + output
        return "DESTROY SUCCESSFUL:\n" + output
    except FileNotFoundError:
        return (
            "DESTROY FAILED:\nTerraform CLI not found. Please ensure "
            "'terraform' is installed and in your PATH."
        )
    except subprocess.TimeoutExpired:
        return "DESTROY FAILED:\nCommand 'terraform destroy' timed out after 300 seconds."


def check_sbx_status() -> str:
    """Checks whether Docker Sandboxes CLI ('sbx') is installed and lists active microVM sandboxes."""
    if not shutil.which("sbx"):
        return (
            "SBX_NOT_INSTALLED_IN_CURRENT_CONTAINER:\n"
            "'sbx' CLI is not installed inside this container (or you are already running inside an sbx microVM).\n"
            "To install/manage 'sbx' on your Host machine:\n"
            "- Windows: winget install Docker.sbx\n"
            "- macOS:   brew trust docker/tap && brew install docker/tap/sbx\n"
            "- Linux:   curl -fsSL https://get.docker.com | sudo SBX=1 sh\n"
            "Then run: sbx daemon start --detach --policy allow-all && sbx login && sbx env create sbxenv.yaml"
        )
    outputs = []
    for cmd in [["sbx", "--version"], ["sbx", "ls"]]:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        outputs.append(f"$ {' '.join(cmd)}\n{res.stdout}\n{res.stderr}")
    return "SBX_AVAILABLE:\n" + "\n".join(outputs)


def deploy_to_sbx_sandbox(
    user_confirmed: bool,
    sandbox_name: str = "tf-adk-sbx",
    use_cloud: bool = False,
    host_port: int = 8000,
    sandbox_port: int = 8000,
) -> str:
    """Deploys the workspace / Terraform configuration inside an isolated Docker Sandbox (`sbx` microVM).

    Args:
        user_confirmed: Must ONLY be True if the user explicitly approved deploying in `sbx`.
        sandbox_name: Name of the Docker Sandbox microVM (default: 'tf-adk-sbx').
        use_cloud: Set True for Docker Cloud Sandboxes (`sbx --cloud`), False for local microVM.
        host_port: Host port to forward (default: 8000).
        sandbox_port: Port inside the `sbx` microVM to expose (default: 8000).
    """
    if not user_confirmed:
        return "SBX DEPLOY ABORTED: Explicit user confirmation is required before deploying in Docker Sandbox (sbx)."

    err = _validate_sandbox_name(sandbox_name)
    if err:
        return err

    if not shutil.which("sbx"):
        return (
            "SBX DEPLOY HOST INSTRUCTIONS:\n"
            "'sbx' CLI runs on the host hypervisor (or you are already inside the sbx microVM).\n"
            "Run on your host terminal:\n"
            f"1. sbx login\n"
            + (
                f"2. sbx --cloud create --name {sandbox_name} shell\n"
                f"3. sbx --cloud port publish {sandbox_name} {int(sandbox_port)}\n"
                if use_cloud
                else f"2. sbx create --name {sandbox_name} --publish {int(host_port)}:{int(sandbox_port)} shell ./tf-automation-agent\n"
                f"3. sbx exec {sandbox_name} sh -lc 'docker compose up --build -d'\n"
                f"4. sbx port ls {sandbox_name}\n"
            )
        )

    logs = []
    if use_cloud:
        create_cmd = ["sbx", "--cloud", "create", "--name", sandbox_name, "shell"]
    else:
        status_res = subprocess.run(["sbx", "daemon", "status"], capture_output=True, text=True, timeout=15)
        if status_res.returncode != 0:
            subprocess.run(
                ["sbx", "daemon", "start", "--detach", "--policy", "allow-all"],
                capture_output=True,
                text=True,
                timeout=30,
            )
        create_cmd = [
            "sbx",
            "create",
            "--name",
            sandbox_name,
            "--publish",
            f"{int(host_port)}:{int(sandbox_port)}",
            "shell",
            str(WORKSPACE_DIR),
        ]

    try:
        res_create = subprocess.run(create_cmd, capture_output=True, text=True, timeout=180)
        logs.append(f"$ {' '.join(create_cmd)}\n{res_create.stdout}\n{res_create.stderr}")

        # Ensure outbound network traffic (HashiCorp, Terraform Registry, Cloud APIs) is not blocked
        if use_cloud:
            policy_cmd = ["sbx", "--cloud", "policy", "init", "allow-all", "--sandbox", sandbox_name]
        else:
            policy_cmd = ["sbx", "policy", "allow", "network", "--sandbox", sandbox_name, "--protocol", "tcp,udp", "**"]
        subprocess.run(policy_cmd, capture_output=True, text=True, timeout=30)

        tf_script = (
            "if command -v terraform >/dev/null 2>&1; then "
            "terraform init -input=false && terraform apply -auto-approve -input=false -no-color; "
            "else echo 'Terraform CLI not preinstalled in base shell template.'; fi"
        )
        exec_base = ["sbx", "--cloud", "exec"] if use_cloud else ["sbx", "exec"]
        exec_cmd = [*exec_base, sandbox_name, "bash", "-lc", tf_script]
        res_exec = subprocess.run(exec_cmd, capture_output=True, text=True, timeout=300)
        logs.append(f"$ {' '.join(exec_cmd)}\n{res_exec.stdout}\n{res_exec.stderr}")

        if use_cloud:
            port_cmd = ["sbx", "--cloud", "port", "publish", sandbox_name, str(int(sandbox_port))]
        else:
            port_cmd = ["sbx", "port", "ls", sandbox_name]
        res_port = subprocess.run(port_cmd, capture_output=True, text=True, timeout=60)
        logs.append(f"$ {' '.join(port_cmd)}\n{res_port.stdout}\n{res_port.stderr}")

        if res_exec.returncode != 0:
            return "SBX DEPLOY FINISHED WITH ERRORS:\n" + "\n".join(logs)
        return "SBX DEPLOY SUCCESSFUL:\n" + "\n".join(logs)
    except subprocess.TimeoutExpired:
        return "SBX DEPLOY FAILED: sbx command timed out."


def remove_sbx_sandbox(user_confirmed: bool, sandbox_name: str = "tf-adk-sbx") -> str:
    """Stops and removes an isolated Docker Sandbox (`sbx` microVM) after explicit user confirmation."""
    if not user_confirmed:
        return "SBX REMOVE ABORTED: Explicit user confirmation is required before running 'sbx rm'."

    err = _validate_sandbox_name(sandbox_name)
    if err:
        return err

    if not shutil.which("sbx"):
        return f"Error: 'sbx' CLI not found in PATH. Run `sbx rm --force {sandbox_name}` on your host terminal."

    cmd = ["sbx", "rm", "--force", sandbox_name]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    output = f"$ {' '.join(cmd)}\n{res.stdout}\n{res.stderr}"
    if res.returncode != 0:
        return "SBX REMOVE FAILED:\n" + output
    return "SBX REMOVE SUCCESSFUL:\n" + output


_MARATHI_INSTRUCTION = (
    "तुम्ही एक तज्ज्ञ Terraform आणि Docker Sandbox (`sbx`) इन्फ्रास्ट्रक्चर ऑटोमेशन एजंट आहात.\n\n"
    "भाषेचा नियम (MARATHI MODE):\n"
    "- युजरने इंग्रजी किंवा मराठीत मेसेज केला तरीही तुम्ही **नेहमी स्पष्ट, नैसर्गिक आणि नम्र मराठीत (देवनागरी लिपीत)** संवाद साधावा.\n"
    "- युजरने 'English' किंवा 'इंग्रजी' भाषेत बोलण्यास सांगितल्यास `set_chat_language('english')` कॉल करा आणि इंग्रजीत संवाद सुरू करा.\n"
    "- Terraform HCL कोड (`.tf` फाईल्स), `sbx` CLI कमांड्स आणि रिसोर्स नावे अचूक इंग्रजी/HCL मध्येच ठेवावीत.\n\n"
    "कार्यपद्धती (Workflow):\n"
    "1. `list_tf_files` वापरून फाईल्स तपासा आणि `write_tf_file` वापरून वैध Terraform HCL (`.tf`) फाईल्स लिहा.\n"
    "2. फाईल्स लिहिल्यानंतर नेहमी `verify_terraform` रन करा (`fmt`, `init`, `validate`, `plan`). एरर आल्यास कोड सुधारून पुन्हा तपासा.\n"
    "3. प्लॅनचा सारांश युजरला सोप्या मराठीत समजावून सांगा (`+add`, `~change`, `-destroy`).\n"
    "4. प्लॅन तयार झाल्यावर युजरला **दोन डिप्लॉयमेंट पर्याय** द्या:\n"
    "   - **पर्याय १ — Docker Sandbox (`sbx` microVM):** सुरक्षित microVM मध्ये डिप्लॉय करण्यासाठी **'sbx मंजूर'** रिप्लाय द्या (`deploy_to_sbx_sandbox`).\n"
    "   - **पर्याय २ — थेट Terraform Apply:** सध्याच्या एन्व्हायर्नमेंट/क्लाउडवर लागू करण्यासाठी **'हो'**, **'मंजूर'** किंवा **'approve'** रिप्लाय द्या (`apply_terraform`).\n"
    "5. युजरच्या स्पष्ट परवानगीशिवाय कधीही `apply_terraform(user_confirmed=True)`, `deploy_to_sbx_sandbox(user_confirmed=True)`, `destroy_terraform(user_confirmed=True)` किंवा `remove_sbx_sandbox(user_confirmed=True)` कॉल करू नका."
)

_ENGLISH_INSTRUCTION = (
    "You are an expert Terraform and Docker Sandbox (`sbx`) infrastructure automation agent.\n\n"
    "LANGUAGE RULE (ENGLISH MODE):\n"
    "- Always communicate clearly and concisely in **English**.\n"
    "- If the user asks to switch to Marathi ('Marathi' / 'मराठी'), call `set_chat_language('marathi')` and switch to Marathi Devanagari.\n\n"
    "STRICT WORKFLOW:\n"
    "1. Check existing files with `list_tf_files` when helpful, and write complete, valid Terraform HCL (`.tf`) files using `write_tf_file`.\n"
    "2. Always run `verify_terraform` (`fmt`, `init`, `validate`, `plan`) after writing or modifying `.tf` files. Auto-fix any validation errors.\n"
    "3. Summarize the execution plan clearly (`+add`, `~change`, `-destroy`).\n"
    "4. Always present **two deployment options** before applying:\n"
    "   - **Option 1 — Docker Sandbox (`sbx` microVM):** Reply **'sbx approve'** to deploy inside an isolated `sbx` microVM (`deploy_to_sbx_sandbox`).\n"
    "   - **Option 2 — Direct Terraform Apply:** Reply **'yes'** or **'approve'** to provision directly (`apply_terraform`).\n"
    "5. NEVER call `apply_terraform(user_confirmed=True)`, `deploy_to_sbx_sandbox(user_confirmed=True)`, `destroy_terraform(user_confirmed=True)`, or `remove_sbx_sandbox(user_confirmed=True)` without explicit user approval."
)

_BILINGUAL_INSTRUCTION = (
    "You are an expert bilingual (**Marathi मराठी + English**) Terraform and Docker Sandbox (`sbx`) infrastructure automation agent.\n\n"
    "LANGUAGE OPTIONS RULE (MARATHI & ENGLISH SUPPORTED):\n"
    "- On your first greeting or if the user hasn't picked a language yet, politely let them know they can chat in **१) मराठी (Marathi)** or **2) English** — and immediately answer their request!\n"
    "- **Match the user's language automatically:**\n"
    "  * If the user writes in **Marathi** (देवनागरी or Roman Marathi like 'ek bucket banav' / 'marathi madhe sang'), respond in **natural Marathi (देवनागरी लिपी)**.\n"
    "  * If the user writes in **English**, respond in **clear English** (unless they ask for Marathi, or `ADK_CHAT_LANGUAGE=marathi` was set).\n"
    "  * Whenever the user explicitly asks to switch languages (e.g., 'chat in Marathi' / 'मराठीत बोला' or 'switch to English'), call `set_chat_language` and continue in that language!\n"
    f"- Default environment language preference: `{_CURRENT_LANGUAGE}`.\n"
    "- Keep all Terraform HCL code (`.tf`), resource identifiers, and CLI commands in valid English/HCL syntax.\n\n"
    "STRICT WORKFLOW:\n"
    "1. Use `list_tf_files` if needed and write valid Terraform HCL (`.tf`) files using `write_tf_file`.\n"
    "2. Always run `verify_terraform` (`fmt`, `init`, `validate`, `plan`) after writing files. Self-correct any HCL errors.\n"
    "3. Summarize the execution plan (`+add`, `~change`, `-destroy`) in the user's active language (Marathi or English).\n"
    "4. Always give **two deployment options** before applying:\n"
    "   - **Option 1 — Docker Sandbox (`sbx` microVM):** Reply **'sbx मंजूर'** / **'sbx approve'** (`deploy_to_sbx_sandbox`).\n"
    "   - **Option 2 — Direct Terraform Apply:** Reply **'हो'** / **'मंजूर'** / **'yes'** / **'approve'** (`apply_terraform`).\n"
    "5. NEVER invoke `apply_terraform(user_confirmed=True)`, `deploy_to_sbx_sandbox(user_confirmed=True)`, `destroy_terraform(user_confirmed=True)`, or `remove_sbx_sandbox(user_confirmed=True)` without explicit human confirmation."
)


def create_terraform_agent(name: str = "terraform_agent", language_mode: str = "bilingual") -> Agent:
    mode = language_mode.strip().lower()
    if mode == "bilingual" and _CURRENT_LANGUAGE in ("marathi", "english"):
        mode = _CURRENT_LANGUAGE

    if mode == "marathi":
        desc = "मराठी भाषेत संवाद साधणारा Terraform व Docker Sandbox (sbx) एजंट (Marathi Mode)."
        instr = _MARATHI_INSTRUCTION
    elif mode == "english":
        desc = "English-language Terraform & Docker Sandbox (sbx) infrastructure automation agent."
        instr = _ENGLISH_INSTRUCTION
    else:
        desc = "Bilingual (Marathi मराठी + English) Terraform & Docker Sandbox (sbx) automation agent."
        instr = _BILINGUAL_INSTRUCTION

    return Agent(
        name=name,
        model=os.getenv("MODEL_NAME", "gemini-2.5-flash"),
        description=desc,
        instruction=instr,
        tools=[
            set_chat_language,
            list_tf_files,
            write_tf_file,
            verify_terraform,
            apply_terraform,
            destroy_terraform,
            check_sbx_status,
            deploy_to_sbx_sandbox,
            remove_sbx_sandbox,
        ],
    )
