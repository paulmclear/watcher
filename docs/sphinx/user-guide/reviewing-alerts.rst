Reviewing Alerts
================

Detailed guide to the alert review workflow.

Alert Lifecycle
---------------

Alerts progress through three states:

1. **NOT_STARTED** (🔴) - New alert, awaiting review
2. **IN_PROGRESS** (🟡) - Assigned to analyst, under review
3. **CLOSED** (🟢) - Review complete, documented

Alert Review Workflow
---------------------

Standard Process
^^^^^^^^^^^^^^^^

1. **Identify pending alerts** (web UI or API)
2. **Assign to yourself** (claim ownership)
3. **Review the diff** (analyze changes)
4. **Assess impact** (determine significance)
5. **Take action** (if required)
6. **Document findings** (add notes)
7. **Close alert** (mark complete)

Quick Reference
^^^^^^^^^^^^^^^

.. code-block:: bash

   # List pending alerts
   curl http://localhost:8000/alerts/pending

   # Get alert details
   curl http://localhost:8000/alerts/{uuid}

   # View diff
   curl http://localhost:8000/alerts/{uuid}/diff

   # Assign to yourself
   curl -X POST http://localhost:8000/alerts/{uuid}/assign \\
     -d '{"analyst_email": "you@example.com"}'

   # Close alert
   curl -X POST http://localhost:8000/alerts/{uuid}/close \\
     -d '{"notes": "Reviewed - no action needed"}'

For more details, see the complete user guides.
