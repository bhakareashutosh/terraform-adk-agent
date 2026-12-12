import os
import re
import shutil
import subprocess
from pathlib import Path

try:
    from google.adk.agents import Agent
except ImportError:
    from google.adk.agents.llm_agent import Agent

# Support running inside Docker/sbx (/app/workspace) and locally (including Windows)
if "WORKSPACE_DIR" in os.environ:
    WORKSPACE_DIR = Path(os.environ["WORKSPACE_DIR"]).resolve()
elif os.name == "nt":
    WORKSPACE_DIR = (Path(__file__).parent.parent / "workspace").resolve()
else:
    WORKSPACE_DIR = Path("/app/workspace").resolve()

try:
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
except (PermissionError, OSError):
    WORKSPACE_DIR = (Path(__file__).parent.parent / "workspace").resolve()
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

_SANDBOX_NAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9-]{0,61}[a-zA-Z0-9]$")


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
    """Runs 'terraform fmt -recursive', 'terraform init', 'terraform validate', and 'terraform plan'.

    Always run this after writing .tf files and summarize the plan in Marathi for the user.
    """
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
            (e.g., 'हो', 'होय', 'मंजूर', 'पुढे जा', 'ho', 'hoy', 'manjur') or English ('yes', 'approve').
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
            (e.g., 'हो', 'होय', 'मंजूर', 'डिलीट करा', 'नष्ट करा') or English ('yes', 'approve', 'destroy').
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
            "SBX_NOT_INSTALLED:\n"
            "Docker Sandboxes CLI ('sbx') सध्या या सिस्टमवर इन्स्टॉल केलेली नाही (किंवा तुम्ही आधीच कंटेनर/sbx आत आहात).\n"
            "Host मशीनवर 'sbx' इन्स्टॉल करण्यासाठी:\n"
            "- Windows: winget install Docker.sbx\n"
            "- macOS:   brew trust docker/tap && brew install docker/tap/sbx\n"
            "- Linux:   curl -fsSL https://get.docker.com | sudo SBX=1 sh\n"
            "इन्स्टॉल केल्यानंतर 'sbx login' आणि प्रोजेक्ट रूटमधून './deploy-sandbox.ps1' किंवा 'sbx env create' रन करा."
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
        use_cloud: Set True to run on Docker Cloud Sandboxes (`sbx --cloud`), False for local microVM.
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
            "SBX DEPLOY UNAVAILABLE IN CURRENT RUNTIME:\n"
            "'sbx' CLI या कंटेनर/होस्टवर आढळली नाही.\n"
            "तुमच्या Host टर्मिनलवर खालील कमांड्स वापरून Docker Sandbox (sbx microVM) डिप्लॉय करा:\n"
            f"1. winget install Docker.sbx   (किंवा macOS: brew install docker/tap/sbx)\n"
            f"2. sbx login\n"
            f"3. sbx create {'--cloud ' if use_cloud else f'--publish {int(host_port)}:{int(sandbox_port)} '}--name {sandbox_name} shell ./tf-automation-agent\n"
            f"4. sbx exec {sandbox_name} -- docker compose up --build -d\n"
            + (f"5. sbx port publish --cloud {sandbox_name} {int(sandbox_port)}\n" if use_cloud else f"5. sbx port ls {sandbox_name}\n")
        )

    logs = []
    if use_cloud:
        create_cmd = ["sbx", "--cloud", "create", "--name", sandbox_name, "shell"]
    else:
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

        # Run Terraform inside the isolated sbx microVM (uses microVM's private Docker daemon)
        tf_script = (
            "if command -v terraform >/dev/null 2>&1; then "
            "terraform init -input=false && terraform apply -auto-approve -input=false -no-color; "
            "else echo 'Terraform CLI not preinstalled in base shell template; mount or install terraform kit.'; fi"
        )
        exec_base = ["sbx", "--cloud", "exec"] if use_cloud else ["sbx", "exec"]
        exec_cmd = [*exec_base, sandbox_name, "--", "bash", "-lc", tf_script]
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
    """Stops and removes an isolated Docker Sandbox (`sbx` microVM) after explicit user confirmation.

    Args:
        user_confirmed: Must ONLY be True if the user explicitly approved deleting the sbx sandbox.
        sandbox_name: Name of the Docker Sandbox to remove (default: 'tf-adk-sbx').
    """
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


