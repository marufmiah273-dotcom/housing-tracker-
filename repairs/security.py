"""Small deployment-setting validators shared by settings and tests."""
from django.core.exceptions import ImproperlyConfigured


def validate_production_secret_key(secret_key, debug):
    """Reject missing, placeholder, or obviously weak production secrets."""
    if debug:
        return
    value = (secret_key or '').strip()
    placeholders = {
        '', 'changeme', 'change-me', 'secret', 'your-secret-key',
        'dev-only-change-this-secret-key', 'django-insecure',
    }
    if value.lower() in placeholders or value.lower().startswith('django-insecure-'):
        raise ImproperlyConfigured('Set a unique DJANGO_SECRET_KEY for production.')
    if len(value) < 50 or len(set(value)) < 20:
        raise ImproperlyConfigured(
            'DJANGO_SECRET_KEY must be at least 50 characters and contain sufficient variation.'
        )


def validate_production_hosts(hosts, debug):
    if debug:
        return
    if not hosts or '*' in hosts:
        raise ImproperlyConfigured(
            'Set DJANGO_ALLOWED_HOSTS to explicit production hostnames; wildcard hosts are not allowed.'
        )
