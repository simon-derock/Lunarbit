from __future__ import annotations

import pytest

from lunarbit.repository_hygiene import (
    RepositoryHygieneError,
    assert_repository_hygiene,
    prohibited_tracked_paths,
)


def test_repository_hygiene_allows_only_reviewed_data_entrypoints() -> None:
    assert (
        prohibited_tracked_paths(
            (
                "README.md",
                "MEMORY.md",
                ".env.example",
                "data/public/README.md",
                "data/evals/README.md",
            )
        )
        == ()
    )


def test_repository_hygiene_rejects_private_artifacts_and_configuration() -> None:
    prohibited = prohibited_tracked_paths(
        (
            "data/processed/order-1.json",
            "private/receipt.pdf",
            "mail/order.eml",
            "archive/mailbox.mbox",
            "exports/takeout.zip",
            ".env.production",
        )
    )

    assert prohibited == (
        ".env.production",
        "archive/mailbox.mbox",
        "data/processed/order-1.json",
        "exports/takeout.zip",
        "mail/order.eml",
        "private/receipt.pdf",
    )
    with pytest.raises(RepositoryHygieneError, match="6 prohibited"):
        assert_repository_hygiene(prohibited)


def test_repository_hygiene_rejects_conversation_and_checkpoint_databases() -> None:
    prohibited = prohibited_tracked_paths(
        (
            ".lunarbit/conversations.sqlite3",
            "var/conversations.langgraph.sqlite3",
            "local/cache.db",
            "local/session.sqlite",
            "local/session.sqlite3-wal",
        )
    )

    assert prohibited == (
        ".lunarbit/conversations.sqlite3",
        "local/cache.db",
        "local/session.sqlite",
        "local/session.sqlite3-wal",
        "var/conversations.langgraph.sqlite3",
    )


def test_repository_hygiene_rejects_private_graph_exports() -> None:
    prohibited = prohibited_tracked_paths(
        (
            "database/data/nodes.json",
            "database/SCHEMA_AND_RESTORE.md",
            "recover/aura_export/edges.json",
            "docs/database.md",
            "src/lunarbit/graph.py",
        )
    )

    assert prohibited == (
        "database/SCHEMA_AND_RESTORE.md",
        "database/data/nodes.json",
        "recover/aura_export/edges.json",
    )


def test_repository_hygiene_rejects_the_generated_public_site_export() -> None:
    """The static site's data is regenerated from the graph for each deploy, never committed."""
    prohibited = prohibited_tracked_paths(
        (
            "frontend/public/data/snapshot.json",
            "frontend/public/data/merchant/abcdefghijab.json",
            "frontend/public/favicon.svg",
            "frontend/public/_headers",
        )
    )

    assert prohibited == (
        "frontend/public/data/merchant/abcdefghijab.json",
        "frontend/public/data/snapshot.json",
    )
