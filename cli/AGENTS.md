# CLI Module - DNA Command Line Interface

This module provides a unified command-line interface for interacting with DNA environments, handling authentication, and making authenticated API requests.

## Architecture Overview

The DNA CLI is a Python application executed via `uv` using an inline script header. It follows a noun-verb command structure with a shared command context and environment-aware authentication.

### Core Components

- `cli/dna` — Main CLI dispatcher script with `uv` script header and dynamic command loading
- `cli/dna_cli/` — Shared library code for all CLI commands
  - `lib/base_command.py` — Abstract base class with shared helpers
  - `lib/command_context.py` — Unified context object for environment, credentials, settings
  - `lib/config.py` — Configuration management and environment URLs
  - `lib/environment.py` — Environment configuration and validation
  - `lib/auth.py` — Authentication and bearer credential storage
- `cli/dna_cli/commands/` — Command implementations
  - `env.py` — Environment management (activate, list, set-url)
  - `auth.py` — Authentication management (login, logout, status)
  - `curl.py` — Enhanced curl wrapper with automatic DNA authentication

### CommandContext Pattern

All commands receive a `CommandContext` object containing:
- `environment`: Current environment configuration (may be None)
- `credentials`: Authentication credentials (may be None)
- `settings`: CLI settings

## Environment Configuration

### Supported Environments
- `local` → default URL `http://localhost:5173`
- `dev` → Cloud Run URL (set with `dna env set-url dev https://...`)

### Configuration Storage
- Location: `~/.dna/config.json`
- Stores:
  - active environment
  - environment URLs

## Authentication (Bearer JWT)

- `dna auth login` stores a provided access token + tenant context
- Credentials are stored at `~/.dna/{env}.credentials.json`
- Stored fields:
  - access token (`access_token`)
  - token type (`token_type`, normally `Bearer`)
  - tenant id (`tenant_id`)
  - base URL
  - expiration time

The CLI uses stored credentials directly for authenticated requests.

## Command Reference

### Environment Management
```
dna env activate local
dna env activate dev
dna env set-url dev https://your-cloud-run-url
dna env list
dna env show
```

### Authentication
```
dna auth login
dna auth login --access-token <token> --tenant-id <tenant-id>
dna auth logout
dna auth status
dna auth create-key-pair
dna auth create-user intern@dna.example.com "Intern User"
dna auth impersonate intern@dna.example.com "Intern User"
```

### API Access
```
dna curl /api/v1/clients
dna curl -X POST -d '{"name":"Acme"}' /api/v1/clients
dna curl http://localhost:5173/api/v1/projects
```

## Development Notes

- The CLI expects the frontend to be served on the environment base URL.
- In local development, Vite proxies `/auth`, `/api`, and `/health` to FastAPI (port 8000).
- The CLI relies on bearer tokens and tenant context headers; it does not use session cookies.

## Adding New Commands

1. Add a command file in `cli/dna_cli/commands/`.
2. Create a class named `<CommandName>Command` that inherits `BaseCommand`.
3. The main dispatcher (`cli/dna`) loads commands dynamically by filename.

Example skeleton:
```python
from dna_cli.lib.base_command import BaseCommand
from dna_cli.lib.command_context import CommandContext

class ExampleCommand(BaseCommand):
    def __init__(self, context: CommandContext):
        super().__init__(context)

    def show_usage(self) -> None:
        print("Usage info...")

    def execute(self, args: list[str]) -> int:
        return 0
```
