from __future__ import annotations

from dataclasses import dataclass
import sqlite3

from analysis.service import executar_analise_ativo
from core import database as db_mod
from technical.indicators import ResumoTecnico, calcular_resumo_tecnico


@dataclass
class AvaliacaoCombinada:
    ticker: str
    preco_atual: float | None
    numero_graham: float | None
    margem_seguranca: float | None
    preco_teto_barsi: float | None
    dy_projetado: float | None
    media_21: float | None
    media_72: float | None
    vwap: float | None
    atr_14: float | None
    score_combinado: float
    classificacao: str
    resumo_tecnico: ResumoTecnico


def _listar_tickers(conn: sqlite3.Connection) -> list[str]:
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


def avaliar_ativo_combinado(
    conn: sqlite3.Connection,
    ticker: str,
    dy_alvo: float = 0.06,
) -> AvaliacaoCombinada:
    tk = ticker.strip().upper()
    tec = calcular_resumo_tecnico(conn, tk)

    preco_atual = tec.ultimo_fechamento
    num_graham = None
    margem_graham = None
    teto_barsi = None
    dy_proj = None

    try:
        analise = executar_analise_ativo(conn, tk, dy_alvo=dy_alvo)
        if analise.preco_atual is not None:
            preco_atual = analise.preco_atual
        num_graham = analise.graham.numero_graham
        margem_graham = analise.graham.margem_seguranca
        teto_barsi = analise.barsi.preco_teto
        dy_proj = analise.barsi.dy_projetado
    except Exception:
        pass

    pontos_valor = 0.0
    if margem_graham is not None:
        # Margem positiva soma até 40 pontos
        pontos_valor = max(0.0, min(40.0, 20.0 + (margem_graham * 100.0)))

    pontos_renda = 0.0
    if dy_proj is not None and dy_proj > 0:
        # DY acima do alvo soma até 35 pontos
        pontos_renda = max(0.0, min(35.0, (dy_proj / max(dy_alvo, 0.01)) * 25.0))
    elif preco_atual and teto_barsi and preco_atual <= teto_barsi:
        pontos_renda = 20.0

    pontos_tecnico = 0.0
    if preco_atual is not None:
        if tec.media_21 is not None and preco_atual >= tec.media_21:
            pontos_tecnico += 12.5
        if tec.media_72 is not None and preco_atual >= tec.media_72:
            pontos_tecnico += 12.5

    score = round(min(100.0, pontos_valor + pontos_renda + pontos_tecnico), 2)

    if pontos_valor >= 25.0 and pontos_renda >= 25.0:
        classificacao = "Valor + Renda"
    elif pontos_valor >= 25.0:
        classificacao = "Foco Valor (Graham)"
    elif pontos_renda >= 25.0:
        classificacao = "Foco Renda (Barsi)"
    else:
        classificacao = "Observação / Aguardar"

    return AvaliacaoCombinada(
        ticker=tk,
        preco_atual=preco_atual,
        numero_graham=num_graham,
        margem_seguranca=margem_graham,
        preco_teto_barsi=teto_barsi,
        dy_projetado=dy_proj,
        media_21=tec.media_21,
        media_72=tec.media_72,
        vwap=tec.vwap,
        atr_14=tec.atr_14,
        score_combinado=score,
        classificacao=classificacao,
        resumo_tecnico=tec,
    )


def gerar_ranking_combinado(
    conn: sqlite3.Connection,
    dy_alvo: float = 0.06,
    tickers: list[str] | None = None,
) -> list[AvaliacaoCombinada]:
    alvos = (
        [t.strip().upper() for t in tickers if t.strip()]
        if tickers is not None
        else _listar_tickers(conn)
    )
    avaliacoes = [avaliar_ativo_combinado(conn, tk, dy_alvo=dy_alvo) for tk in alvos]
    return sorted(avaliacoes, key=lambda item: item.score_combinado, reverse=True)