from __future__ import annotations

import logging
import signal

from assistant_gui import AssistantController
from gui import AssistantGUI
from listener import load_config


def configure_logging(config: dict) -> None:
    logging.basicConfig(
        filename=config.get("log_file", "assistant.log"),
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        encoding="utf-8",
    )


def main() -> None:
    config = load_config()
    configure_logging(config)
    controller = AssistantController(config)

    signal.signal(signal.SIGINT, lambda *_: controller.stop())
    signal.signal(signal.SIGTERM, lambda *_: controller.stop())

    gui = AssistantGUI(controller)
    gui.run()


if __name__ == "__main__":
    main()
