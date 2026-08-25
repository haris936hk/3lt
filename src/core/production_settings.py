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
