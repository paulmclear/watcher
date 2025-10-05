Introduction
============

What is RegSight Watcher?
--------------------------

RegSight Watcher is an automated regulatory horizon scanning service designed to monitor publicly available regulatory documents and webpages for changes. Instead of manually checking regulatory sources daily, analysts receive automatic alerts when changes are detected.

Key Features
------------

🔍 **Automated Monitoring**
   Set up watchers for regulatory sources and let the system check them automatically.

🎯 **Intelligent Change Detection**
   Multiple comparison strategies (HTML, Markdown, Text) to reduce false positives.

📊 **Workflow Management**
   Track alert status from detection through review and closure.

👥 **Team Collaboration**
   Assign alerts to specific analysts and track who reviewed what.

📝 **Audit Trail**
   Complete history of all alert reviews for compliance purposes.

🌐 **Web Interface**
   Modern, responsive UI built with TailwindCSS and AlpineJS.

Use Cases
---------

RegSight Watcher is ideal for:

* **Compliance teams** monitoring regulatory changes
* **Legal teams** tracking legislation updates
* **Risk managers** watching for policy changes
* **Research teams** following regulatory developments

How It Works
------------

1. **Configure Sources**

   Add regulatory documents or webpages you want to monitor.

2. **Create Watchers**

   Set up watchers with comparison strategies and schedules.

3. **Automatic Monitoring**

   The system fetches and compares content automatically.

4. **Receive Alerts**

   Get notified when meaningful changes are detected.

5. **Review Changes**

   View side-by-side diffs and take action.

6. **Track Status**

   Manage alert workflow from open to closed.

Architecture Overview
---------------------

RegSight Watcher follows clean architecture principles:

* **Domain Layer**: Core business logic and entities
* **Application Layer**: Services orchestrating workflows
* **Infrastructure Layer**: Database, storage, HTTP clients
* **Web Layer**: FastAPI REST API and HTML UI

This separation ensures the system is:

* ✅ **Testable** - Each layer can be tested independently
* ✅ **Maintainable** - Clear separation of concerns
* ✅ **Extensible** - Easy to add new features
* ✅ **Reliable** - Business logic isolated from infrastructure

Next Steps
----------

* :doc:`installation` - Set up RegSight Watcher
* :doc:`getting-started` - Your first watcher
* :doc:`web-interface` - Using the web UI
