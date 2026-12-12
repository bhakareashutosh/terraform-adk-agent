FROM python:3.12-slim

# Install dependencies and HashiCorp Terraform CLI
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl gnupg lsb-release ca-certificates git \
    && curl -fsSL https://apt.releases.hashicorp.com/gpg | gpg --dearmor -o \
/usr/share/keyrings/hashicorp-archive-keyring.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] \
https://apt.releases.hashicorp.com $(lsb_release -cs) main" \
       > /etc/apt/sources.list.d/hashicorp.list \
    && apt-get update && apt-get install -y --no-install-recommends terraform \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Keep shared tools & Terraform workspace outside /app/agents so /list-apps only scans valid ADK packages
COPY shared_tools.py /app/shared_tools.py
COPY terraform_agent/ /app/agents/terraform_agent/
COPY terraform_agent_marathi/ /app/agents/terraform_agent_marathi/
COPY terraform_agent_english/ /app/agents/terraform_agent_english/
RUN mkdir -p /app/workspace /tmp/.terraform

ENV PYTHONPATH=/app
ENV WORKSPACE_DIR=/app/workspace
ENV TF_DATA_DIR=/tmp/.terraform

WORKDIR /app/agents
EXPOSE 8000

# Launch ADK Web UI with wildcard CORS so localhost, 127.0.0.1, sbx port forwarding, and Cloud Run never fail /list-apps
CMD ["adk", "web", "--host", "0.0.0.0", "--port", "8000", "--allow_origins", "*"]
