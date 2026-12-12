"""Read the production graph's size once a day.

The heartbeat keeps an Aura Free instance from pausing after days without use, and fails loudly
when the graph is unreachable or smaller than restored; GitHub emails the owner about a failing
scheduled run. It reads two counts in a read session and prints no connection details.

    uv run python scripts/graph_heartbeat.py --min-nodes 54094 --min-relationships 86172
"""

from __future__ import annotations

import argparse
import os
import sys

from neo4j import READ_ACCESS, GraphDatabase


def assess(nodes: int, relationships: int, *, min_nodes: int, min_relationships: int) -> list[str]:
    """What is wrong with a graph of this size; an empty list means healthy."""
    findings = []
    if nodes < min_nodes:
        findings.append(f"the graph holds {nodes} nodes, fewer than {min_nodes}")
    if relationships < min_relationships:
        findings.append(
            f"the graph holds {relationships} relationships, fewer than {min_relationships}"
        )
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--min-nodes", type=int, required=True)
    parser.add_argument("--min-relationships", type=int, required=True)
    args = parser.parse_args()
    auth = (os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"])
    with (
        GraphDatabase.driver(os.environ["NEO4J_URI"], auth=auth) as driver,
        driver.session(
            database=os.environ.get("NEO4J_DATABASE", "neo4j"), default_access_mode=READ_ACCESS
        ) as session,
    ):
        nodes = session.run("MATCH (node:LunarbitNode) RETURN count(node) AS c").single(strict=True)
        relationships = session.run("MATCH ()-[r]->() RETURN count(r) AS c").single(strict=True)
    node_count, relationship_count = int(nodes["c"]), int(relationships["c"])
    print(f"graph: {node_count} nodes, {relationship_count} relationships")
    findings = assess(
        node_count,
        relationship_count,
        min_nodes=args.min_nodes,
        min_relationships=args.min_relationships,
    )
    for finding in findings:
        print(f"FAIL: {finding}", file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
