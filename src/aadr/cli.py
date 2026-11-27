import argparse


def main():
    parser = argparse.ArgumentParser()
    subcommands = parser.add_subparsers(dest="command", required=True)

    subcommands.add_parser("init", help="Initialize the infrastructure for AADR inside the project.")
    args = parser.parse_args()

    if args.command == "init":
        print("Initializing aadr project...")
