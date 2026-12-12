"""Open the long-lived Neo4j drivers the API's readers hold.

Aura and the networks in between drop connections that sit idle. A driver that reuses one fails
the next query ("Failed to read from defunct connection", "Unable to retrieve routing
information") and the API answers 503 after every quiet spell. Service drivers therefore test
any connection idle for longer than LIVENESS_CHECK_SECONDS before using it, and retire every
connection after MAX_CONNECTION_LIFETIME_SECONDS, well inside common idle timeouts.
"""

from __future__ import annotations

from neo4j import Driver, GraphDatabase

LIVENESS_CHECK_SECONDS = 30.0
MAX_CONNECTION_LIFETIME_SECONDS = 300.0


def open_service_driver(uri: str, auth: tuple[str, str] | None) -> Driver:
    """A verified driver that survives idle connection drops."""
    driver = GraphDatabase.driver(
        uri,
        auth=auth,
        liveness_check_timeout=LIVENESS_CHECK_SECONDS,
        max_connection_lifetime=MAX_CONNECTION_LIFETIME_SECONDS,
    )
    driver.verify_connectivity()
    return driver
