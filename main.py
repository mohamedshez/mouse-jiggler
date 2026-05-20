import logging
import multiprocessing
from mouse_jiggler.activity import JigglerService
from mouse_jiggler.config import AppConfig
from mouse_jiggler.preferences import PreferenceStore
from mouse_jiggler.ui import MouseJigglerApp


def configure_logging(config: AppConfig) -> None:
    """Configure application logging."""
    logging.basicConfig(level=config.log_level, format=config.log_format)


def main() -> None:
    """Run the application."""
    multiprocessing.freeze_support()
    config = AppConfig()
    configure_logging(config)
    service = JigglerService(config)
    preference_store = PreferenceStore()
    app = MouseJigglerApp(config, service, preference_store)
    app.run()

if __name__ == "__main__":
    main()
