"""Read only previously tracked snapshots in the local database."""
import argparse

from warmane import Warmane

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("guild")
    parser.add_argument("--realm", default="Icecrown")
    args = parser.parse_args()
    with Warmane() as client:
        for member in client.guild(args.guild, args.realm)["members"]:
            print(member["character"]["name"], member["observedAt"], member["earned"])
