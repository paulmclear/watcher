# Archive Directory

This directory contains the original proof-of-concept (POC) code for RegSight Watcher, archived during the transition to the clean v3.0 architecture.

**Date Archived**: 2025-10-05
**Reason**: Transitioning to production-ready clean architecture (v3.0)

## Contents

### `/poc_code/`

Legacy Python code from the POC phase:

- **`web_watcher.py`**: Original procedural watcher implementation
- **`cli_app.py`**: Typer-based CLI commands
- **`comparators.py`**: HTML/Markdown/Text comparison strategies (logic may be referenced)
- **`hash_index.py`**: JSON-based snapshot tracking (replaced by database)
- **`utils.py`**: Utility functions
- **`migrate_config.py`**: Config migration script
- **`url_gen.py`**: URL generation utilities
- **`config.json`**: 53 source configurations (to be migrated to database)
- **`web/`**: Flask-based web interface (replaced by FastAPI)
- **`core/`**: Early architecture attempt (superseded)

### `/poc_data/`

Historical data from POC runs:

- **`snapshots/`**: HTML snapshot files organized by watcher key + hash
  - 53 watcher directories with historical captures
  - Kept for reference and potential migration

### Root Files

- **`regsight_dev.db`**: Initial SQLite development database from Phase 1

## Migration Status

**Code**: Not migrated - new implementation built from scratch following DDD principles

**Configuration Data**: To be migrated in later phase
- `config.json` contains 53 source definitions
- Will be imported into new database schema via migration script

**Snapshot Data**: Preserved for reference
- Historical snapshots available for comparison
- May be imported if needed for continuity

## References

- **New Architecture**: See `docs/ROADMAP_PLAN_v3.md`
- **Phase 1 Completion**: See `docs/PHASE1_CHECKPOINT.md`
- **Comparison Logic**: Original `comparators.py` concepts reusable in Phase 2

## Notes

The POC successfully validated the concept and provided valuable insights for the v3.0 clean architecture. This code is preserved for:

1. **Reference**: Understanding original comparison algorithms
2. **Configuration**: Source definitions to migrate
3. **Historical Data**: Snapshot archive for continuity
4. **Learning**: What worked and what didn't in the POC

**Do not extend or modify this code.** The new architecture is in `src/regsight/`.
