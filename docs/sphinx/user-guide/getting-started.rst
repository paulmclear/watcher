Getting Started
===============

This tutorial walks you through creating your first watcher and reviewing your first alert.

Your First Watcher
------------------

Step 1: Access the Web Interface
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

1. Start the server (if not already running):

   .. code-block:: bash

      poetry run uvicorn src.regsight.web.app:app --reload

2. Open http://localhost:8000 in your browser

3. Log in with your credentials

Step 2: Create a Watcher via API
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Currently, watchers are created via the REST API. You can use curl, Postman, or the interactive API docs.

**Using Interactive API Docs:**

1. Visit http://localhost:8000/docs
2. Find ``POST /watchers``
3. Click "Try it out"
4. Enter watcher configuration:

   .. code-block:: json

      {
        "source": {
          "title": "UK Money Laundering Regulations",
          "url": "https://www.legislation.gov.uk/uksi/2017/692/contents",
          "description": "UK MLR 2017 - Primary regulation"
        },
        "comparison_strategy": "HTML",
        "enabled": true
      }

5. Click "Execute"

**Using curl:**

.. code-block:: bash

   curl -X POST http://localhost:8000/watchers \
     -H "Content-Type: application/json" \
     -H "Cookie: access_token=YOUR_JWT_TOKEN" \
     -d '{
       "source": {
         "title": "UK Money Laundering Regulations",
         "url": "https://www.legislation.gov.uk/uksi/2017/692/contents"
       },
       "comparison_strategy": "HTML",
       "enabled": true
     }'

.. note::
   Get your JWT token by logging in via the web UI first. The token is stored in a cookie called ``access_token``.

Step 3: Execute the Watcher
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Run the watcher manually to create the first snapshot:

1. Copy the watcher UUID from the response
2. In API docs, find ``POST /watchers/{uuid}/execute``
3. Enter your watcher UUID
4. Click "Execute"

This will:

* Fetch the current version of the webpage
* Save a snapshot
* No alert (first run - nothing to compare against)

Step 4: Trigger a Change
^^^^^^^^^^^^^^^^^^^^^^^^^

For testing purposes, you can:

1. Wait for the source to naturally change, OR
2. Create a test HTML file locally and point your watcher to it

**Test with Local File:**

.. code-block:: html

   <!-- test-regulation.html -->
   <!DOCTYPE html>
   <html>
   <body>
       <h1>Test Regulation v1.0</h1>
       <p>This is the original text.</p>
   </body>
   </html>

Serve it locally:

.. code-block:: bash

   python -m http.server 8080

Create watcher pointing to http://localhost:8080/test-regulation.html

Execute watcher (creates baseline).

**Make a change:**

.. code-block:: html

   <!DOCTYPE html>
   <html>
   <body>
       <h1>Test Regulation v1.1</h1>
       <p>This text has been updated!</p>
   </body>
   </html>

Execute watcher again → **Alert created!**

Step 5: Review the Alert
^^^^^^^^^^^^^^^^^^^^^^^^^

1. Go to http://localhost:8000/ui/alerts
2. You'll see your first alert with status "NOT STARTED"
3. Click "View Details"
4. See the side-by-side diff showing changes
5. Click "Assign to Me" to take ownership
6. Review the changes
7. Click "Close Alert" and add notes

Understanding Comparison Strategies
------------------------------------

RegSight supports three comparison strategies:

HTML Strategy
^^^^^^^^^^^^^

* **Best for**: Structured documents with consistent HTML
* **How it works**: Parses DOM structure, ignores scripts/styles
* **Pros**: Semantic comparison, ignores noise
* **Cons**: Might miss styling-only changes

.. code-block:: python

   "comparison_strategy": "HTML"

Markdown Strategy
^^^^^^^^^^^^^^^^^

* **Best for**: Content-focused documents
* **How it works**: Converts to Markdown, compares structure
* **Pros**: Preserves document structure, readable diffs
* **Cons**: Loses some HTML-specific information

.. code-block:: python

   "comparison_strategy": "MARKDOWN"

Text Strategy
^^^^^^^^^^^^^

