Production Deployment
=====================

Guide to deploying RegSight Watcher in production.

Prerequisites
-------------

* **Linux server** (Ubuntu 22.04 LTS recommended)
* **Python 3.11+**
* **MySQL 8.0+**
* **Nginx** (reverse proxy)
* **Systemd** (service management)
* **SSL certificate** (Let's Encrypt recommended)

Server Setup
------------

1. Update System
^^^^^^^^^^^^^^^^

.. code-block:: bash

   sudo apt update && sudo apt upgrade -y
   sudo apt install python3.11 python3-pip nginx mysql-server -y

2. Install Poetry
^^^^^^^^^^^^^^^^^

.. code-block:: bash

   curl -sSL https://install.python-poetry.org | python3 -
   echo 'export PATH="/root/.local/bin:$PATH"' >> ~/.bashrc
   source ~/.bashrc

3. Create Application User
^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   sudo useradd -m -s /bin/bash regsight
   sudo su - regsight

Database Setup
--------------

1. Create Database
^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   sudo mysql -u root -p

.. code-block:: sql

   CREATE DATABASE regsight_watcher CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'regsight'@'localhost' IDENTIFIED BY 'STRONG_PASSWORD_HERE';
   GRANT ALL PRIVILEGES ON regsight_watcher.* TO 'regsight'@'localhost';
   FLUSH PRIVILEGES;
   EXIT;

2. Secure MySQL
^^^^^^^^^^^^^^^

.. code-block:: bash

   sudo mysql_secure_installation

Application Deployment
----------------------

1. Clone Repository
^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   cd /opt
   sudo git clone https://github.com/your-org/regsight-watcher.git
   sudo chown -R regsight:regsight regsight-watcher
   cd regsight-watcher

2. Install Dependencies
^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   sudo su - regsight
   cd /opt/regsight-watcher
   poetry install --no-dev

3. Configure Environment
^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   cp .env.example .env
   nano .env

Set production values:

.. code-block:: bash

   DATABASE_URL=mysql+pymysql://regsight:YOUR_PASSWORD@localhost/regsight_watcher
   SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
   STORAGE_PATH=/var/lib/regsight/snapshots
   LOG_LEVEL=WARNING
   LOG_FORMAT=json

4. Run Migrations
^^^^^^^^^^^^^^^^^

.. code-block:: bash

   poetry run alembic upgrade head

5. Create Storage Directory
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   sudo mkdir -p /var/lib/regsight/snapshots
   sudo chown -R regsight:regsight /var/lib/regsight

6. Create Admin User
^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   poetry run python -m regsight.cli create-user \\
     --username admin \\
     --email admin@example.com

Systemd Service
---------------

Create service file:

.. code-block:: bash

   sudo nano /etc/systemd/system/regsight.service

.. code-block:: ini

   [Unit]
   Description=RegSight Watcher
   After=network.target mysql.service

   [Service]
   Type=notify
   User=regsight
   Group=regsight
   WorkingDirectory=/opt/regsight-watcher
   Environment="PATH=/home/regsight/.local/bin:/usr/local/bin:/usr/bin"
   ExecStart=/home/regsight/.local/bin/poetry run uvicorn src.regsight.web.app:app --host 0.0.0.0 --port 8000 --workers 4
   Restart=always
   RestartSec=10

   [Install]
   WantedBy=multi-user.target

Enable and start:

.. code-block:: bash

   sudo systemctl daemon-reload
   sudo systemctl enable regsight
   sudo systemctl start regsight
   sudo systemctl status regsight

Nginx Configuration
-------------------

Create Nginx config:

.. code-block:: bash

   sudo nano /etc/nginx/sites-available/regsight

.. code-block:: nginx

   server {
       listen 80;
       server_name regsight.example.com;

       # Redirect to HTTPS
       return 301 https://$server_name$request_uri;
   }

   server {
       listen 443 ssl http2;
       server_name regsight.example.com;

       ssl_certificate /etc/letsencrypt/live/regsight.example.com/fullchain.pem;
       ssl_certificate_key /etc/letsencrypt/live/regsight.example.com/privkey.pem;

       # SSL config
       ssl_protocols TLSv1.2 TLSv1.3;
       ssl_ciphers HIGH:!aNULL:!MD5;
       ssl_prefer_server_ciphers on;

       # Security headers
       add_header X-Frame-Options "SAMEORIGIN" always;
       add_header X-Content-Type-Options "nosniff" always;
       add_header X-XSS-Protection "1; mode=block" always;

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }

Enable site:

.. code-block:: bash

   sudo ln -s /etc/nginx/sites-available/regsight /etc/nginx/sites-enabled/
   sudo nginx -t
   sudo systemctl reload nginx

SSL Certificate
---------------

Using Let's Encrypt:

.. code-block:: bash

   sudo apt install certbot python3-certbot-nginx -y
   sudo certbot --nginx -d regsight.example.com
   sudo systemctl reload nginx

Firewall
--------

.. code-block:: bash

   sudo ufw allow 22/tcp
   sudo ufw allow 80/tcp
   sudo ufw allow 443/tcp
   sudo ufw enable

Monitoring & Logging
--------------------

View logs:

.. code-block:: bash

   # Application logs
   sudo journalctl -u regsight -f

   # Nginx logs
   sudo tail -f /var/log/nginx/error.log
   sudo tail -f /var/log/nginx/access.log

Backup Strategy
---------------

Database backup:

.. code-block:: bash

   mysqldump -u regsight -p regsight_watcher > backup_$(date +%Y%m%d).sql

Snapshot backup:

.. code-block:: bash

   tar -czf snapshots_$(date +%Y%m%d).tar.gz /var/lib/regsight/snapshots

Automate with cron:

.. code-block:: bash

   0 2 * * * /opt/regsight/backup.sh

Maintenance
-----------

Update application:

.. code-block:: bash

   cd /opt/regsight-watcher
   git pull
   poetry install --no-dev
   poetry run alembic upgrade head
   sudo systemctl restart regsight

Health Checks
-------------

.. code-block:: bash

   curl https://regsight.example.com/health

Should return:

.. code-block:: json

   {"status": "healthy", "service": "RegSight Watcher"}

Troubleshooting
---------------

See :doc:`troubleshooting` for common issues.
