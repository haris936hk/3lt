import os
import shutil

try:
    from django.conf import settings
except ModuleNotFoundError:  # Allows asset-only builds outside the container.
    settings = None


def _base_dir():
    if settings is not None and settings.configured:
        return settings.BASE_DIR
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def build():
    """Copy the sub-theme's authored assets into Janeway's static tree."""
    base_dir = _base_dir()
    source = os.path.join(base_dir, "themes", "threelt", "assets")
    destination = os.path.join(base_dir, "static", "threelt")
    os.makedirs(destination, exist_ok=True)
    shutil.copytree(source, destination, dirs_exist_ok=True)
