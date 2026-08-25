# 3LT Janeway 1.8.1 Deployment Guide for a Hostinger Ubuntu VPS

This guide explains how to deploy the 3LT journal as a clean Janeway 1.8.1 installation on a Hostinger Ubuntu VPS. It is written for someone new to Linux servers, Docker, Nginx, Django, and Janeway.

The intended public journal address is:

```text
https://www.3ltj.com/
```

The intended application configuration is:

```text
Janeway version: v1.8.1
Journal code:     3lt
Journal name:     3LT
Journal theme:    threelt
Base theme:       OLH
Publisher:        Awraaq Publisher
Publisher URL:    https://alawraaq.com/
```

> **Important:** Do not expose the repository's existing `docker-compose.yml` on the internet. It runs Django's development server, enables development settings, exposes pgAdmin, uses a debugging email service, and contains predictable database credentials. This guide creates a separate production configuration.

---

## 1. What the Deployment Will Contain

The production request path will be:

```text
Visitor
  |
  v
Hostinger VPS firewall (ports 80 and 443)
  |
  v
Nginx and Let's Encrypt TLS on Ubuntu
  |
  v
127.0.0.1:8000
  |
  v
Janeway running under Gunicorn in Docker
  |
  +-- PostgreSQL in a private Docker network
  +-- Persistent article and workflow files
  +-- Persistent uploaded media
  +-- Generated static files
  +-- Scheduled Janeway management commands
```

Only Nginx will be publicly reachable. PostgreSQL, Janeway's internal port, and the Docker daemon must not be exposed to the internet.

---

## 2. Information Required Before Launch

Obtain these values before the final public launch. The installation can be prepared without all integrations, but features with missing credentials must remain disabled.

### 2.1 Required server information

- Hostinger VPS IPv4 address
- Root password or initial SSH access
- A public SSH key for the administrator's computer
- Access to the DNS zone for `3ltj.com`
- A private Git repository or a secure release archive containing this project

### 2.2 Required secrets

- A newly generated Django secret key
- A newly generated PostgreSQL password
- Production SMTP hostname, port, username, password, From address, and error address

### 2.3 Integrations that must remain disabled until credentials exist

- ORCID authentication
- Crossref deposits
- Google Analytics
- External plagiarism/similarity service

Never place passwords, API secrets, SSH private keys, or recovery codes in Git, this guide, screenshots, tickets, or ordinary email.

---

## 3. Preserve the Existing Site Before Changing Anything

If `www.3ltj.com` currently points to another server or an OJS installation:

1. Do not delete or overwrite that installation.
2. Export its database and uploaded files.
3. Record its current DNS records and server IP.
4. Lower the DNS TTL to approximately 300 seconds at least several hours before cutover, if possible.
5. Build and test Janeway on the new VPS before changing public DNS.
6. Keep the previous host available until the new installation has passed final checks.

In Hostinger, create a VPS snapshot immediately before major installation or cutover work. A snapshot is only a short-term checkpoint; it does not replace database and uploaded-file backups.

---

## 4. Make Sure the 3LT Theme Is Included in Git

Janeway's `.gitignore` ignores custom themes under `src/themes/*`. The current 3LT theme therefore will not be included by a normal `git add` command.

On the development computer, from the repository root:

```bash
cd /home/hk/github/janeway-1.8.1
git describe --tags --always
git status --short
git add -f src/themes/threelt
git add HOSTINGER_VPS_DEPLOYMENT_GUIDE.md
git status --short
```

The version check should identify `v1.8.1`. Review the staged files before committing:

```bash
git diff --cached --stat
git diff --cached --check
```

Commit and push only after reviewing the complete change set:

```bash
git commit -m "Add 3LT theme and production deployment documentation"
git push
```

If the project is not being deployed through Git, create a versioned archive and checksum instead. The archive must include `src/themes/threelt/configure_journal.py` and every authored file under `src/themes/threelt/`.

Do not copy local development database data, demo articles, `@demo.invalid` accounts, logs, screenshots, or `__pycache__` directories to production.

---

## 5. Provision the Hostinger VPS

### 5.1 Choose the operating system

Use Hostinger's Ubuntu 24.04 Docker VPS template. A practical starting size for Janeway, PostgreSQL, Docker image builds, and operating-system overhead is:

```text
CPU:     2 virtual CPUs or more
Memory:  4 GB RAM or more
Disk:    80 GB SSD or more, adjusted for expected article files and backups
```

Do not reinstall the VPS operating system if it already contains production data. Reinstalling an OS erases the server.

### 5.2 Connect using SSH

Replace `VPS_IP` with the actual address:

```bash
ssh root@VPS_IP
```

Confirm the operating system:

```bash
cat /etc/os-release
uname -a
```

### 5.3 Update the operating system

```bash
apt update
apt upgrade -y
apt install -y acl ca-certificates curl git make nginx certbot python3-certbot-nginx ufw unattended-upgrades
```

If the upgrade reports that a reboot is required:

```bash
reboot
```

Wait for the VPS to restart, then reconnect:

