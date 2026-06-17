"""Configuracoes centrais do CantinaCamp.

Tudo aqui pode ser sobrescrito por variaveis de ambiente, para o `.bat`
poder ajustar caminhos sem editar codigo.
"""
from __future__ import annotations

import os
from pathlib import Path

# Raiz do backend (.../backend)
BASE_DIR = Path(__file__).resolve().parent.parent

# Pasta de dados (banco + backups). Fica fora de `app/` para nao se misturar
# com o codigo e facilitar backup/copia pelo usuario.
DATA_DIR = Path(os.environ.get("CANTINA_DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = Path(os.environ.get("CANTINA_DB_PATH", DATA_DIR / "cantinacamp.db"))
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

BACKUP_DIR = Path(os.environ.get("CANTINA_BACKUP_DIR", DATA_DIR / "backups"))
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

# Intervalo (em segundos) do backup automatico em background. 0 desliga.
BACKUP_INTERVAL_SECONDS = int(os.environ.get("CANTINA_BACKUP_INTERVAL", "900"))  # 15 min
# Quantos arquivos de backup manter (os mais antigos sao apagados).
BACKUP_KEEP = int(os.environ.get("CANTINA_BACKUP_KEEP", "48"))

# Origens permitidas no CORS. Em rede local liberamos tudo por padrao
# (sem internet, ambiente confiavel). Pode ser restringido por env.
CORS_ORIGINS = os.environ.get("CANTINA_CORS_ORIGINS", "*").split(",")

# Cria dados de exemplo (seed) na primeira execucao se o banco estiver vazio.
SEED_ON_EMPTY = os.environ.get("CANTINA_SEED", "0") == "1"
