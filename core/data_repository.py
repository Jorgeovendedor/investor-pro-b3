from datetime import datetime, timezone
import math
import sqlite3
from core.database import registrar_atualizacao


def _agora_utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sanitizar_numero(valor: float | int | None) -> float | None:
    """Mantém None para dados ausentes ou NaN/Inf; nunca converte ausência em zero."""
    if valor is None:
        return None
    numero = float(valor)
    if math.isnan(numero) or math.isinf(numero):
        return None
    return numero


def _validar_rastreabilidade(fonte: str, referencia: str) -> None:
    if not fonte or not fonte.strip():
        raise ValueError("A fonte do dado é obrigatória para rastreabilidade.")
    if not referencia or not referencia.strip():
        raise ValueError("A data ou período de referência é obrigatório.")


def _obter_ativo_id(conn: sqlite3.Connection, ticker: str) -> int:
    ticker_clean = ticker.strip().upper()
    row = conn.execute(
        "SELECT id FROM ativos WHERE ticker = ?", (ticker_clean,)
    ).fetchone()
    if row is None:
        raise ValueError(f"Ativo '{ticker_clean}' não encontrado no cadastro mestre.")
    return int(row["id"])


def registrar_cotacao(
    conn: sqlite3.Connection,
    ticker: str,
    data_ref: str,
    fechamento: float | None,
    fonte: str,
    abertura: float | None = None,
    maxima: float | None = None,
    minima: float | None = None,
    volume: float | None = None,
    coletado_em: str | None = None,
) -> int:
    _validar_rastreabilidade(fonte, data_ref)
    ativo_id = _obter_ativo_id(conn, ticker)
    ts_coleta = coletado_em or _agora_utc_iso()

    with conn:
        cursor = conn.execute(
            """
            INSERT INTO cotacoes (
                ativo_id, data_ref, abertura, maxima, minima, fechamento, volume, fonte, coletado_em
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ativo_id,
                data_ref.strip(),
                _sanitizar_numero(abertura),
                _sanitizar_numero(maxima),
                _sanitizar_numero(minima),
                _sanitizar_numero(fechamento),
                _sanitizar_numero(volume),
                fonte.strip(),
                ts_coleta,
            ),
        )
        cotacao_id = int(cursor.lastrowid)

    registrar_atualizacao(
        conn=conn,
        ativo_id=ativo_id,
        origem=fonte.strip(),
        descricao=f"Cotação registrada para {ticker.strip().upper()} (ref: {data_ref.strip()})",
    )
    return cotacao_id


def registrar_fundamentos(
    conn: sqlite3.Connection,
    ticker: str,
    periodo_ref: str,
    fonte: str,
    lpa: float | None = None,
    vpa: float | None = None,
    pl: float | None = None,
    p_vp: float | None = None,
    roe: float | None = None,
    roic: float | None = None,
    roa: float | None = None,
    divida_liq_ebitda: float | None = None,
    liquidez_corrente: float | None = None,
    payout: float | None = None,
    coletado_em: str | None = None,
) -> int:
    _validar_rastreabilidade(fonte, periodo_ref)
    ativo_id = _obter_ativo_id(conn, ticker)
    ts_coleta = coletado_em or _agora_utc_iso()

    with conn:
        cursor = conn.execute(
            """
            INSERT INTO fundamentos (
                ativo_id, periodo_ref, lpa, vpa, pl, p_vp, roe, roic, roa,
                divida_liq_ebitda, liquidez_corrente, payout, fonte, coletado_em
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ativo_id,
                periodo_ref.strip(),
                _sanitizar_numero(lpa),
                _sanitizar_numero(vpa),
                _sanitizar_numero(pl),
                _sanitizar_numero(p_vp),
                _sanitizar_numero(roe),
                _sanitizar_numero(roic),
                _sanitizar_numero(roa),
                _sanitizar_numero(divida_liq_ebitda),
                _sanitizar_numero(liquidez_corrente),
                _sanitizar_numero(payout),
                fonte.strip(),
                ts_coleta,
            ),
        )
        fundamento_id = int(cursor.lastrowid)

    registrar_atualizacao(
        conn=conn,
        ativo_id=ativo_id,
        origem=fonte.strip(),
        descricao=f"Fundamentos registrados para {ticker.strip().upper()} (período: {periodo_ref.strip()})",
    )
    return fundamento_id


def registrar_provento(
    conn: sqlite3.Connection,
    ticker: str,
    tipo: str,
    valor: float,
    fonte: str,
    data_com: str | None = None,
    data_pagamento: str | None = None,
    coletado_em: str | None = None,
) -> int:
    if not fonte or not fonte.strip():
        raise ValueError("A fonte do provento é obrigatória.")
    if not tipo or not tipo.strip():
        raise ValueError("O tipo do provento (Dividendo, JCP, etc.) é obrigatório.")
    valor_limpo = _sanitizar_numero(valor)
    if valor_limpo is None or valor_limpo <= 0:
        raise ValueError("O valor do provento deve ser maior que zero.")

    ativo_id = _obter_ativo_id(conn, ticker)
    ts_coleta = coletado_em or _agora_utc_iso()

    with conn:
        cursor = conn.execute(
            """
            INSERT INTO proventos (
                ativo_id, tipo, valor, data_com, data_pagamento, fonte, coletado_em
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ativo_id,
                tipo.strip().upper(),
                valor_limpo,
                data_com.strip() if data_com else None,
                data_pagamento.strip() if data_pagamento else None,
                fonte.strip(),
                ts_coleta,
            ),
        )
        provento_id = int(cursor.lastrowid)

    registrar_atualizacao(
        conn=conn,
        ativo_id=ativo_id,
        origem=fonte.strip(),
        descricao=f"Provento ({tipo.strip().upper()}) de R$ {valor_limpo:.4f} para {ticker.strip().upper()}",
    )
    return provento_id


def obter_ultimo_fundamento(conn: sqlite3.Connection, ticker: str) -> sqlite3.Row | None:
    ativo_id = _obter_ativo_id(conn, ticker)
    return conn.execute(
        """
        SELECT * FROM fundamentos
        WHERE ativo_id = ?
        ORDER BY periodo_ref DESC, id DESC
        LIMIT 1
        """,
        (ativo_id,),
    ).fetchone()


def obter_ultima_cotacao(conn: sqlite3.Connection, ticker: str) -> sqlite3.Row | None:
    ativo_id = _obter_ativo_id(conn, ticker)
    return conn.execute(
        """
        SELECT * FROM cotacoes
        WHERE ativo_id = ?
        ORDER BY data_ref DESC, id DESC
        LIMIT 1
        """,
        (ativo_id,),
    ).fetchone()


def listar_historico_fundamentos(conn: sqlite3.Connection, ticker: str) -> list[sqlite3.Row]:
    ativo_id = _obter_ativo_id(conn, ticker)
    return conn.execute(
        """
        SELECT * FROM fundamentos
        WHERE ativo_id = ?
        ORDER BY periodo_ref DESC, id DESC
        """,
        (ativo_id,),
    ).fetchall()


def listar_proventos(conn: sqlite3.Connection, ticker: str) -> list[sqlite3.Row]:
    ativo_id = _obter_ativo_id(conn, ticker)
    return conn.execute(
        """
        SELECT * FROM proventos
        WHERE ativo_id = ?
        ORDER BY COALESCE(data_pagamento, data_com) DESC, id DESC
        """,
        (ativo_id,),
    ).fetchall()