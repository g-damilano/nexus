import asyncio
from pathlib import Path

from nexus.database.db_handler import DBHandler, DBMapper


def test_db_handler_write_and_read(tmp_path: Path):
    asyncio.run(_run_db_handler_write_and_read(tmp_path))


async def _run_db_handler_write_and_read(tmp_path: Path):
    db_path = tmp_path / "nexus.db"
    handler = DBHandler(db_path)
    mapper = DBMapper()

    await handler.write(mapper.map_transaction_attempt({"transaction_id": "tx1", "latency_ms": 17}))
    await handler.batch_write(
        [
            mapper.map_metrics({"transaction_id": "tx1", "status": "success"}),
            mapper.map_connection_event({"endpoint": "endpoint-a", "latency_ms": 45}),
        ]
    )

    rows = await handler.read(limit=3)
    kinds = {row["kind"] for row in rows}
    assert {"transaction_attempt", "transaction_result", "connection_event"}.issubset(kinds)
