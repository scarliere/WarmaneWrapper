import argparse
import asyncio

from warmane import WarmaneClient, WarmaneError


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", nargs="+")
    parser.add_argument("--realm", default="Icecrown")
    args = parser.parse_args()
    async with WarmaneClient() as client:
        results = await client.get_characters(args.name, args.realm)
        for name, result in results.items():
            print(name, type(result).__name__ if isinstance(result, WarmaneError) else result.gearscore)


if __name__ == "__main__":
    asyncio.run(main())
