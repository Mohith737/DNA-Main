#!/usr/bin/env bash
set -euo pipefail

# Basic setup for a GCE Ubuntu VM to run GitHub Actions self-hosted runners.
# This script:
# - installs baseline tooling
# - installs Docker Engine
# - creates a dedicated user `gha` with docker access
# - enables Docker service

export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates \
  curl \
  git \
  gnupg \
  lsb-release \
  jq \
  unzip \
  tar

# Install Docker Engine (official repo)
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
chmod a+r /etc/apt/keyrings/docker.gpg

ARCH="$(dpkg --print-architecture)"
CODENAME="$(. /etc/os-release && echo "${VERSION_CODENAME}")"

echo \
  "deb [arch=${ARCH} signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu ${CODENAME} stable" \
  > /etc/apt/sources.list.d/docker.list

apt-get update
apt-get install -y --no-install-recommends \
  docker-ce \
  docker-ce-cli \
  containerd.io \
  docker-buildx-plugin \
  docker-compose-plugin

systemctl enable --now docker

# Create runner user
if ! id gha >/dev/null 2>&1; then
  useradd -m -s /bin/bash gha
fi
usermod -aG docker gha

cat <<'BANNER'

Setup complete.

Next steps:
1) (Optional) log out / log in for group membership to take effect.
2) As user `gha`, download and configure GitHub Actions runner in two dirs:
   - ~/actions-runner-ci with label gcp-ci
   - ~/actions-runner-deploy with label gcp-deploy

BANNER
