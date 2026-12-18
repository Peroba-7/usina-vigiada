"""Fila store-and-forward em SQLite.

Se o 4G cair, as leituras ficam guardadas no gateway e são enviadas em ordem
quando a conexão voltar. Limite de tamanho evita encher o eMMC.
"""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path


class OfflineBuffer:
    def __init__(self, path: str | Path = ":memory:", max_items: int = 100_000) -> None:
        self._lock = threading.Lock()
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS outbox ("
            " id INTEGER PRIMARY KEY AUTOINCREMENT,"
            " topic TEXT NOT NULL,"
            " payload TEXT NOT NULL)"
        )
        self._db.commit()
        self.max_items = max_items

    def push(self, topic: str, payload: str) -> None:
        with self._lock:
            self._db.execute("INSERT INTO outbox (topic, payload) VALUES (?, ?)", (topic, payload))
            # Descarta as mais antigas se passar do limite
            self._db.execute(
                "DELETE FROM outbox WHERE id <= (SELECT MAX(id) FROM outbox) - ?",
                (self.max_items,),
            )
            self._db.commit()

    def peek(self, limit: int = 100) -> list[tuple[int, str, str]]:
        with self._lock:
            cur = self._db.execute(
                "SELECT id, topic, payload FROM outbox ORDER BY id LIMIT ?", (limit,)
            )
            return cur.fetchall()

    def ack(self, ids: list[int]) -> None:
        if not ids:
            return
        with self._lock:
            self._db.executemany("DELETE FROM outbox WHERE id = ?", [(i,) for i in ids])
            self._db.commit()

    def __len__(self) -> int:
        with self._lock:
            return self._db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0]
