import argparse
import asyncio

from warmane import WarmaneClient


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--realm", default="Icecrown")
    args = parser.parse_args()
    async with WarmaneClient() as client:
        for item in await client.get_equipment(args.name, args.realm, include_stats=True):
            print(item.item_name or item.item_id)
            if item.enchant_id:
                print("  Enchant", item.enchant_name or item.enchant_id, item.enchant_stats or "")
            for code, name, bonus in zip(item.gem_ids, item.gem_names, item.gem_stats or ()):
                if code:
                    print("  Gem", name or code, bonus or "")


if __name__ == "__main__":
    asyncio.run(main())
