# RegSight Watcher v3.0

Automated regulatory horizon scanning service that monitors publicly available regulatory documents and webpages for changes.

## Current Status

**Phase 1 (Foundation) - In Progress**

Building production-ready clean architecture from scratch. See [docs/ROADMAP_PLAN_v3.md](docs/ROADMAP_PLAN_v3.md) for the complete development plan.

## Quick Start

```bash
# Install dependencies
poetry install

# Copy environment configuration
cp .env.example .env

# Edit .env with your settings
nano .env

# Run tests
poetry run pytest

# Run domain tests
poetry run pytest tests/unit/test_domain.py
```

## Architecture

This project follows Domain-Driven Design (DDD) principles:

- **Domain Layer**: Pure business logic (Pydantic models)
- **Application Layer**: Service orchestration
- **Infrastructure Layer**: Database, storage, HTTP
- **Web Layer**: FastAPI + AlpineJS + TailwindCSS/DaisyUI

## Documentation

- [Master Roadmap](docs/ROADMAP_PLAN_v3.md) - Current development plan
- [Coding Standards](docs/CODING_PRACTICE.md) - Architectural patterns
- [Claude Guide](CLAUDE.md) - Project overview for Claude Code

## Technology Stack

- **Backend**: FastAPI, SQLAlchemy, MySQL, Pydantic
- **Frontend**: AlpineJS, TailwindCSS, DaisyUI
- **Testing**: pytest, factory-boy, responses
- **Quality**: ruff, mypy, pre-commit

## License

Proprietary - All rights reserved
