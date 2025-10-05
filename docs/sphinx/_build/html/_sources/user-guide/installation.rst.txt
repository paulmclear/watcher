Installation
============

This guide walks you through installing RegSight Watcher from scratch.

Prerequisites
-------------

Before installing RegSight Watcher, ensure you have:

* **Python 3.11 or higher**
* **Poetry** (Python dependency manager)
* **MySQL 8.0+** (for production) or SQLite (for development)
* **Git** (to clone the repository)

System Requirements
-------------------

Minimum:
  * 2 CPU cores
  * 4 GB RAM
  * 10 GB disk space

Recommended:
  * 4+ CPU cores
  * 8 GB RAM
  * 50 GB disk space (for snapshot storage)

Installation Steps
------------------

1. Clone the Repository
^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   git clone https://github.com/your-org/regsight-watcher.git
   cd regsight-watcher

2. Install Poetry
^^^^^^^^^^^^^^^^^

If you don't have Poetry installed:

.. code-block:: bash

   curl -sSL https://install.python-poetry.org | python3 -

Verify installation:

.. code-block:: bash

   poetry --version

3. Install Dependencies
^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   poetry install

This will:

* Create a virtual environment
* Install all Python dependencies
* Install the ``regsight`` package in editable mode

4. Configure Environment
^^^^^^^^^^^^^^^^^^^^^^^^

Copy the example environment file:

.. code-block:: bash

   cp .env.example .env

Edit ``.env`` with your settings:

.. code-block:: bash

   # Database (MySQL for production)
   DATABASE_URL=mysql+pymysql://regsight:password@localhost/regsight_watcher

   # Or SQLite for development
   # DATABASE_URL=sqlite:///./regsight.db

   # Security
   SECRET_KEY=your-secret-key-here-change-this

   # Storage
   STORAGE_PATH=./storage/snapshots

   # Logging
   LOG_LEVEL=INFO

.. warning::
   **Never use the default SECRET_KEY in production!** Generate a secure key:

   .. code-block:: bash

      python -c "import secrets; print(secrets.token_urlsafe(32))"

5. Set Up Database
^^^^^^^^^^^^^^^^^^

For **MySQL** (recommended for production):

.. code-block:: bash

   # Create database
   mysql -u root -p
   CREATE DATABASE regsight_watcher CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'regsight'@'localhost' IDENTIFIED BY 'your-password';
   GRANT ALL PRIVILEGES ON regsight_watcher.* TO 'regsight'@'localhost';
   FLUSH PRIVILEGES;
   EXIT;

For **SQLite** (development only):

No setup needed - database file will be created automatically.

6. Run Database Migrations
^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   poetry run alembic upgrade head

This creates all necessary database tables.

7. Create Admin User
^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   poetry run python -m regsight.cli create-user

You'll be prompted for:

* Username
* Email
* Password

.. note::
   The first user you create should be your admin account.

8. Verify Installation
^^^^^^^^^^^^^^^^^^^^^^^

Start the development server:

.. code-block:: bash

   poetry run uvicorn src.regsight.web.app:app --reload

Visit http://localhost:8000

You should see the RegSight Watcher login page.

Quick Test
----------

1. Log in with your admin credentials
2. Visit http://localhost:8000/ui/alerts
3. You should see an empty alerts dashboard

✅ Installation successful!

Docker Installation (Alternative)
----------------------------------

If you prefer Docker:

.. code-block:: bash

   # Build image
   docker build -t regsight-watcher .

   # Run with docker-compose
   docker-compose up -d

This starts:

* RegSight web application (port 8000)
* MySQL database (port 3306)
* Worker process (background)

Environment Variables in Docker
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Edit ``docker-compose.yml`` to configure:

.. code-block:: yaml

   environment:
     - DATABASE_URL=mysql+pymysql://regsight:password@db/regsight_watcher
     - SECRET_KEY=${SECRET_KEY}
     - STORAGE_PATH=/app/storage

Troubleshooting
---------------

**Poetry command not found**
   Add Poetry to your PATH or use the full path:

   .. code-block:: bash

      ~/.local/bin/poetry install

**Database connection failed**
   Check that MySQL is running:

   .. code-block:: bash

      mysql -u regsight -p

   Verify DATABASE_URL in ``.env`` is correct.

**Import errors**
   Make sure you're using Poetry's virtual environment:

   .. code-block:: bash

      poetry shell
      # Or prefix commands with: poetry run

**Port 8000 already in use**
   Change the port:

   .. code-block:: bash

      poetry run uvicorn src.regsight.web.app:app --reload --port 8001

Next Steps
----------

* :doc:`getting-started` - Create your first watcher
* :doc:`user-management` - Manage user accounts
* :doc:`../admin-guide/configuration` - Advanced configuration