* **Best for**: Simple text documents
* **How it works**: Extracts plain text, normalizes whitespace
* **Pros**: Simple, catches all text changes
* **Cons**: Can be sensitive to formatting changes

.. code-block:: python

   "comparison_strategy": "TEXT"

Managing Watchers
-----------------

List All Watchers
^^^^^^^^^^^^^^^^^

**Via API:**

.. code-block:: bash

   curl http://localhost:8000/watchers

**Filter for enabled only:**

.. code-block:: bash

   curl http://localhost:8000/watchers?enabled_only=true

Update a Watcher
^^^^^^^^^^^^^^^^

Change comparison strategy or enable/disable:

.. code-block:: bash

   curl -X PATCH http://localhost:8000/watchers/{uuid} \
     -H "Content-Type: application/json" \
     -d '{
       "comparison_strategy": "MARKDOWN",
       "enabled": false
     }'

Delete a Watcher
^^^^^^^^^^^^^^^^

.. code-block:: bash

   curl -X DELETE http://localhost:8000/watchers/{uuid}

.. warning::
   Deleting a watcher does NOT delete associated alerts or snapshots.

Working with Alerts
-------------------

View All Alerts
^^^^^^^^^^^^^^^

.. code-block:: bash

   # All alerts
   curl http://localhost:8000/alerts

   # Filter by status
   curl http://localhost:8000/alerts?status=NOT_STARTED

   # Pending alerts
   curl http://localhost:8000/alerts/pending

Get Alert Details
^^^^^^^^^^^^^^^^^

.. code-block:: bash

   curl http://localhost:8000/alerts/{uuid}

View HTML Diff
^^^^^^^^^^^^^^

.. code-block:: bash

   curl http://localhost:8000/alerts/{uuid}/diff > diff.html
   open diff.html

Assign Alert
^^^^^^^^^^^^

.. code-block:: bash

   curl -X POST http://localhost:8000/alerts/{uuid}/assign \
     -H "Content-Type: application/json" \
     -d '{
       "analyst_email": "analyst@example.com"
     }'

Close Alert
^^^^^^^^^^^

.. code-block:: bash

   curl -X POST http://localhost:8000/alerts/{uuid}/close \
     -H "Content-Type: application/json" \
     -d '{
       "notes": "Reviewed - compliance update, no action needed"
     }'

Best Practices
--------------

1. **Start with HTML strategy**

   Try HTML comparison first - it's the most robust for structured documents.

2. **Use descriptive titles**

   Make source titles clear: "UK MLR 2017 - Schedule 1" not just "Regulation"

3. **Add descriptions**

   Include context in source descriptions to help other analysts.

4. **Review regularly**

   Check alerts at least daily to stay on top of changes.

5. **Add detailed notes**

   When closing alerts, document what changed and why it matters.

6. **Test watchers**

   Always execute a new watcher manually first to ensure it works.

Common Workflows
----------------

Daily Monitoring Workflow
^^^^^^^^^^^^^^^^^^^^^^^^^

1. Log into web interface
2. Check pending alerts (red badge)
3. Review each alert:

   * Open alert detail
   * View diff
   * Assess impact
   * Assign if needed
   * Add notes
   * Close or keep in progress

4. Report on closures for compliance

Setting Up New Source
^^^^^^^^^^^^^^^^^^^^^

1. Identify regulatory source URL
2. Test URL accessibility
3. Create source + watcher via API
4. Execute watcher to create baseline
5. Wait 24 hours
6. Execute again to verify change detection works
7. Enable for automated monitoring (Phase 4)

Troubleshooting
---------------

**No alert created after change**

* Check comparison strategy - try TEXT strategy
* Verify content actually changed (not just timestamp)
* Check ignore patterns aren't filtering the change

**Too many false positives**

* Switch from TEXT to HTML strategy
* Add ignore patterns for dynamic content
* Increase noise filtering

**Watcher execution fails**

* Check URL is accessible
* Verify network connectivity
* Check timeout settings in config

Next Steps
----------

* :doc:`managing-watchers` - Advanced watcher configuration
* :doc:`reviewing-alerts` - Alert workflow details
* :doc:`web-interface` - Complete UI guide
* :doc:`../admin-guide/monitoring` - Set up automated monitoring
