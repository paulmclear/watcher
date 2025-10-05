Changelog
=========

Version 3.0.0 (2025-10-05)
--------------------------

**Phase 1: Foundation**

* Clean architecture with DDD
* Domain entities and value objects
* Repository pattern
* Database schema and migrations
* 43 unit tests

**Phase 2: Core Services**

* SnapshotStore with content-addressable storage
* DiffGenerator for HTML diffs
* HttpFetcher with retry logic
* Three comparison strategies (HTML, Markdown, Text)
* WatcherService and AlertService
* 63 service tests

**Phase 3: Web Interface**

* JWT authentication with HTTP-only cookies
* User management CLI
* REST API (17 endpoints)
* Web UI with AlpineJS + TailwindCSS
* Alert list and detail pages
* Complete workflow management

**Known Limitations**

See :doc:`gap-analysis` for details:

* Missing audit trail (planned for v3.1)
* Missing watcher timestamp fields (planned for v3.1)
* OAuth2PasswordBearer not implemented (planned for v3.1)

Future Versions
---------------

**Version 3.1 (Planned)**

* Fix critical gaps from gap analysis
* Add alert audit trail
* Implement OAuth2PasswordBearer
* Add watcher modified_at and last_check fields

**Version 4.0 (Planned)**

* Background worker with APScheduler
* Watcher configuration UI
* Email notifications
* Enhanced monitoring and metrics
