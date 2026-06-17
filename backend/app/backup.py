"""Backup automatico do banco SQLite.

Usa a API oficial de backup do sqlite3 (consistente mesmo com o banco em uso,
ao contrario de um simples copiar-e-colar do arquivo). Roda em background a
cada N segundos e mantem apenas os ultimos arquivos.
"""
from __future__ import annotations

import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path

from .config import BACKUP_DIR, BACKUP_INTERVAL_SECONDS, BACKUP_KEEP, DB_PATH


def make_backup() -> Path | None:
    """Gera um backup consistente do banco. Retorna o caminho gerado."""
    if not DB_PATH.exists():
        return None

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = BACKUP_DIR / f"cantinacamp_{stamp}.db"

    src = sqlite3.connect(DB_PATH.as_posix())
    try:
        dst = sqlite3.connect(dest.as_posix())
        try:
            src.backup(dst)  # backup online consistente
        finally:
            dst.close()
    finally:
        src.close()

    _prune_old_backups()
    return dest


def _prune_old_backups() -> None:
    backups = sorted(BACKUP_DIR.glob("cantinacamp_*.db"))
    excess = len(backups) - BACKUP_KEEP
    for old in backups[: max(0, excess)]:
        try:
            old.unlink()
        except OSError:
            pass


class BackupScheduler:
    """Thread daemon que faz backup periodico."""

    def __init__(self, interval: int = BACKUP_INTERVAL_SECONDS):
        self.interval = interval
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self.interval <= 0 or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="backup", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        # Backup inicial assim que sobe (cobre quedas logo no comeco do dia).
        try:
            make_backup()
        except Exception:  # noqa: BLE001 - backup nunca derruba a aplicacao
            pass
        while not self._stop.wait(self.interval):
            try:
                make_backup()
            except Exception:  # noqa: BLE001
                pass

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
