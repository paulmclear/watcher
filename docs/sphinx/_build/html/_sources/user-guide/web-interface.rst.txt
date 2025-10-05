Web Interface Guide
===================

Complete guide to using the RegSight Watcher web interface.

Accessing the Interface
-----------------------

1. Start the server:

   .. code-block:: bash

      poetry run uvicorn src.regsight.web.app:app --reload

2. Open browser: http://localhost:8000

3. You'll be redirected to the login page

Login Page
----------

.. image:: /_static/screenshots/login.png
   :alt: Login page
   :width: 600px

Enter your credentials:

* **Username**: Your account username
* **Password**: Your password

Click **Login** to access the dashboard.

If login fails:

* Check username/password are correct
* Verify account is active (use CLI: ``poetry run python -m regsight.cli list-users``)
* Check browser console for errors

Navigation
----------

After login, the navigation bar shows:

* **RegSight Watcher** logo (home)
* **Alerts** - View all alerts
* **Watchers API** - Link to API documentation
* **User menu** (avatar) - Logout option

Dashboard / Alerts List
-----------------------

The main dashboard shows all alerts in a table format.

.. image:: /_static/screenshots/alerts-list.png
   :alt: Alerts list
   :width: 800px

Table Columns
^^^^^^^^^^^^^

**Status**
   Color-coded badge:

   * 🔴 **NOT STARTED** - New alert, needs review
   * 🟡 **IN PROGRESS** - Assigned and being reviewed
   * 🟢 **CLOSED** - Review complete

**Watcher**
   Source title and comparison strategy

**Source**
   Clickable link to the monitored URL

**Detected**
   Timestamp when change was detected

**Assigned To**
   Analyst reviewing the alert (or "Unassigned")

**Actions**
   **View Details** button to see the alert

Filtering Alerts
^^^^^^^^^^^^^^^^

Use the status dropdown to filter:

* **All Statuses** - Show everything
* **Not Started** - Only new alerts
* **In Progress** - Only assigned alerts
* **Closed** - Only completed reviews

Filter is applied immediately via AlpineJS (no page reload).

Refresh Button
^^^^^^^^^^^^^^

Click the circular arrow icon to reload alerts without refreshing the page.

Statistics Cards
^^^^^^^^^^^^^^^^

At the bottom of the page:

* **Total Alerts** - All alerts in system
* **Not Started** - Pending review count
* **In Progress** - Active reviews count
* **Closed** - Completed reviews count

Alert Detail Page
-----------------

Click **View Details** on any alert to see the full details.

.. image:: /_static/screenshots/alert-detail.png
   :alt: Alert detail page
   :width: 800px

Header Section
^^^^^^^^^^^^^^

Shows:

* **Source title** and URL (clickable)
* **Status badge** (color-coded)
* **Metadata**: Detection time, comparison strategy, assignee

Action Buttons
^^^^^^^^^^^^^^

**Assign to Me**
   Take ownership of the alert (sets status to IN_PROGRESS)

**Close Alert**
   Mark alert as reviewed (opens modal for notes)

Back Button
^^^^^^^^^^^

**← Back to Alerts** returns to the main list.

Diff Viewer
^^^^^^^^^^^

The comparison view has three tabs:

**Side-by-Side Diff** (default)
   Shows changes highlighted:

   * 🟥 Red background = removed content
   * 🟩 Green background = added content
   * White background = unchanged

**Old Version**
   View the previous snapshot in a browser mockup

**New Version**
   View the current snapshot in a browser mockup

Notes Section
^^^^^^^^^^^^^

If notes were added when closing the alert, they appear in a blue info box.

Assigning Alerts
----------------

To assign an alert to yourself:

1. Open alert detail page
2. Click **Assign to Me** button
3. Alert status changes to IN_PROGRESS
4. Your email appears in "Assigned To" field
5. Toast notification confirms assignment

Closing Alerts
--------------

To close an alert after review:

1. Open alert detail page
2. Click **Close Alert** button
3. Modal dialog appears
4. Enter review notes in the text area
5. Click **Close Alert** in modal
6. Alert status changes to CLOSED
7. Toast notification confirms closure

