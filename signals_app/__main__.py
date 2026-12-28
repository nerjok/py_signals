import argparse
import os

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(prog="signals-app", description="Run the Stock Signals web app")
    parser.add_argument("--host", default=os.getenv("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")))
    parser.add_argument("--reload", action="store_true", help="auto-reload on code changes (development)")
    args = parser.parse_args()
    uvicorn.run("signals_app.main:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
