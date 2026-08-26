"""Queue, inspect, or process the learning-only vector index."""

from __future__ import annotations

import argparse
import json
from typing import Any


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage the Local learning vector index")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("status", help="Show learning Zvec availability and job counts")
    subcommands.add_parser("rebuild", help="Queue all profile-linked learning resources")
    process = subcommands.add_parser("process", help="Process pending learning index jobs")
    process.add_argument("--limit", type=int, default=50)
    return parser


def _run(command: str, limit: int) -> dict[str, Any]:
    from app.main import learning_resource_index_service

    if command == "status":
        return learning_resource_index_service.status()
    if command == "rebuild":
        return learning_resource_index_service.rebuild()
    if command == "process":
        return learning_resource_index_service.process(max(1, min(limit, 500)))
    raise ValueError(f"unsupported command: {command}")


def main() -> None:
    arguments = _parser().parse_args()
    result = _run(arguments.command, getattr(arguments, "limit", 50))
    print(json.dumps(result, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
