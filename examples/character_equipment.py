import argparse
import asyncio

from warmane import WarmaneClient


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--realm", default="Icecrown")
    args = parser.parse_args()
    async with WarmaneClient() as client:
        for item in await client.get_equipment(args.name, args.realm):
            print(item.index, item.item_id, item.gem_ids)


if __name__ == "__main__":
    asyncio.run(main())
