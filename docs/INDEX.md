# RegSight Watcher Documentation Index

Welcome to the RegSight Watcher documentation hub.

## 📚 Documentation Types

### 1. User Documentation (Sphinx)

**Comprehensive HTML documentation for all users**

- **Location**: `docs/sphinx/`
- **Built Output**: `docs/sphinx/_build/html/`
- **View**: Open `docs/sphinx/_build/html/index.html` in browser

**Build Instructions**:
```bash
cd docs/sphinx
poetry install
make html
make serve  # Serves on http://localhost:8080
```

**Contents**:
- **User Guide**: Installation, getting started, managing watchers, reviewing alerts
- **Admin Guide**: Deployment, configuration, monitoring, troubleshooting
- **Developer Guide**: Architecture, API reference, testing, contributing
- **API Reference**: Auto-generated from code docstrings
- **Reference**: Roadmap, gap analysis, changelog, glossary

### 2. Project Documentation (Markdown)

**Quick reference documents in the docs/ root**

| Document | Purpose |
|----------|---------|
| [`ROADMAP_PLAN_v3.md`](ROADMAP_PLAN_v3.md) | ⭐ Master development roadmap (v3.0) |
| [`ROADMAP_FEEDBACK.md`](ROADMAP_FEEDBACK.md) | Feedback that led to v3.0 roadmap |
| [`ROADMAP_PLAN.md`](ROADMAP_PLAN.md) | ❌ Superseded v1.0 (database-first) |
| [`ROADMAP_PLAN_v2.md`](ROADMAP_PLAN_v2.md) | ❌ Superseded v2.0 (UI-first on POC) |
| [`CODING_PRACTICE.md`](CODING_PRACTICE.md) | Coding standards and best practices |
| [`GAP_ANALYSIS.md`](GAP_ANALYSIS.md) | 🔍 Implementation vs roadmap gaps |
| [`PHASE1_CHECKPOINT.md`](PHASE1_CHECKPOINT.md) | ✅ Phase 1 completion report |
| [`PHASE2_CHECKPOINT.md`](PHASE2_CHECKPOINT.md) | ✅ Phase 2 completion report |
| [`PHASE3_CHECKPOINT.md`](PHASE3_CHECKPOINT.md) | ✅ Phase 3 completion report |

### 3. Project Root Documentation

**Essential files in the repository root**

| File | Purpose |
|------|---------|
| [`README.md`](../README.md) | Project overview and quick start |
| [`CLAUDE.md`](../CLAUDE.md) | Instructions for Claude Code AI assistant |
| [`.env.example`](../.env.example) | Environment configuration template |
| [`pyproject.toml`](../pyproject.toml) | Poetry dependencies and tool config |

## 🚀 Quick Links

### For Users

- **New to RegSight?** → [User Guide: Introduction](sphinx/_build/html/user-guide/introduction.html)
- **Installing?** → [User Guide: Installation](sphinx/_build/html/user-guide/installation.html)
- **First Time Setup?** → [User Guide: Getting Started](sphinx/_build/html/user-guide/getting-started.html)
- **Using the Web UI?** → [User Guide: Web Interface](sphinx/_build/html/user-guide/web-interface.html)

### For Administrators

- **Deploying to Production?** → [Admin Guide: Deployment](sphinx/_build/html/admin-guide/deployment.html)
- **Configuring the System?** → [Admin Guide: Configuration](sphinx/_build/html/admin-guide/configuration.html)
- **Need Help?** → [Admin Guide: Troubleshooting](sphinx/_build/html/admin-guide/troubleshooting.html)

### For Developers

- **Understanding the Architecture?** → [Developer Guide: Architecture](sphinx/_build/html/developer-guide/architecture.html)
- **API Documentation?** → [API Reference](sphinx/_build/html/api/modules.html)
- **Contributing?** → [Developer Guide: Contributing](sphinx/_build/html/developer-guide/contributing.html)
- **Roadmap?** → [ROADMAP_PLAN_v3.md](ROADMAP_PLAN_v3.md)
- **Gaps & TODOs?** → [GAP_ANALYSIS.md](GAP_ANALYSIS.md)

## 📖 Documentation by Role

### Analyst / End User

1. Read [Introduction](sphinx/_build/html/user-guide/introduction.html)
2. Follow [Installation Guide](sphinx/_build/html/user-guide/installation.html)
3. Complete [Getting Started Tutorial](sphinx/_build/html/user-guide/getting-started.html)
4. Learn [Web Interface](sphinx/_build/html/user-guide/web-interface.html)
5. Master [Alert Review Workflow](sphinx/_build/html/user-guide/reviewing-alerts.html)

### System Administrator

1. Review [Deployment Guide](sphinx/_build/html/admin-guide/deployment.html)
2. Configure [Environment Settings](sphinx/_build/html/admin-guide/configuration.html)
3. Set up [Database](sphinx/_build/html/admin-guide/database.html)
4. Enable [Monitoring](sphinx/_build/html/admin-guide/monitoring.html)
5. Know [Troubleshooting](sphinx/_build/html/admin-guide/troubleshooting.html)

### Developer / Contributor

