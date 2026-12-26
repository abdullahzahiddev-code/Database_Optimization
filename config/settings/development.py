"""Development settings with Django Debug Toolbar enabled."""
from .base import *  # noqa: F401, F403

DEBUG = True

if "debug_toolbar" not in INSTALLED_APPS:  # noqa: F405
    INSTALLED_APPS.append("debug_toolbar")  # noqa: F405

if "debug_toolbar.middleware.DebugToolbarMiddleware" not in MIDDLEWARE:  # noqa: F405
    # Place after SecurityMiddleware / WhiteNoise / GZip as recommended
    MIDDLEWARE.insert(2, "debug_toolbar.middleware.DebugToolbarMiddleware")  # noqa: F405

INTERNAL_IPS = [
    "127.0.0.1",
    "localhost",
]

DEBUG_TOOLBAR_CONFIG = {
    "RESULTS_CACHE_SIZE": 50,
    "SQL_WARNING_THRESHOLD": 100,  # ms
}
