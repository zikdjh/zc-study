"""Queue, inspect, or process the derived resource vector index."""

from __future__ import annotations

import argparse
import json
from typing import Any


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage the Local resource vector index")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("status", help="Show Zvec availability and job counts")
    subcommands.add_parser("rebuild", help="Queue every active SQLite resource for reindexing")
    process = subcommands.add_parser("process", help="Process pending and failed index jobs")
    process.add_argument("--limit", type=int, default=50)
    return parser


def _run(command: str, limit: int) -> dict[str, Any]:
    from app.main import resource_service

    if command == "status":
        return resource_service.index_status()
    if command == "rebuild":
        return resource_service.queue_index_rebuild()
    if command == "process":
        return resource_service.process_index_jobs(max(1, min(limit, 500)))
    raise ValueError(f"unsupported command: {command}")


def main() -> None:
    arguments = _parser().parse_args()
    print(json.dumps(_run(arguments.command, getattr(arguments, "limit", 50)), ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
