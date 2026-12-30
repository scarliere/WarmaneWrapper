import argparse
import asyncio

from warmane import WarmaneClient


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--realm", default="Icecrown")
    args = parser.parse_args()
    async with WarmaneClient() as client:
        progress = await client.get_progression(args.name, args.realm)
        print("Available", progress.available, "Complete", progress.complete, progress.issues)
        for award in progress.achievements:
            print(award.title, award.earned, award.earned_date)


if __name__ == "__main__":
    asyncio.run(main())
