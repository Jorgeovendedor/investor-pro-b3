from __future__ import annotations

from dataclasses import dataclass
import math
import sqlite3
from typing import Iterable


@dataclass
class ResumoTecnico:
    ticker: str
    ultimo_fechamento: float | None
    media_21: float | None
    media_72: float | None
    bollinger_superior: float | None
    bollinger_inferior: float | None
    atr_14: float | None
    vwap: float | None


def _numero_valido(val: object) -> float | None:
    if val is None:
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    if math.isnan(num) or math.isinf(num):
        return None
    return num


def media_movel_simples(valores: Iterable[float], janela: int) -> float | None:
    serie = [_numero_valido(v) for v in valores]
    limpos = [v for v in serie if v is not None]
    if janela <= 0 or len(limpos) < janela:
        return None
    fatia = limpos[-janela:]
    return round(sum(fatia) / janela, 4)


def bandas_bollinger(
    fechamentos: Iterable[float],
    janela: int = 20,
    desvio_mult: float = 2.0,
) -> tuple[float | None, float | None, float | None]:
    """Retorna (banda_inferior, media_central, banda_superior)."""
    limpos = [v for v in (_numero_valido(v) for v in fechamentos) if v is not None]
    if janela <= 0 or len(limpos) < janela:
        return None, None, None

    fatia = limpos[-janela:]
    media = sum(fatia) / janela
    variancia = sum((x - media) ** 2 for x in fatia) / janela
    desvio = math.sqrt(variancia)

    inferior = media - (desvio_mult * desvio)
    superior = media + (desvio_mult * desvio)
    return round(inferior, 4), round(media, 4), round(superior, 4)


def calcular_atr(
    candles: list[dict],
    periodo: int = 14,
) -> float | None:
    """
    Espera lista ordenada cronologicamente com chaves:
    'high' (ou 'maxima'), 'low' (ou 'minima'), 'close' (ou 'fechamento').
    """
    if periodo <= 0 or len(candles) < periodo + 1:
        return None

    trs: list[float] = []
    fech_anterior: float | None = None

    for c in candles:
        high = _numero_valido(c.get("high") if "high" in c else c.get("maxima"))
        low = _numero_valido(c.get("low") if "low" in c else c.get("minima"))
        close = _numero_valido(c.get("close") if "close" in c else c.get("fechamento"))

        if close is None:
            continue
        h = high if high is not None else close
        l = low if low is not None else close

        if fech_anterior is None:
            tr = h - l
        else:
            tr = max(
                h - l,
                abs(h - fech_anterior),
                abs(l - fech_anterior),
            )
        trs.append(tr)
        fech_anterior = close

    if len(trs) < periodo:
        return None

    atr = sum(trs[-periodo:]) / periodo
    return round(atr, 4)


def calcular_vwap(candles: list[dict]) -> float | None:
    """
    Calcula VWAP a partir de candles com preco tipico ((high+low+close)/3 ou close) e volume.
    Retorna None se nao houver volume positivo.
    """
    soma_pv = 0.0
    soma_vol = 0.0

    for c in candles:
        vol = _numero_valido(c.get("volume"))
        close = _numero_valido(c.get("close") if "close" in c else c.get("fechamento"))
        if vol is None or vol <= 0 or close is None:
            continue

        high = _numero_valido(c.get("high") if "high" in c else c.get("maxima"))
        low = _numero_valido(c.get("low") if "low" in c else c.get("minima"))

        if high is not None and low is not None:
            preco_tipico = (high + low + close) / 3.0
        else:
            preco_tipico = close

        soma_pv += preco_tipico * vol
        soma_vol += vol

    if soma_vol <= 0:
        return None
    return round(soma_pv / soma_vol, 4)


def _carregar_candles_sqlite(conn: sqlite3.Connection, ticker: str) -> list[dict]:
    tk = ticker.strip().upper()
    cols_cot = {
        str(r[1]).lower()
        for r in conn.execute("PRAGMA table_info(cotacoes)").fetchall()
    }
    if not cols_cot:
        return []

    order_col = "data_ref" if "data_ref" in cols_cot else ("data" if "data" in cols_cot else "rowid")
    order_clause = f"{order_col} ASC, rowid ASC" if order_col != "rowid" else "rowid ASC"

    if "ticker" in cols_cot:
        rows = conn.execute(
            f"SELECT * FROM cotacoes WHERE UPPER(ticker) = ? ORDER BY {order_clause}",
            (tk,),
        ).fetchall()
    elif "ativo_id" in cols_cot:
        ativo_row = conn.execute(
            "SELECT id FROM ativos WHERE UPPER(ticker) = ?",
            (tk,),
        ).fetchone()
        if not ativo_row:
            return []
        ativo_id = ativo_row[0]
        rows = conn.execute(
            f"SELECT * FROM cotacoes WHERE ativo_id = ? ORDER BY {order_clause}",
            (ativo_id,),
        ).fetchall()
    else:
        return []

    candles: list[dict] = []
    for row in rows:
        d = {str(k).lower(): row[k] for k in row.keys()} if hasattr(row, "keys") else {}
        fech = _numero_valido(d.get("fechamento") if "fechamento" in d else d.get("close"))
        if fech is None:
            continue
        candles.append(
            {
                "data_ref": d.get("data_ref") or d.get("data"),
                "abertura": _numero_valido(d.get("abertura") or d.get("open")),
                "maxima": _numero_valido(d.get("maxima") or d.get("high")),
                "minima": _numero_valido(d.get("minima") or d.get("low")),
                "fechamento": fech,
                "volume": _numero_valido(d.get("volume")),
            }
        )
    return candles


def calcular_resumo_tecnico(conn: sqlite3.Connection, ticker: str) -> ResumoTecnico:
    tk = ticker.strip().upper()
    candles = _carregar_candles_sqlite(conn, tk)
    fechamentos = [c["fechamento"] for c in candles if c["fechamento"] is not None]

    ultimo = fechamentos[-1] if fechamentos else None
    m21 = media_movel_simples(fechamentos, 21)
    m72 = media_movel_simples(fechamentos, 72)
    bb_inf, _, bb_sup = bandas_bollinger(fechamentos, janela=20, desvio_mult=2.0)
    atr14 = calcular_atr(candles, periodo=14)
    vwap = calcular_vwap(candles)

    return ResumoTecnico(
        ticker=tk,
        ultimo_fechamento=ultimo,
        media_21=m21,
        media_72=m72,
        bollinger_superior=bb_sup,
        bollinger_inferior=bb_inf,
        atr_14=atr14,
        vwap=vwap,
    )