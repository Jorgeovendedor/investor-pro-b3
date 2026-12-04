from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from analysis.combined import avaliar_ativo_combinado, gerar_ranking_combinado
from analysis.exporter import exportar_analises_csv
from core import database as db_mod
from portfolio.summary import exportar_resumo_carteira_csv


def garantir_tabela_historico(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS historico_avaliacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            registrado_em TEXT NOT NULL,
            preco_atual REAL,
            numero_graham REAL,
            margem_seguranca REAL,
            preco_teto_barsi REAL,
            dy_projetado REAL,
            score_combinado REAL,
            classificacao TEXT
        )
        """
    )
    conn.commit()


def registrar_avaliacao_historico(
    conn: sqlite3.Connection,
    ticker: str,
    dy_alvo: float = 0.06,
    registrado_em: str | None = None,
) -> int:
    garantir_tabela_historico(conn)
    tk = ticker.strip().upper()
    av = avaliar_ativo_combinado(conn, tk, dy_alvo=dy_alvo)
    timestamp = registrado_em or datetime.now(timezone.utc).isoformat()

    cur = conn.execute(
        """
        INSERT INTO historico_avaliacoes (
            ticker, registrado_em, preco_atual, numero_graham,
            margem_seguranca, preco_teto_barsi, dy_projetado,
            score_combinado, classificacao
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            tk,
            timestamp,
            av.preco_atual,
            av.numero_graham,
            av.margem_seguranca,
            av.preco_teto_barsi,
            av.dy_projetado,
            av.score_combinado,
            av.classificacao,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def listar_historico_avaliacoes(
    conn: sqlite3.Connection,
    ticker: str | None = None,
) -> list[dict]:
    garantir_tabela_historico(conn)
    if ticker and ticker.strip():
        rows = conn.execute(
            """
            SELECT * FROM historico_avaliacoes
            WHERE UPPER(ticker) = ?
            ORDER BY id DESC
            """,
            (ticker.strip().upper(),),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM historico_avaliacoes ORDER BY id DESC"
        ).fetchall()

    return [dict(r) if hasattr(r, "keys") else {} for r in rows]


def _listar_tickers_base(conn: sqlite3.Connection) -> list[str]:
    if hasattr(db_mod, "listar_ativos"):
        rows = db_mod.listar_ativos(conn)
        tickers = []
        for r in rows:
            item = dict(r) if hasattr(r, "keys") else r
            tk = str(item.get("ticker", "")).strip().upper()
            if tk:
                tickers.append(tk)
        return sorted(set(tickers))

    cur = conn.execute("SELECT ticker FROM ativos ORDER BY ticker ASC")
    return [str(r[0]).strip().upper() for r in cur.fetchall() if r[0]]


def recalcular_lote_e_registrar(
    conn: sqlite3.Connection,
    dy_alvo: float = 0.06,
    tickers: list[str] | None = None,
) -> dict[str, int]:
    alvos = (
        [t.strip().upper() for t in tickers if t.strip()]
        if tickers is not None
        else _listar_tickers_base(conn)
    )
    processados = 0
    erros = 0

    for tk in alvos:
        try:
            registrar_avaliacao_historico(conn, tk, dy_alvo=dy_alvo)
            processados += 1
        except Exception:
            erros += 1

    return {"processados": processados, "erros": erros}


def sincronizar_relatorios_csv(
    conn: sqlite3.Connection,
    pasta_saida: str | Path,
    dy_alvo: float = 0.06,
) -> dict[str, Path]:
    destino_dir = Path(pasta_saida)
    destino_dir.mkdir(parents=True, exist_ok=True)

    analises_path = destino_dir / "analises_consolidadas.csv"
    carteira_path = destino_dir / "resumo_carteira.csv"

    exportar_analises_csv(conn, analises_path, dy_alvo=dy_alvo)
    exportar_resumo_carteira_csv(conn, carteira_path, dy_alvo=dy_alvo)

    # Garante que o ranking também esteja atualizado no banco
    gerar_ranking_combinado(conn, dy_alvo=dy_alvo)

    return {
        "analises_csv": analises_path,
        "carteira_csv": carteira_path,
    }