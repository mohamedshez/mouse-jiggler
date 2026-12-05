import logging
import sys

from mouse_jiggler.activity import JigglerService
from mouse_jiggler.config import AppConfig
from mouse_jiggler.preferences import PreferenceStore
from mouse_jiggler.ui import MouseJigglerApp


def configure_logging(config: AppConfig) -> None:
    """Configure application logging."""
    logging.basicConfig(level=config.log_level, format=config.log_format)


def main() -> None:
    """Run the application."""
    config = AppConfig()
    configure_logging(config)

    if "--self-test" in sys.argv:
        # Used by the release build to exercise the packaged app end to end.
        from mouse_jiggler.selftest import main as run_self_test

        sys.exit(run_self_test(sys.argv))

    service = JigglerService(config)
    preference_store = PreferenceStore()
    app = MouseJigglerApp(config, service, preference_store)
    app.run()


if __name__ == "__main__":
    main()
