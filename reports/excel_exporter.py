from __future__ import annotations

from pathlib import Path
import sqlite3

from openpyxl import Workbook

from analysis.combined import gerar_ranking_combinado
from portfolio import summary as portfolio_summary
from portfolio.dividends import listar_dividendos_recebidos


def _escrever_aba(ws, cabecalhos: list[str], linhas: list[list[object]]) -> None:
    ws.append(cabecalhos)
    for linha in linhas:
        ws.append(linha)


def _obter_posicoes_carteira(conn: sqlite3.Connection, dy_alvo: float) -> list[object]:
    candidatos = (
        "calcular_resumo_carteira",
        "obter_resumo_carteira",
        "gerar_resumo_carteira",
        "resumo_carteira",
        "listar_posicoes",
    )
    for nome in candidatos:
        if hasattr(portfolio_summary, nome):
            fn = getattr(portfolio_summary, nome)
            try:
                res = fn(conn, dy_alvo=dy_alvo)
            except TypeError:
                res = fn(conn)
            if isinstance(res, list):
                return res
            if hasattr(res, "posicoes"):
                return list(getattr(res, "posicoes") or [])
    return []


def exportar_relatorio_excel(
    conn: sqlite3.Connection,
    caminho_xlsx: str | Path,
    dy_alvo: float = 0.06,
) -> Path:
    destino = Path(caminho_xlsx)
    destino.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()

    # Aba 1: Ranking Combinado
    ws_rank = wb.active
    ws_rank.title = "Ranking Combinado"
    ranking = gerar_ranking_combinado(conn, dy_alvo=dy_alvo)
    _escrever_aba(
        ws_rank,
        [
            "Ticker",
            "Preco Atual",
            "Graham",
            "Margem Seguranca",
            "Teto Barsi",
            "DY Projetado",
            "Score",
            "Classificacao",
        ],
        [
            [
                r.ticker,
                r.preco_atual,
                r.numero_graham,
                r.margem_seguranca,
                r.preco_teto_barsi,
                r.dy_projetado,
                r.score_combinado,
                r.classificacao,
            ]
            for r in ranking
        ],
    )

    # Aba 2: Carteira
    ws_cart = wb.create_sheet(title="Carteira")
    posicoes = _obter_posicoes_carteira(conn, dy_alvo=dy_alvo)
    _escrever_aba(
        ws_cart,
        ["Ticker", "Quantidade", "Preco Medio", "Custo Total", "Preco Atual", "Valor Mercado", "Resultado"],
        [
            [
                p.get("ticker") if isinstance(p, dict) else getattr(p, "ticker", ""),
                p.get("quantidade") if isinstance(p, dict) else getattr(p, "quantidade", None),
                p.get("preco_medio") if isinstance(p, dict) else getattr(p, "preco_medio", None),
                p.get("custo_total") if isinstance(p, dict) else getattr(p, "custo_total", None),
                p.get("preco_atual") if isinstance(p, dict) else getattr(p, "preco_atual", None),
                p.get("valor_mercado") if isinstance(p, dict) else getattr(p, "valor_mercado", None),
                (
                    p.get("resultado_nao_realizado", p.get("lucro_prejuizo"))
                    if isinstance(p, dict)
                    else getattr(p, "resultado_nao_realizado", getattr(p, "lucro_prejuizo", None))
                ),
            ]
            for p in posicoes
        ],
    )

    # Aba 3: Dividendos Recebidos
    ws_div = wb.create_sheet(title="Dividendos Recebidos")
    dividendos = listar_dividendos_recebidos(conn)
    _escrever_aba(
        ws_div,
        ["ID", "Ticker", "Data Pagamento", "Valor Liquido", "Tipo", "Observacao"],
        [
            [
                d.get("id"),
                d.get("ticker"),
                d.get("data_pagamento"),
                d.get("valor_liquido"),
                d.get("tipo"),
                d.get("observacao"),
            ]
            for d in dividendos
        ],
    )

    wb.save(destino)
    return destino