```bash
ssh root@VPS_IP
```

### 5.4 Create a deployment user

```bash
adduser deploy
usermod -aG sudo deploy
```

Copy the root user's authorized SSH keys to the deployment account:

```bash
install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
cp /root/.ssh/authorized_keys /home/deploy/.ssh/authorized_keys
chown deploy:deploy /home/deploy/.ssh/authorized_keys
chmod 600 /home/deploy/.ssh/authorized_keys
```

Open a second terminal on the local computer and verify the new account before changing SSH security:

```bash
ssh deploy@VPS_IP
sudo whoami
```

Expected output from `sudo whoami`:

```text
root
```

Do not disable password or root SSH access until key-based access for `deploy` has been tested successfully.

### 5.5 Configure the firewall

Allow SSH before enabling UFW:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status verbose
```

Also configure Hostinger's managed VPS firewall to allow only:

```text
22/tcp   SSH, preferably restricted to trusted administrator IP addresses
80/tcp   HTTP
443/tcp  HTTPS
```

Do not open ports `5432`, `8000`, `8001`, or `2375` publicly.

Docker-published ports can bypass normal UFW behavior. This guide binds Janeway explicitly to `127.0.0.1`, and it does not publish the PostgreSQL port.

---

## 6. Install or Verify Docker

Hostinger's Docker template normally has Docker and the Compose plugin installed.

Check them:

```bash
docker version
docker compose version
sudo systemctl status docker --no-pager
```

If Docker is absent, follow Docker's official Ubuntu repository installation procedure. Do not use the convenience installation script for a production host.

Add the deployment user to the Docker group:

```bash
sudo usermod -aG docker deploy
```

Log out and reconnect so the new group membership applies:

```bash
exit
ssh deploy@VPS_IP
```

Verify that Docker works without `sudo`:

```bash
docker run --rm hello-world
docker compose version
```

> Membership in the Docker group effectively grants root-level control of the server. Only trusted administrators should belong to this group.

---

## 7. Create the Production Files in the Repository

Create the following files on the development branch, review them, and commit them before deploying. The examples below are complete starting configurations.

### 7.1 Create `Dockerfile.production`

From the repository root:

```bash
nano Dockerfile.production
```

Enter:

```dockerfile
FROM birkbeckctp/janeway-base:latest

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /vol/janeway

COPY requirements.txt /vol/janeway/requirements.txt

RUN apt-get update \
    && apt-get install -y --no-install-recommends gettext \
    && pip3 install --no-cache-dir -r /vol/janeway/requirements.txt \
    && pip3 install --no-cache-dir gunicorn==23.0.0 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY . /vol/janeway

RUN cp /vol/janeway/src/core/janeway_global_settings.py \
       /vol/janeway/src/core/settings.py

EXPOSE 8000

CMD ["gunicorn", "--chdir", "/vol/janeway/src", "core.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120", "--access-logfile", "-", "--error-logfile", "-"]
```

Save in Nano with `Ctrl+O`, press Enter, and exit with `Ctrl+X`.

The Janeway base image currently uses the moving `latest` tag. After a successful tested build, record its immutable digest:

```bash
docker pull birkbeckctp/janeway-base:latest
docker image inspect birkbeckctp/janeway-base:latest --format '{{index .RepoDigests 0}}'
```

For strict reproducibility, replace `latest` in `Dockerfile.production` with the tested digest before final deployment.

### 7.2 Create `src/core/production_settings.py`

```bash
nano src/core/production_settings.py
```

Enter:

```python
import os


def env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


DEBUG = False
SECRET_KEY = os.environ["JANEWAY_SECRET_KEY"]

DEFAULT_HOST = "https://www.3ltj.com"
URL_CONFIG = "domain"

ALLOWED_HOSTS = [
    "www.3ltj.com",
    "3ltj.com",
]

CSRF_TRUSTED_ORIGINS = [
    "https://www.3ltj.com",
]

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# Enable HSTS only after HTTPS has been verified for every required hostname.
SECURE_HSTS_SECONDS = int(os.environ.get("JANEWAY_HSTS_SECONDS", "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["POSTGRES_DB"],
        "USER": os.environ["POSTGRES_USER"],
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "HOST": "postgres",
        "PORT": "5432",
        "CONN_MAX_AGE": 60,
    }
}

