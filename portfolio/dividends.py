from __future__ import annotations

import sqlite3


def garantir_tabela_dividendos_recebidos(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS dividendos_recebidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            data_pagamento TEXT NOT NULL,
            valor_liquido REAL NOT NULL,
            tipo TEXT DEFAULT 'Dividendo',
            observacao TEXT
        )
        """
    )
    conn.commit()


def registrar_dividendo_recebido(
    conn: sqlite3.Connection,
    ticker: str,
    data_pagamento: str,
    valor_liquido: float,
    tipo: str = "Dividendo",
    observacao: str | None = None,
) -> int:
    garantir_tabela_dividendos_recebidos(conn)
    tk = ticker.strip().upper()
    if not tk:
        raise ValueError("Ticker é obrigatório.")
    if not data_pagamento or not data_pagamento.strip():
        raise ValueError("Data de pagamento é obrigatória.")
    valor = float(valor_liquido)
    if valor <= 0:
        raise ValueError("Valor líquido deve ser maior que zero.")

    cur = conn.execute(
        """
        INSERT INTO dividendos_recebidos (
            ticker, data_pagamento, valor_liquido, tipo, observacao
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (tk, data_pagamento.strip(), round(valor, 4), tipo.strip() or "Dividendo", observacao),
    )
    conn.commit()
    return int(cur.lastrowid)


def listar_dividendos_recebidos(
    conn: sqlite3.Connection,
    ticker: str | None = None,
) -> list[dict]:
    garantir_tabela_dividendos_recebidos(conn)
    if ticker and ticker.strip():
        rows = conn.execute(
            """
            SELECT * FROM dividendos_recebidos
            WHERE UPPER(ticker) = ?
            ORDER BY data_pagamento DESC, id DESC
            """,
            (ticker.strip().upper(),),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM dividendos_recebidos ORDER BY data_pagamento DESC, id DESC"
        ).fetchall()

    return [dict(r) if hasattr(r, "keys") else {} for r in rows]


def total_dividendos_por_ticker(conn: sqlite3.Connection) -> dict[str, float]:
    garantir_tabela_dividendos_recebidos(conn)
    rows = conn.execute(
        """
        SELECT UPPER(ticker) AS tk, COALESCE(SUM(valor_liquido), 0.0) AS total
        FROM dividendos_recebidos
        GROUP BY UPPER(ticker)
        ORDER BY tk ASC
        """
    ).fetchall()
    return {str(r[0]): round(float(r[1]), 2) for r in rows}