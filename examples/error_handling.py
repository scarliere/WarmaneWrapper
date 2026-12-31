import argparse
import asyncio

from warmane import ErrorCode, InvalidInput, RateLimited, WarmaneClient, WarmaneError


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--realm", default="Icecrown")
    args = parser.parse_args()
    async with WarmaneClient() as client:
        try:
            player = await client.get_character(args.name, args.realm)
        except RateLimited as error:
            print(error)
        except (InvalidInput, WarmaneError) as error:
            print(error.code, ErrorCode[error.code].value)
        else:
            print(player.level)


if __name__ == "__main__":
    asyncio.run(main())