EMAIL_BACKEND = os.environ.get(
    "JANEWAY_EMAIL_BACKEND",
    "django.core.mail.backends.smtp.EmailBackend",
)
EMAIL_HOST = os.environ.get("JANEWAY_EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("JANEWAY_EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("JANEWAY_EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("JANEWAY_EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("JANEWAY_EMAIL_USE_TLS", True)
EMAIL_USE_SSL = env_bool("JANEWAY_EMAIL_USE_SSL", False)
DEFAULT_FROM_EMAIL = os.environ.get(
    "JANEWAY_DEFAULT_FROM_EMAIL",
    "Editor, 3LT <editor@3ltj.com>",
)
SERVER_EMAIL = os.environ.get(
    "JANEWAY_SERVER_EMAIL",
    "editor@3ltj.com",
)

LANGUAGE_CODE = "en"
TIME_ZONE = "UTC"
USE_TZ = True

# Keep ORCID off until production credentials and callback URLs are approved.
ENABLE_ORCID = env_bool("JANEWAY_ENABLE_ORCID", False)
ORCID_CLIENT_ID = os.environ.get("ORCID_CLIENT_ID", "")
ORCID_CLIENT_SECRET = os.environ.get("ORCID_CLIENT_SECRET", "")

# Configure hCaptcha or reCAPTCHA before launch if public-registration spam
# protection is required. Blank disables the CAPTCHA integration.
CAPTCHA_TYPE = os.environ.get("JANEWAY_CAPTCHA_TYPE", "")
RECAPTCHA_PUBLIC_KEY = os.environ.get("RECAPTCHA_PUBLIC_KEY", "")
RECAPTCHA_PRIVATE_KEY = os.environ.get("RECAPTCHA_PRIVATE_KEY", "")
HCAPTCHA_SITEKEY = os.environ.get("HCAPTCHA_SITEKEY", "")
HCAPTCHA_SECRET = os.environ.get("HCAPTCHA_SECRET", "")
```

### 7.3 Create `.env.production.example`

This file documents required variables but must contain no real secrets:

```bash
nano .env.production.example
```

Enter:

```dotenv
COMPOSE_PROJECT_NAME=threelt
JANEWAY_SETTINGS_MODULE=core.production_settings

JANEWAY_SECRET_KEY=replace-with-a-long-random-production-secret

POSTGRES_DB=janeway
POSTGRES_USER=janeway
POSTGRES_PASSWORD=replace-with-a-long-random-database-password

JANEWAY_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
JANEWAY_EMAIL_HOST=replace-with-smtp-hostname
JANEWAY_EMAIL_PORT=587
JANEWAY_EMAIL_HOST_USER=replace-with-smtp-username
JANEWAY_EMAIL_HOST_PASSWORD=replace-with-smtp-password
JANEWAY_EMAIL_USE_TLS=True
JANEWAY_EMAIL_USE_SSL=False
JANEWAY_DEFAULT_FROM_EMAIL="Editor, 3LT <editor@3ltj.com>"
JANEWAY_SERVER_EMAIL=editor@3ltj.com

JANEWAY_ENABLE_ORCID=False
ORCID_CLIENT_ID=
ORCID_CLIENT_SECRET=

JANEWAY_CAPTCHA_TYPE=
RECAPTCHA_PUBLIC_KEY=
RECAPTCHA_PRIVATE_KEY=
HCAPTCHA_SITEKEY=
HCAPTCHA_SECRET=

# Leave at zero until HTTPS has been fully verified.
JANEWAY_HSTS_SECONDS=0
```

Ensure `.env.production` itself is ignored by Git:

```bash
git check-ignore .env.production
```

The repository already ignores `.env`, but confirm the exact production filename. If it is not ignored, add this line to `.gitignore`:

```gitignore
.env.production
```

### 7.4 Create `compose.production.yml`

```bash
nano compose.production.yml
```

Enter:

```yaml
name: threelt

services:
  postgres:
    image: postgres:15
    restart: unless-stopped
    env_file:
      - ${JANEWAY_ENV_FILE:-.env.production}
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - ./data/postgres:/var/lib/postgresql/data
    networks:
      - janeway_private
    healthcheck:
      test:
        - CMD-SHELL
        - pg_isready -U "$${POSTGRES_USER}" -d "$${POSTGRES_DB}"
      interval: 10s
      timeout: 5s
      retries: 10

  web:
    build:
      context: .
      dockerfile: Dockerfile.production
    restart: unless-stopped
    env_file:
      - ${JANEWAY_ENV_FILE:-.env.production}
    environment:
      JANEWAY_SETTINGS_MODULE: core.production_settings
    depends_on:
      postgres:
        condition: service_healthy
    ports:
      - "127.0.0.1:8000:8000"
    volumes:
      - ./data/media:/vol/janeway/src/media
      - ./data/files:/vol/janeway/src/files
      - ./data/collected-static:/vol/janeway/src/collected-static
      - ./logs:/vol/janeway/logs
    networks:
      - janeway_private
    command:
      - gunicorn
      - --chdir
      - /vol/janeway/src
      - core.wsgi:application
      - --bind
      - 0.0.0.0:8000
      - --workers
      - "3"
      - --timeout
      - "120"
      - --access-logfile
      - "-"
      - --error-logfile
      - "-"
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - "import socket; s=socket.create_connection(('127.0.0.1', 8000), 5); s.close()"
      interval: 30s
      timeout: 10s
      retries: 5
      start_period: 40s

networks:
  janeway_private:
    driver: bridge
```

There is deliberately no PostgreSQL `ports:` entry and no pgAdmin or debugging SMTP service.

### 7.5 Validate the new files locally

```bash
python3 -m py_compile src/core/production_settings.py
python3 -m py_compile src/themes/threelt/configure_journal.py
JANEWAY_ENV_FILE=.env.production.example \
docker compose --env-file .env.production.example \
  -f compose.production.yml config >/tmp/3lt-compose-check.yml
git diff --check
```

Review `/tmp/3lt-compose-check.yml` and ensure no secret has accidentally been included.

Commit these production files before the VPS deployment:

```bash
git add Dockerfile.production compose.production.yml .env.production.example
git add src/core/production_settings.py
git add -f src/themes/threelt
git diff --cached --check
git commit -m "Add production deployment configuration for 3LT"
git push
```

---

## 8. Clone the Project on the VPS

Connect as the deployment user:

```bash
ssh deploy@VPS_IP
```

Create the installation directory:

```bash
sudo mkdir -p /opt/3lt-janeway
sudo chown deploy:deploy /opt/3lt-janeway
```

Clone the private repository. Replace the example URL:

```bash
git clone YOUR_PRIVATE_GIT_REPOSITORY_URL /opt/3lt-janeway
cd /opt/3lt-janeway
git describe --tags --always
git status --short
```

Confirm that the theme and script exist:

```bash
test -f src/themes/threelt/configure_journal.py
test -f src/themes/threelt/build_assets.py
test -f src/themes/threelt/assets/css/theme.css
test -f src/themes/threelt/assets/js/theme.js
```

No output and exit status zero means the files exist.

Create persistent directories:

```bash
mkdir -p data/postgres data/media data/files data/collected-static logs backups
chmod 750 data logs backups
```

---

## 9. Create the Real Production Environment File

Copy the example:

```bash
cp .env.production.example .env.production
chmod 600 .env.production
```

Generate secrets. Run each command separately and store the values in a password manager:

```bash
openssl rand -base64 48
openssl rand -base64 48
```

Use one value for `JANEWAY_SECRET_KEY` and the other for `POSTGRES_PASSWORD`.

Edit the file:

```bash
nano .env.production
```

Replace every `replace-with-...` value. Do not leave example credentials in production.

Confirm permissions and that Git does not track the file:

```bash
stat -c '%a %U %G %n' .env.production
git status --short
git check-ignore -v .env.production
```

Expected permissions begin with `600`.

---

## 10. Build the Production Image

From `/opt/3lt-janeway`:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml config --quiet

docker compose --env-file .env.production \
  -f compose.production.yml build
```

Inspect images:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml images
```

Start PostgreSQL only:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml up -d postgres

docker compose --env-file .env.production \
  -f compose.production.yml ps
```

Wait until PostgreSQL reports `healthy`.

---

## 11. Run the Clean Janeway Installer

Run the installer interactively:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py install_janeway
```

Use these answers:

```text
Press name: Awraaq Publisher
Press domain: 3ltj.com
Press main contact (email): contact@3ltj.com

Journal #1 code: 3lt
Journal #1 domain (Optional): [press Enter and leave blank]
Journal #1 name: 3LT
Journal #1 description: 3LT is a quarterly open-access, double-anonymous peer-reviewed journal for research in English studies.
```

The installer will ask you to create a superuser. Use a real administrator email, a unique username if requested, and a long password stored in a password manager.

If the superuser step was skipped or failed, create it separately:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py createsuperuser
```

Do not run `seed_demo_data.py` in production.

---

## 12. Apply Database Migrations

The installer runs migrations, but explicitly confirm the final migration state:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py migrate --noinput
```

Check for unapplied migrations:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py showmigrations --plan
```

---

## 13. Run the 3LT Configuration Script

### 13.1 Verify that the script is inside the image

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  test -f /vol/janeway/src/themes/threelt/configure_journal.py
```

### 13.2 Run a dry run first

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py shell -c \
  "from themes.threelt.configure_journal import configure; configure(configure_production_domain=True)"
```

Review every proposed change. The production switch configures both:

```text
Journal.domain = www.3ltj.com
Journal.is_secure = True
```

### 13.3 Apply the configuration

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py shell -c \
  "from themes.threelt.configure_journal import configure; configure(apply=True, configure_production_domain=True)"
```

### 13.4 Prove that it is idempotent

Run the dry run again:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py shell -c \
  "from themes.threelt.configure_journal import configure; configure(configure_production_domain=True)"
```

Expected result after a clean successful application:

```text
Changes: 0
```

The exact “already correct” count may increase when new confirmed settings are added to the script, so the important assertion is zero pending changes.

---

## 14. Build Theme Assets and Collect Static Files

The theme asset builder writes generated 3LT assets into `src/static/threelt`. Because a one-off container is temporary, run `build_assets` and `collectstatic` in the same container command so the final files are copied into the persistent collected-static directory:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  sh -c "python src/manage.py build_assets && python src/manage.py collectstatic --noinput"
```

Verify the persistent files on the host:

```bash
test -f data/collected-static/threelt/css/theme.css
test -f data/collected-static/threelt/js/theme.js
sha256sum data/collected-static/threelt/css/theme.css
sha256sum data/collected-static/threelt/js/theme.js
```

Allow the host's Nginx user to traverse and read only the public static and
media directories. The default ACLs also apply to files created later:

```bash
sudo setfacl -m u:www-data:x /opt/3lt-janeway/data
sudo setfacl -R -m u:www-data:rX data/collected-static data/media
sudo setfacl -R -d -m u:www-data:rX data/collected-static data/media
```

Do not grant Nginx direct access to `data/files`; that directory can contain
private submission and workflow files.

An HTML page may load successfully while the theme CSS and JavaScript return 404. Always verify these files separately.

---

## 15. Generate Robots and Sitemaps

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py generate_robots

docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py generate_sitemaps
```

These generated files are stored under Janeway's persistent `src/files` mount.

---

## 16. Start Janeway

```bash
docker compose --env-file .env.production \
  -f compose.production.yml up -d

docker compose --env-file .env.production \
  -f compose.production.yml ps

docker compose --env-file .env.production \
  -f compose.production.yml logs --tail=200 web
```

Test the application locally on the VPS while supplying the correct Host header:

```bash
curl -I -H 'Host: www.3ltj.com' http://127.0.0.1:8000/
```

Because production settings enforce HTTPS, an HTTP request may redirect. That is expected.

Run Django checks:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml exec -T web \
  python src/manage.py check

docker compose --env-file .env.production \
  -f compose.production.yml exec -T web \
  python src/manage.py check --deploy
```

Review every `check --deploy` warning. Do not ignore a security warning without understanding why it is acceptable behind Nginx.

---

## 17. Configure DNS

In the DNS manager for `3ltj.com`, create or update:

```text
Type  Name  Value
A     @     VPS_IPV4_ADDRESS
A     www   VPS_IPV4_ADDRESS
```

Add `AAAA` records only if IPv6 is configured and tested on the VPS.

Check propagation:

```bash
dig +short 3ltj.com A
dig +short www.3ltj.com A
```

Both should return the Hostinger VPS IPv4 address before requesting TLS certificates.

If the old site must remain online during testing, use a staging hostname first or temporarily override the domain on the administrator's computer in its hosts file. Do not cut over public DNS until the application has passed staging checks.

---

## 18. Configure Nginx Before TLS

Create the initial HTTP configuration:

```bash
sudo nano /etc/nginx/sites-available/3ltj
```

Enter:

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name 3ltj.com www.3ltj.com;

    client_max_body_size 100M;

    location /static/ {
        alias /opt/3lt-janeway/data/collected-static/;
        access_log off;
        expires 7d;
        add_header X-Content-Type-Options nosniff always;
    }

    location /media/ {
        alias /opt/3lt-janeway/data/media/;
        expires 1d;
        add_header X-Content-Type-Options nosniff always;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 30s;
        proxy_send_timeout 120s;
        proxy_read_timeout 120s;
    }
}
```

Do not create an Nginx alias for `/opt/3lt-janeway/data/files/`. Janeway must control access to manuscript, review, production, and galley files.

Enable the site:

```bash
sudo ln -s /etc/nginx/sites-available/3ltj /etc/nginx/sites-enabled/3ltj
sudo nginx -t
sudo systemctl reload nginx
```

If `/etc/nginx/sites-enabled/default` conflicts with the domain, disable the default site by moving its symlink to a safe backup location rather than deleting configuration permanently:

```bash
sudo mv /etc/nginx/sites-enabled/default /etc/nginx/sites-enabled/default.disabled
sudo nginx -t
sudo systemctl reload nginx
```

---

## 19. Obtain the TLS Certificate

Only run this after both DNS names resolve to the VPS:

```bash
sudo certbot --nginx -d www.3ltj.com -d 3ltj.com
```

Choose the HTTPS redirect option when Certbot asks.

Test renewal:

```bash
sudo certbot renew --dry-run
sudo systemctl status certbot.timer --no-pager
```

Verify:

```bash
curl -I http://3ltj.com/
curl -I http://www.3ltj.com/
curl -I https://3ltj.com/
curl -I https://www.3ltj.com/
```

The desired final behavior is:

```text
http://3ltj.com/*      -> https://www.3ltj.com/*
http://www.3ltj.com/*  -> https://www.3ltj.com/*
https://3ltj.com/*     -> https://www.3ltj.com/*
https://www.3ltj.com/  -> Janeway 3LT journal
```

Certbot may generate a working TLS configuration but not the exact apex-to-`www` redirect. After Certbot succeeds, review `/etc/nginx/sites-available/3ltj` and make the apex redirect explicit if necessary:

```nginx
server {
    listen 443 ssl;
    listen [::]:443 ssl;
    server_name 3ltj.com;

    ssl_certificate /etc/letsencrypt/live/www.3ltj.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/www.3ltj.com/privkey.pem;

    return 301 https://www.3ltj.com$request_uri;
}
```

Always run these after editing Nginx:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

After HTTPS and redirects have been stable and verified, set in `.env.production`:

```dotenv
JANEWAY_HSTS_SECONDS=31536000
```

Then recreate the web container:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml up -d --force-recreate web
```

Do not enable HSTS before confirming HTTPS for every hostname that must remain accessible.

---

## 20. Configure Scheduled Janeway Tasks

The `install_cron` command is not reliable inside an ephemeral Docker container because the container's crontab is not the host scheduler. Configure the jobs in the deployment user's host crontab.

Open the crontab:

```bash
crontab -e
```

Add:

```cron
*/30 * * * * cd /opt/3lt-janeway && docker compose --env-file .env.production -f compose.production.yml exec -T web python src/manage.py execute_cron_tasks >> /opt/3lt-janeway/logs/cron.log 2>&1
0 */4 * * * cd /opt/3lt-janeway && docker compose --env-file .env.production -f compose.production.yml exec -T web python src/manage.py generate_sitemaps >> /opt/3lt-janeway/logs/cron.log 2>&1
0 23 * * * cd /opt/3lt-janeway && docker compose --env-file .env.production -f compose.production.yml exec -T web python src/manage.py send_publication_notifications >> /opt/3lt-janeway/logs/cron.log 2>&1
47 2 3 * * cd /opt/3lt-janeway && docker compose --env-file .env.production -f compose.production.yml exec -T web python src/manage.py import_ror_data >> /opt/3lt-janeway/logs/cron.log 2>&1
47 2 4 * * cd /opt/3lt-janeway && docker compose --env-file .env.production -f compose.production.yml exec -T web python src/manage.py match_ror_ids >> /opt/3lt-janeway/logs/cron.log 2>&1
```

List the installed jobs:

```bash
crontab -l
```

Test the main task command manually:

```bash
cd /opt/3lt-janeway
docker compose --env-file .env.production \
  -f compose.production.yml exec -T web \
  python src/manage.py execute_cron_tasks
```

Check the cron log after scheduled execution:

```bash
tail -n 100 /opt/3lt-janeway/logs/cron.log
```

---

## 21. Configure and Test Email

Complete the SMTP values in `.env.production`. Restart the web service afterward:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml up -d --force-recreate web
```

Send a Django test email. Replace the recipient:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml exec -T web \
  python src/manage.py shell -c \
  "from django.core.mail import send_mail; print(send_mail('3LT production email test', 'This is a 3LT SMTP test.', None, ['RECIPIENT@example.com'], fail_silently=False))"
```

Expected output is `1`.

Also test through the browser:

- New user registration/confirmation
- Password reset
- Reviewer invitation
- Review reminder
- Editorial notification
- Reader publication notification

Check SPF, DKIM, and DMARC for the sending domain with the selected email provider. Successful SMTP submission does not guarantee inbox delivery.

---

## 22. ORCID, Crossref, and Analytics

### ORCID

Leave this value disabled until credentials exist:

```dotenv
JANEWAY_ENABLE_ORCID=False
```

When approved, register the exact callback URL required by Janeway in the ORCID production application, add the client ID and secret to `.env.production`, change the flag to `True`, restart the web container, and test both registration-time and profile-time connection.

### Crossref

The configuration script deliberately keeps Crossref disabled. Do not enable deposits until all of these exist:

- Active Crossref membership or sponsorship
- DOI prefix
- Depositor name and email
- Registrant name
- Username/password or API credential
- Approved DOI suffix pattern
- Successful test-server deposit

### Google Analytics

Do not add an Analytics Measurement ID until the consent interface and privacy wording are approved. Verify that no Analytics request is made before consent.

---

## 23. Back Up the Application

Hostinger VPS backups and snapshots are useful, but also create application-level backups of PostgreSQL and persistent files.

### 23.1 Create a manual database dump

```bash
cd /opt/3lt-janeway
BACKUP_DATE=$(date -u +%Y%m%dT%H%M%SZ)
docker compose --env-file .env.production \
  -f compose.production.yml exec -T postgres \
  sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' \
  > "backups/janeway-${BACKUP_DATE}.dump"
```

### 23.2 Back up persistent files

```bash
BACKUP_DATE=$(date -u +%Y%m%dT%H%M%SZ)
tar -czf "backups/janeway-files-${BACKUP_DATE}.tar.gz" \
  data/files data/media
```

### 23.3 Record checksums

```bash
sha256sum backups/janeway-*.dump backups/janeway-files-*.tar.gz \
  > backups/SHA256SUMS
```

Copy backups to the already approved off-site backup location. A backup stored only on the same VPS does not protect against VPS loss.

### 23.4 Restoration warning

Database and VPS restoration overwrites current state. Do not run restoration commands merely as a test on production. Restore into an isolated test environment first, validate the dump and files, and document the result.

---

## 24. Final Production Verification

### 24.1 Container and Django checks

```bash
cd /opt/3lt-janeway
docker compose --env-file .env.production -f compose.production.yml ps
docker compose --env-file .env.production -f compose.production.yml logs --tail=200 web
docker compose --env-file .env.production -f compose.production.yml exec -T web python src/manage.py check --deploy
```

### 24.2 HTTP checks

```bash
curl -I http://3ltj.com/
curl -I https://3ltj.com/
curl -I https://www.3ltj.com/
curl -I https://www.3ltj.com/static/threelt/css/theme.css
curl -I https://www.3ltj.com/static/threelt/js/theme.js
curl -I https://www.3ltj.com/robots.txt
curl -I https://www.3ltj.com/sitemap.xml
```

### 24.3 Public-page checks

Test desktop and mobile layouts for:

- Journal homepage
- Current issue and issue contents
- Archives
- Article page
- Search and filters
- Editorial Board
- About and Submission Guidelines
- Contact and policy pages
- Login
- Registration
- Password reset
- Mobile navigation drawer
- Most Read, using yearly results
- Consent interface
- Article usage metrics
- Reviewer-credit empty and populated states

### 24.4 Workflow checks

Using temporary production-test accounts that will be removed afterward:

- Register and confirm an account
- Log in and log out
- Start a submission
- Verify that an abstract is required
- Verify that only the main manuscript upload area is presented
- Verify that figures/tables are expected inside the manuscript
- Add authors and metadata
- Submit to the editorial workflow
- Invite a reviewer
- Verify reminder scheduling
- Verify double-anonymous presentation
- Verify editor-only workflow remains Janeway's inherited interface

### 24.5 Browser and server evidence

- No browser console errors
- No failed CSS/JavaScript requests
- No mixed HTTP/HTTPS content
- Correct canonical URL
- Secure cookies
- No debug toolbar
- No Django error traceback exposed publicly
- No PostgreSQL or pgAdmin port reachable publicly
- No placeholder publisher, ISSN, contact, DOI, analytics, or account values

---

## 25. Normal Deployment Updates

Do not run `install_janeway` again during an ordinary update.

Before updating:

1. Create a PostgreSQL dump.
2. Back up persistent files.
3. Create a Hostinger snapshot.
4. Record the currently deployed commit:

```bash
cd /opt/3lt-janeway
git rev-parse HEAD
```

Then update:

```bash
cd /opt/3lt-janeway
git fetch --all --prune
git checkout APPROVED_COMMIT_OR_TAG

docker compose --env-file .env.production \
  -f compose.production.yml build

docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py migrate --noinput

docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  sh -c "python src/manage.py build_assets && python src/manage.py collectstatic --noinput"

docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py shell -c \
  "from themes.threelt.configure_journal import configure; configure(apply=True, configure_production_domain=True)"

docker compose --env-file .env.production \
  -f compose.production.yml up -d

docker compose --env-file .env.production \
  -f compose.production.yml exec -T web \
  python src/manage.py check --deploy
```

Run the configuration dry run again and require zero changes:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py shell -c \
  "from themes.threelt.configure_journal import configure; configure(configure_production_domain=True)"
```

---

## 26. Rollback Procedure

Record the previous commit before each update. If the new application image fails but migrations remain compatible:

```bash
cd /opt/3lt-janeway
git checkout PREVIOUS_APPROVED_COMMIT
docker compose --env-file .env.production -f compose.production.yml build
docker compose --env-file .env.production -f compose.production.yml up -d
```

If a database migration changed data incompatibly, stop and restore the pre-deployment database dump in an approved maintenance window. Do not guess at reversing migrations on production.

If the entire clean-install cutover fails and the old server still exists:

1. Restore the previous DNS records.
2. Keep the new VPS isolated for diagnosis.
3. Do not delete either installation.
4. Wait for DNS propagation and confirm the old service is restored.

Never run this repository's `make uninstall` target on production. It removes Janeway containers and deletes database files.

---

## 27. Troubleshooting

### Site is unstyled

Check:

```bash
test -f /opt/3lt-janeway/data/collected-static/threelt/css/theme.css
curl -I https://www.3ltj.com/static/threelt/css/theme.css
sudo nginx -t
```

Rebuild and collect assets:

```bash
cd /opt/3lt-janeway
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  sh -c "python src/manage.py build_assets && python src/manage.py collectstatic --noinput"
sudo systemctl reload nginx
```

### Web container repeatedly restarts

```bash
docker compose --env-file .env.production -f compose.production.yml ps
docker compose --env-file .env.production -f compose.production.yml logs --tail=300 web
docker compose --env-file .env.production -f compose.production.yml logs --tail=300 postgres
```

Common causes include missing secrets, database authentication failure, unapplied migrations, an invalid settings file, and write-permission problems on persistent directories.

### `DisallowedHost`

Confirm:

```text
ALLOWED_HOSTS contains www.3ltj.com and 3ltj.com
Nginx forwards: proxy_set_header Host $host
DNS points to the correct VPS
```

### Generated links use HTTP

Confirm:

```text
Journal.is_secure is True
SECURE_PROXY_SSL_HEADER is configured
Nginx sends X-Forwarded-Proto
DEFAULT_HOST begins with https://
```

Run the configuration script with `configure_production_domain=True` and verify zero pending changes.

### Email does not arrive

Check:

```bash
docker compose --env-file .env.production -f compose.production.yml logs --tail=300 web
```

Then verify SMTP hostname, port, TLS/SSL mode, credentials, From address, SPF, DKIM, DMARC, and provider delivery logs.

### Nginx returns `502 Bad Gateway`

```bash
docker compose --env-file .env.production -f compose.production.yml ps
curl -I -H 'Host: www.3ltj.com' http://127.0.0.1:8000/
sudo tail -n 200 /var/log/nginx/error.log
```

### Configuration script says journal `3lt` does not exist

The clean installer used the wrong journal code. Inspect journals:

```bash
docker compose --env-file .env.production \
  -f compose.production.yml run --rm web \
  python src/manage.py shell -c \
  "from journal.models import Journal; print(list(Journal.objects.values_list('code', 'domain')))"
```

Do not delete or rename production records without a backup and a reviewed migration plan.

---

## 28. Configuration Persistence

Normal restarts and image rebuilds do not require the questionnaire configuration to be entered again when persistent storage is preserved.

| Item | Stored in | What happens on redeployment |
|---|---|---|
| Journal settings | PostgreSQL | Retained with database volume |
| Journal domain and HTTPS flag | PostgreSQL | Retained with database volume |
| 3LT templates and authored assets | Git/image | Rebuilt from approved source |
| Configuration script | Git/image | Available and safe to rerun |
| Articles and workflow records | PostgreSQL | Retained with database volume |
| Uploaded manuscript/galley files | `data/files` | Retained by bind mount |
| Covers and profile media | `data/media` | Retained by bind mount |
| Generated static files | `data/collected-static` | Recreated during deployment |
| Secrets | `.env.production` | Retained only on VPS/secret store |
| TLS certificates | `/etc/letsencrypt` | Managed by Certbot |

Configuration must be restored or rerun only when creating a new empty database, restoring a different backup, or intentionally changing approved settings.

---

## 29. Commands That Must Not Be Run Casually

The following operations can destroy or overwrite production data:

- Reinstalling the Hostinger VPS operating system
- Restoring a Hostinger VPS snapshot or backup
- `make uninstall`
- Deleting `data/postgres`
- Removing Docker volumes without a verified backup
- Restoring a PostgreSQL dump over the production database
- Running the demo seed script
- Running unreviewed migrations
- Changing DNS before the new installation is verified

Always identify the exact target, create a database and file backup, record the current Git commit, and obtain approval before a destructive production operation.

---

## 30. Official References

- [Janeway installation guide](https://janeway.readthedocs.io/en/latest/dev/installation.html)
- [Janeway journal settings](https://janeway.readthedocs.io/en/latest/manager/journal/)
- [Janeway theming and sub-themes](https://janeway.readthedocs.io/en/latest/dev/configuration.html#theme-structure)
- [Janeway robots and sitemaps](https://janeway.readthedocs.io/en/latest/dev/robotsandsitemaps.html)
- [Janeway ORCID sign-in](https://janeway.readthedocs.io/en/v1.4.2/orcid.html)
- [Django deployment checklist](https://docs.djangoproject.com/en/4.2/howto/deployment/checklist/)
- [Docker Engine on Ubuntu](https://docs.docker.com/engine/install/ubuntu/)
- [Docker Compose plugin](https://docs.docker.com/compose/install/linux/)
- [Hostinger Docker VPS template](https://www.hostinger.com/support/8306612-how-to-use-the-docker-vps-template-at-hostinger/)
- [Hostinger VPS firewall](https://www.hostinger.com/support/4805502-how-to-set-up-a-firewall-at-vps/)
- [Hostinger VPS backups and snapshots](https://www.hostinger.com/support/1583232-how-to-back-up-or-restore-a-vps-at-hostinger/)

---

## 31. Final Launch Checklist

- [ ] Existing site backed up and preserved
- [ ] Janeway source pinned to reviewed `v1.8.1` commit
- [ ] `src/themes/threelt/` tracked and included in production image
- [ ] Production settings and secrets installed
- [ ] PostgreSQL is private and persistent
- [ ] No pgAdmin or debug SMTP exposed
- [ ] Gunicorn serves Janeway instead of `runserver`
- [ ] Configuration script applied with production-domain switch
- [ ] Configuration dry run reports zero changes
- [ ] `Journal.domain` is `www.3ltj.com`
- [ ] `Journal.is_secure` is `True`
- [ ] Theme assets built and collected
- [ ] Nginx serves static assets
- [ ] Private `data/files` is not exposed by Nginx
- [ ] DNS resolves to the new VPS
- [ ] TLS and renewal verified
- [ ] Apex redirects to `www`
- [ ] SMTP and transactional messages tested
- [ ] Scheduled Janeway tasks installed and tested
- [ ] Robots and sitemaps generated
- [ ] PostgreSQL and file backups created and copied off-site
- [ ] Desktop and mobile public QA completed
- [ ] Submission and review workflow tested
- [ ] No demo identities, placeholder metadata, or unsupported claims visible
- [ ] Final client launch approval recorded
