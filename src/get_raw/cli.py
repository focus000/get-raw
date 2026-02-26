import argparse
import sys

from get_raw.core import process_url


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="get-raw",
        description="Download raw media from URLs",
    )
    parser.add_argument("url", help="URL to download media from")
    args = parser.parse_args()

    try:
        process_url(args.url)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
