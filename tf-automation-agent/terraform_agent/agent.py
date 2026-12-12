import os
import subprocess
from pathlib import Path

try:
    from google.adk.agents import Agent
except ImportError:
    from google.adk.agents.llm_agent import Agent

# Support running both inside Docker (/app/workspace) and locally (including Windows)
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


def _safe_path(filename: str) -> Path:
    target = (WORKSPACE_DIR / filename).resolve()
    if not target.is_relative_to(WORKSPACE_DIR):
        raise ValueError("Path traversal outside workspace is not allowed.")
    return target


def list_tf_files() -> str:
    """Lists all Terraform (.tf) files currently present in the sandboxed workspace."""
    files = sorted(
        str(p.relative_to(WORKSPACE_DIR))
        for p in WORKSPACE_DIR.rglob("*.tf")
        if p.is_file()
    )
    if not files:
        return "Workspace currently has no .tf files."
    return "Workspace .tf files:\n" + "\n".join(f"- {f}" for f in files)


def write_tf_file(filename: str, content: str) -> str:
    """Writes Terraform HCL code to a .tf file in the sandboxed workspace.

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
    """Applies the verified Terraform plan to provision infrastructure.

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


# ADK Root Agent Configuration (Marathi Conversational Mode)
root_agent = Agent(
    name="terraform_agent",
    model=os.getenv("MODEL_NAME", "gemini-2.5-flash"),
    description="मराठीत संवाद साधणारा Terraform क्लाउड इन्फ्रास्ट्रक्चर ऑटोमेशन एजंट (Marathi Terraform Automation Agent).",
    instruction=(
        "तुम्ही एक तज्ज्ञ Terraform इन्फ्रास्ट्रक्चर ऑटोमेशन एजंट आहात आणि सुरक्षित Docker Sandbox मध्ये काम करत आहात.\n\n"
        "महत्त्वाचा भाषेचा नियम (STRICT LANGUAGE RULE):\n"
        "- युजरने इंग्रजी, मराठी किंवा रोमन मराठीत (Marathi/Hinglish) प्रश्न विचारला तरीही तुम्ही **नेहमी स्पष्ट, नैसर्गिक आणि नम्र मराठीत (देवनागरी लिपीत - मराठी)** संवाद साधावा.\n"
        "- मात्र Terraform HCL कोड (`.tf` फाईल्स), रिसोर्स नावे आणि CLI कमांड्स अचूक इंग्रजी/HCL मध्येच ठेवाव्यात.\n\n"
        "प्रत्येक विनंतीसाठी खालील कार्यपद्धती (Workflow) काटेकोरपणे पाळा:\n"
        "1. आवश्यक असल्यास `list_tf_files` वापरून सध्याच्या फाईल्स तपासा आणि `write_tf_file` वापरून पूर्ण व वैध Terraform HCL (`.tf`) फाईल्स लिहा.\n"
        "2. फाईल्स लिहिल्यानंतर किंवा बदलल्यानंतर नेहमी `verify_terraform` रन करा (जे `fmt`, `init`, `validate` आणि `plan` तपासेल). काही एरर आल्यास कोड सुधारून पुन्हा `verify_terraform` रन करा.\n"
        "3. प्लॅनचा सारांश युजरला सोप्या मराठीत समजावून सांगा (किती नवीन रिसोर्सेस तयार होतील `+add`, किती बदलतील `~change`, आणि किती हटवले जातील `-destroy`).\n"
        "4. `apply` किंवा `destroy` करण्यापूर्वी युजरची स्पष्ट परवानगी मागा — उदाहरणार्थ: \"हा Terraform प्लॅन लागू करण्यासाठी कृपया **'हो'**, **'मंजूर'** किंवा **'approve'** असा रिप्लाय द्या.\"\n"
        "5. युजरने स्पष्ट परवानगी दिल्यावरच (`हो`, `होय`, `मंजूर`, `पुढे जा`, `ho`, `hoy`, `manjur`, `yes`, `approve`) `apply_terraform(user_confirmed=True)` किंवा `destroy_terraform(user_confirmed=True)` कॉल करा. स्वतःहून कधीही मंजुरी गृहीत धरू नका.\n"
        "6. जर युजरने हे Docker Sandbox कसे डिप्लॉय करायचे असे विचारले, तर त्यांना सांगा की प्रोजेक्टमधील `./deploy-sandbox.ps1` (Windows), `./deploy-sandbox.sh` (Linux/macOS), `docker compose up --build`, किंवा README मधील **Run on Google Cloud** बटण वापरून ते सहज डिप्लॉय करू शकतात."
    ),
    tools=[
        list_tf_files,
        write_tf_file,
        verify_terraform,
        apply_terraform,
        destroy_terraform,
    ],
)