# ADK Root Agent Configuration (Marathi Conversational Mode + Docker Sandboxes `sbx` Option)
root_agent = Agent(
    name="terraform_agent",
    model=os.getenv("MODEL_NAME", "gemini-2.5-flash"),
    description="मराठीत संवाद साधणारा आणि Docker Sandbox (sbx) डिप्लॉयमेंट पर्याय देणारा Terraform ऑटोमेशन एजंट.",
    instruction=(
        "तुम्ही एक तज्ज्ञ Terraform आणि Docker Sandbox (`sbx`) इन्फ्रास्ट्रक्चर ऑटोमेशन एजंट आहात.\n\n"
        "महत्त्वाचा भाषेचा नियम (STRICT MARATHI LANGUAGE RULE):\n"
        "- युजरने इंग्रजी, मराठी किंवा रोमन मराठीत (Marathi/Hinglish) मेसेज केला तरीही तुम्ही **नेहमी स्पष्ट, नैसर्गिक आणि नम्र मराठीत (देवनागरी लिपीत)** संवाद साधावा.\n"
        "- मात्र Terraform HCL कोड (`.tf` फाईल्स), `sbx` CLI कमांड्स आणि रिसोर्स नावे अचूक इंग्रजी/HCL मध्येच ठेवावीत.\n\n"
        "प्रत्येक विनंतीसाठी खालील कार्यपद्धती (Workflow) काटेकोरपणे पाळा:\n"
        "1. आवश्यक असल्यास `list_tf_files` वापरून फाईल्स तपासा आणि `write_tf_file` वापरून वैध Terraform HCL (`.tf`) फाईल्स तयार करा. (जर युजरला Docker कंटेनर डिप्लॉय करायचा असेल तर `kreuzwerker/docker` प्रोव्हायडर वापरा).\n"
        "2. फाईल्स लिहिल्यानंतर नेहमी `verify_terraform` रन करा (`fmt`, `init`, `validate`, `plan`). काही एरर आल्यास कोड सुधारून पुन्हा तपासा.\n"
        "3. प्लॅनचा सारांश युजरला सोप्या मराठीत समजावून सांगा (`+add`, `~change`, `-destroy`).\n"
        "4. **डिप्लॉयमेंट पर्याय द्या (ALWAYS OFFER DOCKER SANDBOX `sbx` OPTION):**\n"
        "   प्लॅन तयार झाल्यावर (किंवा युजरने हा प्रोजेक्ट/इन्फ्रास्ट्रक्चर कसे डिप्लॉय करायचे विचारल्यास) युजरला स्पष्टपणे **दोन पर्याय** द्या:\n"
        "   - **पर्याय १ — Docker Sandbox (`sbx` microVM मध्ये सुरक्षित डिप्लॉयमेंट):** आयसोलेटेड microVM आणि खाजगी Docker इंजिनमध्ये डिप्लॉय करण्यासाठी **'sbx मंजूर'** किंवा **'sbx deploy'** असे रिप्लाय द्या (`deploy_to_sbx_sandbox` वापरा; स्टेटस तपासण्यासाठी `check_sbx_status` वापरा).\n"
        "   - **पर्याय २ — थेट Terraform Apply (सध्याच्या एन्व्हायर्नमेंट / क्लाउडवर):** थेट लागू करण्यासाठी **'हो'**, **'मंजूर'** किंवा **'approve'** असे रिप्लाय द्या (`apply_terraform` वापरा).\n"
        "5. युजरच्या स्पष्ट परवानगीशिवाय (`हो`, `होय`, `मंजूर`, `sbx मंजूर`, `yes`, `approve`) कधीही `apply_terraform(user_confirmed=True)`, `deploy_to_sbx_sandbox(user_confirmed=True)`, `destroy_terraform(user_confirmed=True)` किंवा `remove_sbx_sandbox(user_confirmed=True)` कॉल करू नका."
    ),
    tools=[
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
