import asyncio
import logging

logger = logging.getLogger("zeno.worker")
TICK_SECONDS = 60


async def run_once() -> None:
    """One scheduler tick. Producers (reminders, nudges, close-day) are added in F6."""


async def main() -> None:
    while True:
        await run_once()
        await asyncio.sleep(TICK_SECONDS)


if __name__ == "__main__":
    asyncio.run(main())
