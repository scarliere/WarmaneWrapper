import argparse
import asyncio

from warmane import WarmaneClient, CacheMiss, RateLimited, WarmaneError


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--realm", default="Icecrown")
    args = parser.parse_args()
    async with WarmaneClient() as client:
        try:
            player = await client.get_character(args.name, args.realm)
        except CacheMiss:
            print("No provider snapshot available")
        except RateLimited:
            print("Provider or queue busy. Stop here.")
        except WarmaneError as error:
            print(type(error).__name__)
        else:
            print(player.level)


if __name__ == "__main__":
    asyncio.run(main())
