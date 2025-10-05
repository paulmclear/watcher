User Management
===============

Managing analyst accounts in RegSight Watcher.

User Management CLI
-------------------

RegSight provides a command-line interface for user management.

Creating Users
--------------

Interactive Mode
^^^^^^^^^^^^^^^^

.. code-block:: bash

   poetry run python -m regsight.cli create-user

You'll be prompted for:

* **Username**: Login identifier (e.g., ``jsmith``)
* **Email**: User's email address
* **Password**: Secure password (hidden input)
* **Confirm Password**: Password confirmation

Non-Interactive Mode
^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   poetry run python -m regsight.cli create-user \
     --username jsmith \
     --email john.smith@example.com \
     --password SecurePass123! \
     --is-active

.. warning::
   Avoid hardcoding passwords in scripts. Use environment variables or prompt for passwords.

Listing Users
-------------

View all users in the system:

.. code-block:: bash

   poetry run python -m regsight.cli list-users

Output:

.. code-block:: text

   Found 3 user(s):

     admin                admin@example.com              ✓ Active
     jsmith               john.smith@example.com         ✓ Active
     analyst1             analyst@example.com            ✗ Inactive

Deactivating Users
------------------

Disable a user account without deleting it:

.. code-block:: bash

   poetry run python -m regsight.cli deactivate-user jsmith

Deactivated users:

* Cannot log in
* Retain all historical data
* Can be reactivated later

Reactivating Users
------------------

Re-enable a deactivated account:

.. code-block:: bash

   poetry run python -m regsight.cli activate-user jsmith

Resetting Passwords
-------------------

Reset a user's password:

.. code-block:: bash

   poetry run python -m regsight.cli reset-password jsmith

You'll be prompted to enter the new password twice.

User Roles & Permissions
-------------------------

Current Version
^^^^^^^^^^^^^^^

RegSight v3.0 has a simple user model:

* All users are **analysts**
* All users have **equal permissions**
* No role-based access control (yet)

Planned for v4.0
^^^^^^^^^^^^^^^^

Future versions will support:

* **Admin** role - full system access
* **Analyst** role - review alerts only
* **Read-only** role - view-only access

Authentication & Security
-------------------------

Password Requirements
^^^^^^^^^^^^^^^^^^^^^

Passwords must:

* Be entered twice for confirmation
* Not be empty
* Be stored as bcrypt hashes (never plain text)

Current requirements are lenient. For production, enforce:

* Minimum 12 characters
* Mix of uppercase, lowercase, numbers, symbols
* No common passwords

Session Management
^^^^^^^^^^^^^^^^^^

* Sessions use **JWT tokens**
* Tokens stored in **HTTP-only cookies**
* Default expiration: **24 hours**
* Automatic logout on expiration

Security Best Practices
^^^^^^^^^^^^^^^^^^^^^^^

1. **Use Strong Passwords**

   Generate secure passwords:

   .. code-block:: bash

      python -c "import secrets, string; print(''.join(secrets.choice(string.ascii_letters + string.digits + string.punctuation) for _ in range(20)))"

2. **Rotate Credentials Regularly**

   Reset passwords every 90 days:

   .. code-block:: bash

      poetry run python -m regsight.cli reset-password {username}

3. **Deactivate Unused Accounts**

   Remove access for departed staff immediately:

   .. code-block:: bash

      poetry run python -m regsight.cli deactivate-user {username}

4. **Audit User Activity**

   Check active users regularly:

   .. code-block:: bash

      poetry run python -m regsight.cli list-users

5. **Use HTTPS in Production**

   Never run production over HTTP - cookies will be exposed.

Troubleshooting
---------------

**"User already exists" error**

   Username or email is taken. Use a different username.

**"User not found" error**

   Check spelling:

   .. code-block:: bash

      poetry run python -m regsight.cli list-users

**Cannot log in after creating user**

   Verify user is active:

   .. code-block:: bash

      poetry run python -m regsight.cli list-users

   Activate if needed:

   .. code-block:: bash

      poetry run python -m regsight.cli activate-user {username}

**Password reset not working**

   Make sure you're typing the password correctly (it's hidden).

   Try with a simple password first, then change to a secure one.

Advanced: Direct Database Access
---------------------------------

.. warning::
   Only for experienced administrators. Direct database changes can break the system.

Query users directly:

.. code-block:: sql

   SELECT uuid, username, email, is_active, created_at
   FROM users
   ORDER BY created_at DESC;

Update user via SQL:

.. code-block:: sql

   UPDATE users
   SET is_active = false
   WHERE username = 'jsmith';

.. note::
   Always use the CLI when possible. Direct SQL bypasses application logic.

API-Based User Management
--------------------------

Currently, user management is CLI-only. API endpoints for user management are planned for v4.0.

For now, use the CLI or direct database access.

Next Steps
----------

* :doc:`managing-watchers` - Set up monitoring
* :doc:`reviewing-alerts` - Alert workflow
* :doc:`../admin-guide/configuration` - System configuration