.. note::
   **Notes are required** for compliance. Describe:

   * What changed
   * Impact assessment
   * Actions taken (if any)

   Example: "Reviewed section 4.2 changes. New CDD threshold increased from £10k to £15k. Updated internal procedures accordingly."

Toast Notifications
-------------------

Success messages appear in the top-right corner:

* ✅ "Alert assigned successfully"
* ✅ "Alert closed successfully"
* ✅ "Login successful" (not shown, redirects immediately)

Notifications auto-dismiss after 3 seconds.

Logout
------

To log out:

1. Click your avatar in the top-right
2. Select **Logout** from dropdown
3. You'll be redirected to the login page
4. JWT cookie is cleared

Keyboard Shortcuts
------------------

Currently, no keyboard shortcuts are implemented.

Planned for v4.0:

* ``/`` - Focus search
* ``n`` - Next alert
* ``p`` - Previous alert
* ``a`` - Assign to me
* ``c`` - Close alert

Mobile / Tablet Support
-----------------------

The interface uses TailwindCSS responsive utilities:

**Desktop (>1024px)**
   Full table layout with all columns

**Tablet (768px-1024px)**
   Responsive table, some columns may wrap

**Mobile (<768px)**
   Card-based layout (planned for v4.0)

Currently, the interface is optimized for desktop/tablet. Mobile support is functional but not ideal.

Browser Compatibility
---------------------

Tested on:

* ✅ Chrome 90+
* ✅ Firefox 88+
* ✅ Safari 14+
* ✅ Edge 90+

Requires:

* JavaScript enabled (AlpineJS)
* Cookies enabled (authentication)
* Modern CSS support (TailwindCSS)

Dark Mode
---------

DaisyUI supports dark mode, but it's not currently selectable in the UI.

To enable dark mode, change ``data-theme`` in the base template:

.. code-block:: html

   <html lang="en" data-theme="dark">

Available themes:

* ``corporate`` (current default - light)
* ``business`` (dark professional)
* ``night`` (dark)

Theme switcher is planned for v4.0.

Accessibility
-------------

Current accessibility features:

* ✅ Semantic HTML
* ✅ ARIA labels on interactive elements
* ✅ Color contrast meets WCAG AA
* ✅ Keyboard navigation (basic)

Planned improvements (v4.0):

* Screen reader optimization
* Focus indicators
* ARIA live regions for toast notifications
* Full keyboard navigation

Troubleshooting
---------------

**Login page not loading**

Check server is running:

.. code-block:: bash

   poetry run uvicorn src.regsight.web.app:app --reload

**Alerts not loading**

1. Check browser console for errors (F12)
2. Verify you're authenticated (check for ``access_token`` cookie)
3. Try refreshing the page
4. Check API is accessible: http://localhost:8000/docs

**Diff not displaying**

1. Verify alert has both old and new snapshots
2. Check browser console for errors
3. Try the API directly: ``GET /alerts/{uuid}/diff``

**Assign button not working**

1. Check you're logged in
2. Verify alert is not already closed
3. Check browser console for API errors

**Cannot close alert**

1. Verify you have permission
2. Check notes are not empty
3. Try adding notes again
4. Check browser console

**Session expired**

JWT tokens expire after 24 hours. Log in again.

**Cookies not working**

Ensure cookies are enabled in browser settings.

Tips & Tricks
-------------

**Quick Alert Review**

1. Open alert in new tab (Ctrl+Click)
2. Review diff
3. Close with notes
4. Close tab
5. Next alert

**Bulk Review**

1. Filter by NOT_STARTED
2. Assign multiple alerts to yourself via API
3. Review in sequence
4. Close each with notes

**Monitoring Workflow**

1. Morning: Check pending count
2. Assign high-priority alerts
3. Review throughout day
4. Evening: Close completed reviews
5. Weekly: Review closed alerts for reporting

Next Steps
----------

* :doc:`reviewing-alerts` - Detailed alert workflow
* :doc:`managing-watchers` - Watcher configuration
* :doc:`../admin-guide/deployment` - Production deployment
