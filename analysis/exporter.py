from __future__ import annotations

import csv
from pathlib import Path
import sqlite3

from analysis.service import executar_analise_ativo
from core import database as db_mod


def _listar_tickers_cadastrados(conn: sqlite3.Connection) -> list[str]:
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


def exportar_analises_csv(
    conn: sqlite3.Connection,
    caminho_csv: str | Path,
    dy_alvo: float = 0.06,
    tickers: list[str] | None = None,
) -> Path:
    destino = Path(caminho_csv)
    destino.parent.mkdir(parents=True, exist_ok=True)

    alvos = (
        [t.strip().upper() for t in tickers if t.strip()]
        if tickers is not None
        else _listar_tickers_cadastrados(conn)
    )

    colunas = [
        "ticker",
        "preco_atual",
        "numero_graham",
        "margem_seguranca",
        "preco_teto_barsi",
        "dy_projetado",
        "status",
    ]

    with destino.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=colunas)
        writer.writeheader()
        for tk in alvos:
            try:
                analise = executar_analise_ativo(conn, tk, dy_alvo=dy_alvo)
                writer.writerow(
                    {
                        "ticker": tk,
                        "preco_atual": "" if analise.preco_atual is None else analise.preco_atual,
                        "numero_graham": "" if analise.graham.numero_graham is None else analise.graham.numero_graham,
                        "margem_seguranca": "" if analise.graham.margem_seguranca is None else analise.graham.margem_seguranca,
                        "preco_teto_barsi": "" if analise.barsi.preco_teto is None else analise.barsi.preco_teto,
                        "dy_projetado": "" if analise.barsi.dy_projetado is None else analise.barsi.dy_projetado,
                        "status": "OK",
                    }
                )
            except Exception as exc:
                writer.writerow(
                    {
                        "ticker": tk,
                        "preco_atual": "",
                        "numero_graham": "",
                        "margem_seguranca": "",
                        "preco_teto_barsi": "",
                        "dy_projetado": "",
                        "status": f"N/D: {exc}",
                    }
                )

    return destino