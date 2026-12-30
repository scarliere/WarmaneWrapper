import argparse
import asyncio

from warmane import WarmaneClient


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--realm", default="Icecrown")
    args = parser.parse_args()
    async with WarmaneClient() as client:
        player = await client.get_character(args.name, args.realm)
        print(player.name, player.gearscore, player.guild)


if __name__ == "__main__":
    asyncio.run(main())
