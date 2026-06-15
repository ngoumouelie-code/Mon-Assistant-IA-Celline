from __future__ import annotations

import asyncio

from assistant import CellineAssistant
from listener import Listener


def main() -> None:
    config = Listener.load_config()
    assistant = CellineAssistant(config)
    asyncio.run(assistant.run())


if __name__ == "__main__":
    main()
