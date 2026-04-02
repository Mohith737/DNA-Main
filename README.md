# DNA Main

DNA Main is an enterprise-style application platform with a React frontend, Python backend, CLI tooling, architecture documentation, and workflow-oriented server components. The repository includes testing, deployment workflows, and domain-focused backend modules.

## Tech Stack

- React with TypeScript and Vite
- Python backend services
- CLI tooling in cli/
- Docker and CI workflows

## Repository Structure

- client/: frontend application
- server/: backend APIs, domains, workers, and tests
- cli/: command-line tooling
- docs/architecture/: architecture and domain documentation

## Getting Started

### Frontend

`ash
cd client
npm install
npm run dev
`

### Backend

`ash
cd server
uv sync
uvicorn app.main:app --reload
`

## Security

Operational and local-state files were excluded from version control before publishing. Keep all real secrets in local .env files only.
