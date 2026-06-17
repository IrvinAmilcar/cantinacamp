"""Configuracao do banco SQLite com seguranca de concorrencia.

Pontos criticos para o cenario "2 quiosques na mesma rede":

* WAL (Write-Ahead Logging): permite leituras concorrentes enquanto ha uma
  escrita, e e mais resistente a corrupcao em quedas de energia.
* foreign_keys=ON: o SQLite NAO valida FKs por padrao; precisamos ligar.
* busy_timeout: se outro processo/quiosque esta escrevendo, espera ate Xms
  em vez de falhar na hora.
* BEGIN IMMEDIATE: adquire o lock de escrita LOGO no inicio da transacao.
  Isso serializa as escritas e elimina a corrida "ler saldo -> decidir ->
  gravar" entre dois caixas. E o que garante que o saldo nunca fica negativo
  mesmo com dois operadores ao mesmo tempo.
"""
from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import DATABASE_URL


class Base(DeclarativeBase):
    pass


engine = create_engine(
    DATABASE_URL,
    # SQLite + acesso por multiplas threads (FastAPI roda handlers em threads).
    connect_args={"check_same_thread": False},
    future=True,
)


@event.listens_for(engine, "connect")
def _on_connect(dbapi_connection, connection_record):  # noqa: ANN001
    # Desliga o gerenciamento de transacao "magico" do driver pysqlite para
    # podermos controlar o BEGIN manualmente (necessario p/ BEGIN IMMEDIATE).
    dbapi_connection.isolation_level = None

    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA busy_timeout=5000")  # 5s aguardando lock de outro caixa
    cursor.execute("PRAGMA synchronous=NORMAL")  # bom equilibrio durabilidade/velocidade no WAL
    cursor.close()


@event.listens_for(engine, "begin")
def _on_begin(conn):  # noqa: ANN001
    # Toda transacao adquire o lock de escrita imediatamente. Para a carga de
    # uma cantina (poucas operacoes por minuto) o custo e irrelevante e a
    # correcao fica garantida.
    conn.exec_driver_sql("BEGIN IMMEDIATE")


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


def get_db():
    """Dependency do FastAPI: uma sessao por requisicao."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
