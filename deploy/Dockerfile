FROM node:22-bookworm-slim AS codex

RUN npm install --global @openai/codex@0.144.6

FROM python:3.12-slim

WORKDIR /app

ARG KUBECTL_VERSION=v1.36.2
ARG HELM_VERSION=v4.2.3
ARG ARGOCD_VERSION=v3.4.5

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git openssh-client \
    && rm -rf /var/lib/apt/lists/*

COPY --from=codex /usr/local/bin/node /usr/local/bin/node
COPY --from=codex /usr/local/lib/node_modules/@openai/codex /usr/local/lib/node_modules/@openai/codex
RUN ln -s /usr/local/lib/node_modules/@openai/codex/bin/codex.js /usr/local/bin/codex

COPY deploy/install-clis.sh /usr/local/bin/install-clis
RUN KUBECTL_VERSION="$KUBECTL_VERSION" HELM_VERSION="$HELM_VERSION" ARGOCD_VERSION="$ARGOCD_VERSION" \
    /usr/local/bin/install-clis \
    && rm /usr/local/bin/install-clis

COPY pyproject.toml README.md ./
COPY agentic_infra/ ./agentic_infra/
COPY skills/ ./skills/
COPY AGENTS.md ./
RUN pip install --no-cache-dir .

EXPOSE 8000

CMD ["sh", "-c", "if [ -n \"$OPENAI_API_KEY\" ]; then printf '%s' \"$OPENAI_API_KEY\" | codex login --with-api-key >/dev/null; fi; exec fastapi run agentic_infra/app.py --host 0.0.0.0 --port 8000"]
