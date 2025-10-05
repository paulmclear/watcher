# Roadmap Feedback (2025-10-05)

## Overview
This document captures a review of the plan in `docs/ROADMAP_PLAN.md` against the original goal: deliver an automated, daily change-detection service that raises alerts to human analysts through a web UI, with watcher configuration available in the UI as a secondary feature. The existing CLI-driven workflow (`cli_app.py`, `web_watcher.py`, `hash_index.py`, `comparators.py`, `utils.py`, and `config.json`) already performs page fetching, hashing, and diff generation using the snapshots stored under `data/`.

## Alignment with the Requirements ✅
- **Architecture assessment:** The roadmap correctly identifies the split between the working legacy pipeline (`web_watcher.py` et al.) and the incomplete DDD-based domain in `core/`. Highlighting missing abstractions such as `core/watcher/repo.py` and `core/interface/abstract.py` is accurate.
- **Daily execution & alerting:** Phases 2 and 3 introduce watcher and alert services plus scheduling, which align with the requirement for continuous operation that produces analyst-facing alerts.
- **Analyst web UI:** Phase 4 outlines alert review and watcher management pages—precisely the analyst experience described in the brief.
- **Quality and deployment:** Later phases cover testing, type checking, logging, Docker, and documentation, addressing the "complete development and testing" expectation.

## Key Gaps and Risks ⚠️
1. **Value delivery delayed:** The roadmap spends multiple phases rebuilding storage and repositories before analysts see a UI. Because the current file-based pipeline already produces diffs (`WebWatcher.compare_pages` writes `data/<watcher>/diff.html`), a lightweight Flask layer could surface alerts quickly. Deferring this keeps the headline requirement unmet for weeks.
2. **Snapshot migration missing:** Migrating from the existing `HashIndex` files (`data/<dir>/index.json`) to SQL-backed snapshots is non-trivial. The roadmap does not plan how to import historical baselines or validate migrated data, risking loss of context for analysts.
3. **CLI continuity unplanned:** `cli_app.py` currently orchestrates daily runs. After introducing repositories/services, these commands will break unless they are rewired or intentionally replaced. The roadmap mentions a refactor in passing but never schedules the work.
4. **Scheduler placement risky:** Running APScheduler inside the Flask process (Phase 3.1) can double-run or stall jobs under multi-worker servers. A separate worker or cron-triggered CLI job would be safer; the roadmap ignores deployment realities here.
5. **Authentication omitted:** The plan defers auth entirely, leaving the analyst UI open. At minimum, Phase 4 should include a lightweight auth story (basic auth, reverse proxy, or Flask-Login stub) to prevent unauthorised access.
6. **Alert semantics unchanged:** Today the comparators in `comparators.py` trigger on any hash difference. The roadmap aspires to reduce false positives but never assigns work to tune strategies or add ignore rules, leaving analysts exposed to noise.
7. **Watcher configuration depends on DB migration:** The watcher-management UI (Phase 4.2) assumes SQLAlchemy models exist. If the migration slips, the secondary requirement (UI-based configuration) also slips. An interim solution that edits `config.json` would de-risk delivery.
8. **Timeline optimism:** Completing database design, data migration, services, scheduler, full UI, 80% tests, Docker, and docs in 7–8 weeks while untangling dual architectures is ambitious. Without explicit scope trade-offs, schedule risk is high.

## Recommended Adjustments ✅
- **Add an early UI slice:** Deliver a Phase 0/1 milestone that wraps the existing snapshot files in Flask templates so analysts can review alerts immediately while backend refactors progress in parallel.
- **Plan snapshot migration:** Schedule tasks for importing `HashIndex` data, copying historical HTML, validating diffs, and providing rollback instructions before cutting over to the new storage model.
- **Protect CLI workflows:** Explicitly refactor `cli_app.py` to use the new services or document and deliver an alternative. Treat this as a must-have, not an implicit outcome.
- **Reconsider scheduling topology:** Decide between a dedicated worker process or cron-driven CLI runs, and update Phase 3 to reflect that operational model.
- **Introduce minimal auth early:** Even basic authentication in Phase 4 will keep the analyst UI aligned with security expectations.
- **Define "meaningful change" tasks:** Allocate time to evaluate comparator behaviour, add ignore rules (timestamps, cookie banners, etc.), and capture acceptance tests for alert noise.
- **Stage watcher configuration:** Deliver a simple form that edits `config.json` first, then migrate to DB-backed CRUD once the repository layer is stable.
- **Clarify priorities:** Make the database/DDD migration an explicit, potentially parallel track so that the core “daily alerts + review UI” milestone is not hostage to deeper rewrites.

## Suggested Next Steps
1. Spin up a minimal Flask blueprint that lists watchers from `config.json` and renders their latest diffs from `data/` to give analysts immediate visibility.
2. Draft a migration plan for existing snapshot directories, including tooling to validate and reconcile data once SQLAlchemy models land.
3. Update the roadmap to include CLI parity work, scheduler deployment considerations, and an auth checkpoint in the web phases.
4. Revisit the timeline with staged milestones: (a) UI atop legacy storage, (b) service/repository introduction, (c) data migration, (d) enhanced analytics.
