import argparse
import asyncio

from warmane import WarmaneClient


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--realm", default="Icecrown")
    args = parser.parse_args()
    async with WarmaneClient() as client:
        builds = await client.get_talents(args.name, args.realm)
        for key, build in builds.items():
            print(key, build.name, build.points, build.ranks)


if __name__ == "__main__":
    asyncio.run(main())
