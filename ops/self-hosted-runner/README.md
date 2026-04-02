# Self-Hosted GitHub Actions Runner (GCP VM)

This repo's GitHub Actions workflows are configured to run on **self-hosted** runners with labels:

- CI: `runs-on: [self-hosted, gcp-ci]`
- Deploy: `runs-on: [self-hosted, gcp-deploy]`

## Why
GitHub-hosted Actions minutes/credits can be exhausted; self-hosted runners execute jobs on your own compute.

## What The Workflows Need
- CI (`.github/workflows/ci.yml`): Ubuntu-like environment, Python 3.12, Node 20, `uv`, `npm`.
- Deploy (`.github/workflows/deploy.yml`): Docker Engine, outbound access to Google APIs, and ability to run `google-github-actions/*` actions.

## Recommended Topology
- **One GCE VM** (e2-standard-2) running **two runner agents** on the same host:
  - Runner agent #1: label `gcp-ci` (for CI only)
  - Runner agent #2: label `gcp-deploy` (for deploy only)

This keeps scheduling separated (even though it is still one VM).

## GitHub Org Setup (Boot41 org admin)
1. In GitHub org settings, create runner groups:
   - `boot41-ci` with access to `Boot41/dna`
   - `boot41-deploy` with access to `Boot41/dna`
2. Register runners into the correct group (or move them into the group after registration).

Note: creating runner groups via API requires org admin permissions (`admin:org` scope or fine-grained runners permissions).

## GCP VM Setup (Ubuntu)
1. Create a GCE VM:
   - Machine type: `e2-standard-2`
   - Boot disk: Ubuntu 22.04 LTS or 24.04 LTS
   - Disk size: 60GB recommended (Docker layers)
   - No inbound firewall required for the runner
2. SSH into the VM and run (from this repo or by copying the script):

```bash
sudo bash ops/self-hosted-runner/gcp-ubuntu-setup.sh
```

This installs Docker + tooling and creates a `gha` user.

## Register Runner Agents (on the VM)
Do this as `gha`.

Get an **org runner registration token** from GitHub org settings, then run:

```bash
sudo -iu gha

# Helper: download the latest GitHub Actions runner (Linux x64)
get_runner() {
  local version
  version="$(curl -fsSL https://api.github.com/repos/actions/runner/releases/latest | jq -r .tag_name | sed 's/^v//')"
  curl -fsSLO "https://github.com/actions/runner/releases/download/v${version}/actions-runner-linux-x64-${version}.tar.gz"
  tar xzf "actions-runner-linux-x64-${version}.tar.gz"
  ./bin/installdependencies.sh
}

# CI runner
mkdir -p ~/actions-runner-ci && cd ~/actions-runner-ci
get_runner
./config.sh \
  --url https://github.com/Boot41 \
  --token <ORG_RUNNER_TOKEN> \
  --name boot41-gcp-ci-1 \
  --labels gcp-ci \
  --runnergroup boot41-ci
sudo ./svc.sh install
sudo ./svc.sh start

# Deploy runner
mkdir -p ~/actions-runner-deploy && cd ~/actions-runner-deploy
get_runner
./config.sh \
  --url https://github.com/Boot41 \
  --token <ORG_RUNNER_TOKEN> \
  --name boot41-gcp-deploy-1 \
  --labels gcp-deploy \
  --runnergroup boot41-deploy
sudo ./svc.sh install
sudo ./svc.sh start
```

## Validation
- In GitHub org settings, confirm both runners show as **Online**.
- Push a commit to a branch: `ci` should run on `gcp-ci`.
- Push/merge to `main`: `deploy` should run on `gcp-deploy`.

## Troubleshooting
- If deploy fails with `docker: command not found`: Docker is not installed or runner user lacks permissions.
- If `docker build` fails with permission denied: ensure `gha` is in the `docker` group and re-login.
- If jobs are stuck "Waiting for a runner": labels or runner group repo access is mismatched.
