from __future__ import annotations
import asyncio
import os
from dotenv import load_dotenv

from .bot import main as bot_main


if __name__ == "__main__":
    load_dotenv()
    asyncio.run(bot_main())
