import asyncio
import json
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.api.v1.endpoints.system import get_system_boot_status

async def test_boot():
    status = await get_system_boot_status()
    with open("boot_status.log", "w", encoding="utf-8") as f:
        json.dump(status, f, indent=2)

if __name__ == "__main__":
    asyncio.run(test_boot())
