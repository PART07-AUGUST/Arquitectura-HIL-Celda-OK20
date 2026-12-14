import asyncio
import logging

from dotenv import load_dotenv

from src.bridge_config import BridgeConfig
from src.bridge_runner import BridgeRunner


def main() -> None:
    load_dotenv()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    config = BridgeConfig.from_env()
    runner = BridgeRunner(config=config)
    asyncio.run(runner.run_forever())


if __name__ == "__main__":
    main()
