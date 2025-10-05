Managing Watchers
=================

Complete guide to configuring and managing watchers.

.. contents:: Table of Contents
   :local:
   :depth: 2

Watcher Concepts
----------------

Sources
^^^^^^^

A **Source** is a regulatory document or webpage you want to monitor:

* **Title**: Human-readable name
* **URL**: Web address to monitor
* **Description**: Optional context

Watchers
^^^^^^^^

A **Watcher** monitors a Source using:

* **Comparison Strategy**: How to detect changes (HTML/Markdown/Text)
* **Enabled**: Whether watcher is active
* **Ignore Patterns**: Regex patterns to ignore (optional)

Creating Watchers
-----------------

Via API
^^^^^^^

**Example: UK Regulation**

.. code-block:: bash

   curl -X POST http://localhost:8000/watchers \
     -H "Content-Type: application/json" \
     -d '{
       "source": {
         "title": "UK Money Laundering Regulations 2017",
         "url": "https://www.legislation.gov.uk/uksi/2017/692/contents",
         "description": "Primary AML/CFT regulation for the UK"
       },
       "comparison_strategy": "HTML",
       "enabled": true
     }'

**Example: EU Directive**

.. code-block:: bash

   curl -X POST http://localhost:8000/watchers \
     -H "Content-Type: application/json" \
     -d '{
       "source": {
         "title": "EU 5th AML Directive",
         "url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32018L0843"
       },
       "comparison_strategy": "MARKDOWN",
       "enabled": true
     }'

Response includes the watcher UUID - save this for later operations.

Comparison Strategies
---------------------

HTML Strategy (Recommended)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

**Best for**: Most regulatory documents

**Advantages:**

* Semantic comparison
* Ignores JavaScript/CSS changes
* Reduces false positives from ads/trackers
* Preserves document structure

**How it works:**

1. Fetches HTML
2. Parses DOM with BeautifulSoup
3. Removes ``<script>``, ``<style>``, ``<noscript>`` tags
4. Normalizes whitespace
5. Compares DOM trees

**Use when:**

* Monitoring official government sites
* Documents have consistent HTML structure
* You want to ignore styling changes

**Example configuration:**

.. code-block:: json

   {
     "comparison_strategy": "HTML",
     "ignore_patterns": [
       "Last updated: .*",
       "© Copyright \\d{4}"
     ]
   }

Markdown Strategy
^^^^^^^^^^^^^^^^^

**Best for**: Content-heavy documents

**Advantages:**

* Preserves headings, links, lists
* Human-readable diff output
* Good for reports/articles

**How it works:**

1. Fetches HTML
2. Converts to Markdown using markdownify
3. Normalizes formatting
4. Compares Markdown text

**Use when:**

* Monitoring blog posts or articles
* Document structure matters more than exact HTML
* You want readable diffs

**Example:**

.. code-block:: json

   {
     "comparison_strategy": "MARKDOWN"
   }

Text Strategy
^^^^^^^^^^^^^

**Best for**: Simple documents or PDFs converted to HTML

**Advantages:**

* Catches all text changes
* Simple and reliable
* Works with any content

**Disadvantages:**

* More false positives
* Sensitive to formatting changes
* Can be noisy

**How it works:**

1. Fetches HTML
2. Extracts plain text
3. Normalizes whitespace
4. Case-insensitive comparison (optional)

**Use when:**

* Document structure is inconsistent
* You need to catch every text change
* Other strategies miss important changes

**Example:**

.. code-block:: json

   {
     "comparison_strategy": "TEXT"
   }

Ignore Patterns
---------------

Reduce false positives by ignoring dynamic content.

Common Patterns
^^^^^^^^^^^^^^^

**Timestamps:**

.. code-block:: json

   {
     "ignore_patterns": [
       "Last updated: \\d{4}-\\d{2}-\\d{2}",
       "Generated on .*"
     ]
   }

**Copyright years:**

.. code-block:: json

   {
     "ignore_patterns": [
       "© Copyright \\d{4}",
       "\\d{4} All rights reserved"
     ]
   }

**Session IDs:**

.. code-block:: json

   {
     "ignore_patterns": [
       "sessionId=[a-f0-9]+",
       "JSESSIONID=.*"
     ]
   }

**Combining patterns:**

.. code-block:: json

   {
     "comparison_strategy": "HTML",
     "ignore_patterns": [
       "Last modified: .*",
       "© \\d{4}",
       "sessionId=[a-f0-9]+",
       "Page \\d+ of \\d+"
     ]
   }

Testing Ignore Patterns
^^^^^^^^^^^^^^^^^^^^^^^

Test patterns before deploying:

1. Create watcher with patterns
2. Execute manually twice (no changes should trigger alert)
3. Make real change to source
4. Execute again (should trigger alert)

