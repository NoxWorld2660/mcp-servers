import asyncio
import sys

from .server import serve


def main() -> None:
    # Set the event loop policy for Windows if needed
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        # Gracefully exit on Ctrl+C
        pass

if __name__ == "__main__":
    main()
