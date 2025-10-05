# RegSight Watcher Documentation

This directory contains the Sphinx documentation for RegSight Watcher.

## Building the Documentation

### Prerequisites

```bash
poetry install
```

### Build HTML Documentation

```bash
cd docs/sphinx
make html
```

Documentation will be in `_build/html/index.html`

### View Documentation

```bash
make serve
# Visit http://localhost:8080
```

### Clean Build

```bash
make clean
make html
```

### Live Reload (Optional)

Install sphinx-autobuild:

```bash
poetry add -D sphinx-autobuild
make livehtml
```

## Documentation Structure

```
docs/sphinx/
├── index.rst                 # Main index
├── conf.py                   # Sphinx configuration
├── user-guide/              # End-user documentation
│   ├── introduction.rst
│   ├── installation.rst
│   ├── getting-started.rst
│   ├── user-management.rst
│   ├── managing-watchers.rst
│   ├── reviewing-alerts.rst
│   └── web-interface.rst
├── admin-guide/             # Administrator documentation
│   ├── deployment.rst
│   ├── configuration.rst
│   ├── database.rst
│   ├── monitoring.rst
│   └── troubleshooting.rst
├── developer-guide/         # Developer documentation
│   ├── architecture.rst
│   ├── api-reference.rst
│   ├── domain-layer.rst
│   ├── service-layer.rst
│   ├── testing.rst
│   └── contributing.rst
├── api/                     # Auto-generated API docs
│   ├── domain.rst
│   ├── application.rst
│   ├── infrastructure.rst
│   └── web.rst
└── reference/               # Reference materials
    ├── roadmap.rst
    ├── gap-analysis.rst
    ├── changelog.rst
    └── glossary.rst
```

## Writing Documentation

### reStructuredText (.rst) files

Most documentation uses reStructuredText format:

```rst
Section Title
=============

Subsection
----------

**Bold text** and *italic text*

- Bullet point
- Another point

1. Numbered list
2. Another item

.. code-block:: python

   def example():
       return "code"

.. note::
   This is a note admonition.
```

### Markdown (.md) files

Some files use Markdown (via MyST parser):

```markdown
# Section Title

## Subsection

**Bold** and *italic*

- Bullet
- Points

1. Numbered
2. List

```python
def example():
    return "code"
```

> **Note:** This is a note.
```

### Cross-References

Link to other sections:

```rst
See :doc:`installation` for setup instructions.
See :ref:`section-label` for details.
```

### API Documentation

API docs are auto-generated from docstrings:

```python
def my_function(param: str) -> bool:
    """
    Short description.

    Args:
        param: Parameter description

    Returns:
        Return value description
    """
    return True
```

## Themes

Current theme: `sphinx_rtd_theme` (Read the Docs)

To change theme, edit `conf.py`:

```python
html_theme = 'alabaster'  # or 'sphinx_book_theme', etc.
```

## Contributing to Documentation

1. Edit `.rst` or `.md` files
2. Build docs: `make html`
3. Review in browser
4. Commit changes
5. Submit PR

### Style Guide

- Use present tense
- Be concise but complete
- Include code examples
- Add screenshots for UI features
- Cross-reference related sections
- Test all code examples

## Troubleshooting

### Build warnings

Check `_build/html/output.txt` for details

### Import errors

Ensure poetry virtual environment is activated:

```bash
poetry shell
make html
```

### Missing dependencies

```bash
poetry install
```

## Publishing

### GitHub Pages

1. Build docs: `make html`
2. Copy `_build/html/*` to `docs/` in repo root
3. Enable GitHub Pages in repo settings
4. Point to `docs/` directory

### Read the Docs

1. Sign up at readthedocs.org
2. Import GitHub repository
3. RTD will auto-build on commits

### Custom hosting

Serve `_build/html/` directory with any web server:

```bash
python -m http.server 8080 --directory _build/html
```

## License

Same as RegSight Watcher project.
