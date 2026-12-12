import sys
from pathlib import Path

for _parent in Path(__file__).resolve().parents[:3]:
    if (_parent / "shared_tools.py").exists() and str(_parent) not in sys.path:
        sys.path.insert(0, str(_parent))
        break

from shared_tools import create_terraform_agent

# Dedicated Marathi (मराठी) option in ADK Web UI dropdown
root_agent = create_terraform_agent(name="terraform_agent_marathi", language_mode="marathi")
