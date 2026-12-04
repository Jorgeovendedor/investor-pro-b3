from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from analysis.service import executar_analise_ativo
from core.data_repository import obter_ultima_cotacao
from core.portfolio_repository import PosicaoAtivo, calcular_posicoes


@dataclass
class LinhaResumoCarteira:
    ticker: str
    quantidade: float
    preco_medio: float
    custo_total: float
    ultimo_preco: float | None
    valor_atual: float | None
    lucro_nao_realizado: float | None
    resultado_realizado: float
    preco_teto_barsi: float | None
    margem_graham: float | None


def montar_resumo_carteira(
    conn: sqlite3.Connection,
    dy_alvo: float = 0.06,
) -> list[LinhaResumoCarteira]:
    posicoes: dict[str, PosicaoAtivo] = calcular_posicoes(conn)
    linhas: list[LinhaResumoCarteira] = []

    for ticker, pos in sorted(posicoes.items()):
        cot = obter_ultima_cotacao(conn, ticker)
        ultimo_preco = (
            float(cot["fechamento"])
            if cot is not None and cot["fechamento"] is not None
            else None
        )
        valor_atual = (ultimo_preco * pos.quantidade) if (ultimo_preco is not None and pos.quantidade > 0) else None
        lucro_aberto = (valor_atual - pos.custo_total) if valor_atual is not None else None

        preco_teto = None
        margem_graham = None
        try:
            analise = executar_analise_ativo(conn, ticker, dy_alvo=dy_alvo)
            preco_teto = analise.barsi.preco_teto
            margem_graham = analise.graham.margem_seguranca
        except Exception:
            # Mantém None quando o ativo ainda não possui dados suficientes para análise
            pass

        linhas.append(
            LinhaResumoCarteira(
                ticker=ticker,
                quantidade=pos.quantidade,
                preco_medio=pos.preco_medio,
                custo_total=pos.custo_total,
                ultimo_preco=ultimo_preco,
                valor_atual=round(valor_atual, 2) if valor_atual is not None else None,
                lucro_nao_realizado=round(lucro_aberto, 2) if lucro_aberto is not None else None,
                resultado_realizado=pos.resultado_realizado,
                preco_teto_barsi=preco_teto,
                margem_graham=margem_graham,
            )
        )

    return linhas


def exportar_resumo_carteira_csv(
    conn: sqlite3.Connection,
    caminho_csv: str | Path,
    dy_alvo: float = 0.06,
) -> Path:
    destino = Path(caminho_csv)
    destino.parent.mkdir(parents=True, exist_ok=True)
    linhas = montar_resumo_carteira(conn, dy_alvo=dy_alvo)

    colunas = [
        "ticker",
        "quantidade",
        "preco_medio",
        "custo_total",
        "ultimo_preco",
        "valor_atual",
        "lucro_nao_realizado",
        "resultado_realizado",
        "preco_teto_barsi",
        "margem_graham",
    ]
    with destino.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=colunas)
        writer.writeheader()
        for item in linhas:
            writer.writerow(
                {
                    "ticker": item.ticker,
                    "quantidade": item.quantidade,
                    "preco_medio": item.preco_medio,
                    "custo_total": item.custo_total,
                    "ultimo_preco": "" if item.ultimo_preco is None else item.ultimo_preco,
                    "valor_atual": "" if item.valor_atual is None else item.valor_atual,
                    "lucro_nao_realizado": "" if item.lucro_nao_realizado is None else item.lucro_nao_realizado,
                    "resultado_realizado": item.resultado_realizado,
                    "preco_teto_barsi": "" if item.preco_teto_barsi is None else item.preco_teto_barsi,
                    "margem_graham": "" if item.margem_graham is None else item.margem_graham,
                }
            )
    return destino