Updating Watchers
-----------------

Change Strategy
^^^^^^^^^^^^^^^

.. code-block:: bash

   curl -X PATCH http://localhost:8000/watchers/{uuid} \
     -H "Content-Type: application/json" \
     -d '{
       "comparison_strategy": "MARKDOWN"
     }'

Enable/Disable
^^^^^^^^^^^^^^

.. code-block:: bash

   # Disable
   curl -X PATCH http://localhost:8000/watchers/{uuid} \
     -H "Content-Type: application/json" \
     -d '{"enabled": false}'

   # Enable
   curl -X PATCH http://localhost:8000/watchers/{uuid} \
     -H "Content-Type: application/json" \
     -d '{"enabled": true}'

Update Multiple Fields
^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   curl -X PATCH http://localhost:8000/watchers/{uuid} \
     -H "Content-Type: application/json" \
     -d '{
       "comparison_strategy": "HTML",
       "enabled": true
     }'

Deleting Watchers
-----------------

.. code-block:: bash

   curl -X DELETE http://localhost:8000/watchers/{uuid}

.. warning::
   Deleting a watcher:

   * ✅ Keeps all snapshots
   * ✅ Keeps all alerts
   * ❌ Cannot be undone
   * ❌ Watcher config is lost

   Consider disabling instead of deleting.

Manual Execution
----------------

Run a watcher manually (useful for testing):

.. code-block:: bash

   curl -X POST http://localhost:8000/watchers/{uuid}/execute

This will:

1. Fetch current content
2. Save snapshot
3. Compare with previous snapshot
4. Create alert if changes detected
5. Return updated watcher with ``last_check`` timestamp

Listing Watchers
----------------

All Watchers
^^^^^^^^^^^^

.. code-block:: bash

   curl http://localhost:8000/watchers

Enabled Only
^^^^^^^^^^^^

.. code-block:: bash

   curl http://localhost:8000/watchers?enabled_only=true

Get Specific Watcher
^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   curl http://localhost:8000/watchers/{uuid}

Response:

.. code-block:: json

   {
     "uuid": "123e4567-e89b-12d3-a456-426614174000",
     "source": {
       "uuid": "...",
       "title": "UK MLR 2017",
       "url": "https://...",
       "description": "..."
     },
     "comparison_strategy": "HTML",
     "enabled": true,
     "created_at": "2025-01-15T10:30:00Z",
     "modified_at": "2025-01-15T10:30:00Z",
     "last_check": "2025-01-16T02:00:00Z"
   }

Best Practices
--------------

1. **Descriptive Titles**

   ❌ Bad: ``Regulation 1``

   ✅ Good: ``UK MLR 2017 - Schedule 1 (Customer Due Diligence)``

2. **Add Context in Descriptions**

   .. code-block:: json

      {
        "description": "Primary UK AML regulation. Monitor for changes to CDD requirements and beneficial ownership thresholds."
      }

3. **Start with HTML Strategy**

   Try HTML first, fall back to others if needed.

4. **Test Before Enabling**

   .. code-block:: bash

      # Create disabled
      # Execute manually 2-3 times
      # Verify no false positives
      # Then enable

5. **Use Ignore Patterns Carefully**

   Too aggressive: miss real changes
   Too permissive: too many false positives

6. **Monitor Watcher Health**

   Check ``last_check`` timestamp - if stale, investigate.

7. **Regular Reviews**

   Quarterly review:

   * Remove obsolete watchers
   * Update ignore patterns
   * Optimize comparison strategies

Troubleshooting
---------------

Watcher Not Triggering Alerts
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

**Check if watcher is enabled:**

.. code-block:: bash

   curl http://localhost:8000/watchers/{uuid} | jq '.enabled'

**Execute manually to test:**

.. code-block:: bash

   curl -X POST http://localhost:8000/watchers/{uuid}/execute

**Check comparison strategy:**

Try TEXT strategy if HTML/Markdown isn't catching changes.

Too Many False Positives
^^^^^^^^^^^^^^^^^^^^^^^^^

**Add ignore patterns:**

Identify repeating changes and add regex patterns.

**Switch strategies:**

TEXT → MARKDOWN → HTML (in order of decreasing sensitivity)

**Check dynamic content:**

Use browser dev tools to identify elements that change frequently.

Execution Failures
^^^^^^^^^^^^^^^^^^

**Check URL accessibility:**

.. code-block:: bash

   curl -I https://your-source-url.com

**Check timeout settings:**

Default is 30 seconds. Some sites may need more.

**Check SSL certificates:**

Some government sites have certificate issues.

Next Steps
----------

* :doc:`reviewing-alerts` - Manage alerts from watchers
* :doc:`web-interface` - Use the web UI
* :doc:`../admin-guide/monitoring` - Automated execution
