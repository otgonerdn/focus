from django.conf import settings
from django.test.runner import DiscoverRunner


class ExtrasRunner(DiscoverRunner):
    """The whole test suite runs with the optional features on; tests of the "core only" mode switch them off with override_settings."""

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        settings.FOCUS_EXTRAS = True