1. Understand [Architecture](sphinx/_build/html/developer-guide/architecture.html)
2. Review [Roadmap](ROADMAP_PLAN_v3.md)
3. Check [Gap Analysis](GAP_ANALYSIS.md)
4. Read [Coding Practices](CODING_PRACTICE.md)
5. Study [API Reference](sphinx/_build/html/api/modules.html)
6. Run [Tests](sphinx/_build/html/developer-guide/testing.html)
7. Follow [Contributing Guide](sphinx/_build/html/developer-guide/contributing.html)

## 🔧 Building Documentation

### HTML Documentation (Sphinx)

```bash
# Install dependencies
poetry install

# Build HTML docs
cd docs/sphinx
make html

# View in browser
make serve
# Visit http://localhost:8080
```

### Live Reload (Development)

```bash
# Install autobuild
poetry add -D sphinx-autobuild

# Watch for changes and auto-rebuild
cd docs/sphinx
make livehtml
```

### Clean Build

```bash
cd docs/sphinx
make clean
make html
```

## 📝 Contributing to Documentation

### Adding User Guides

1. Create `.rst` file in `docs/sphinx/user-guide/`
2. Add entry to `docs/sphinx/index.rst` table of contents
3. Build and verify: `make html`
4. Commit changes

### Updating API Docs

API docs are auto-generated from Python docstrings:

```python
def my_function(param: str) -> bool:
    """
    Short description.

    Args:
        param: Parameter description

    Returns:
        Return value description

    Example:
        >>> my_function("test")
        True
    """
    return True
```

Rebuild to see changes:
```bash
cd docs/sphinx
make clean
make html
```

### Documentation Standards

- **Tone**: Clear, concise, professional
- **Examples**: Include code examples for all features
- **Cross-references**: Link related sections
- **Testing**: Test all code examples
- **Screenshots**: Add for UI features (save to `docs/sphinx/_static/screenshots/`)

## 🗂️ Documentation Structure

```
docs/
├── INDEX.md                          # This file - documentation hub
├── sphinx/                           # Sphinx documentation source
│   ├── conf.py                      # Sphinx configuration
│   ├── index.rst                    # Main documentation index
│   ├── Makefile                     # Build commands
│   ├── README.md                    # Sphinx documentation guide
│   ├── user-guide/                  # End-user documentation
│   │   ├── introduction.rst         # What is RegSight?
│   │   ├── installation.rst         # Setup instructions
│   │   ├── getting-started.rst      # First watcher tutorial
│   │   ├── user-management.rst      # Managing users
│   │   ├── managing-watchers.rst    # Watcher configuration
│   │   ├── reviewing-alerts.rst     # Alert workflow
│   │   └── web-interface.rst        # UI guide
│   ├── admin-guide/                 # Administrator documentation
│   │   ├── deployment.rst           # Production deployment
│   │   ├── configuration.rst        # System configuration
│   │   ├── database.rst             # Database management
│   │   ├── monitoring.rst           # Monitoring & logging
│   │   └── troubleshooting.rst      # Common issues
│   ├── developer-guide/             # Developer documentation
│   │   ├── architecture.rst         # System architecture
│   │   ├── api-reference.rst        # API overview
│   │   ├── domain-layer.rst         # Domain model details
│   │   ├── service-layer.rst        # Service layer
│   │   ├── testing.rst              # Testing guide
│   │   └── contributing.rst         # How to contribute
│   ├── api/                         # Auto-generated API docs
│   │   ├── modules.rst              # API index
│   │   ├── domain.rst               # Domain entities
│   │   ├── application.rst          # Services
│   │   ├── infrastructure.rst       # Infrastructure
│   │   └── web.rst                  # Web layer
│   ├── reference/                   # Reference materials
│   │   ├── roadmap.rst              # Development roadmap
│   │   ├── gap-analysis.rst         # Implementation gaps
│   │   ├── changelog.rst            # Version history
│   │   └── glossary.rst             # Terms & definitions
│   └── _build/html/                 # Built HTML output
├── ROADMAP_PLAN_v3.md               # ⭐ Master roadmap
├── GAP_ANALYSIS.md                  # Implementation review
├── CODING_PRACTICE.md               # Coding standards
├── PHASE1_CHECKPOINT.md             # Phase 1 report
├── PHASE2_CHECKPOINT.md             # Phase 2 report
└── PHASE3_CHECKPOINT.md             # Phase 3 report
```

## 🎯 Documentation Completeness

### ✅ Completed

- [x] Sphinx infrastructure setup
- [x] User guide (7 sections)
- [x] Admin guide (5 sections)
- [x] Developer guide (6 sections)
- [x] API reference (auto-generated)
- [x] Reference materials (4 sections)
- [x] Build system (Makefile)
- [x] This index file

### 📋 To Do

- [ ] Add screenshots to web interface guide
- [ ] Complete developer guide stubs
- [ ] Add API usage examples
- [ ] Create video tutorials
- [ ] Add FAQ section
- [ ] Internationalization (i18n)

## 🔗 External Resources

- **FastAPI Docs**: https://fastapi.tiangolo.com
- **Pydantic Docs**: https://docs.pydantic.dev
- **SQLAlchemy Docs**: https://docs.sqlalchemy.org
- **Sphinx Docs**: https://www.sphinx-doc.org
- **ReStructuredText Guide**: https://www.sphinx-doc.org/en/master/usage/restructuredtext/basics.html

## 📄 License

All documentation is licensed under the same terms as the RegSight Watcher project.

---

**Last Updated**: October 5, 2025
**Documentation Version**: 3.0.0
**Maintained By**: RegSight Team
