from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import math
import sqlite3

from analysis.barsi.engine import BarsiInput, BarsiResult, FAIXAS_DY_PADRAO, avaliar_barsi
from analysis.graham.engine import GrahamInput, GrahamResult, avaliar_graham
from core.data_repository import (
    listar_historico_fundamentos,
    listar_proventos,
    obter_ultima_cotacao,
    obter_ultimo_fundamento,
)


@dataclass
class AnaliseConsolidada:
    ticker: str
    nome: str
    setor: str | None
    graham: GrahamResult
    barsi: BarsiResult


def _float_ou_none(row: sqlite3.Row | None, campo: str) -> float | None:
    if row is None or campo not in row.keys():
        return None
    valor = row[campo]
    if valor is None:
        return None
    try:
        num = float(valor)
    except (TypeError, ValueError):
        return None
    if math.isnan(num) or math.isinf(num):
        return None
    return num


def _estimar_dividendo_anual_e_anos(proventos: list[sqlite3.Row]) -> tuple[float | None, float | None, int | None]:
    """Estima dividendo médio histórico anual e anos com proventos a partir do histórico."""
    if not proventos:
        return None, None, None

    totais_por_ano: dict[str, float] = {}
    for item in proventos:
        valor = _float_ou_none(item, "valor")
        if valor is None or valor <= 0:
            continue
        data_ref = item["data_pagamento"] or item["data_com"] or item["coletado_em"] or ""
        ano = str(data_ref)[:4]
        if len(ano) == 4 and ano.isdigit():
            totais_por_ano[ano] = totais_por_ano.get(ano, 0.0) + valor

    if not totais_por_ano:
        return None, None, None

    anos_ordenados = sorted(totais_por_ano.keys())
    valores_anuais = [totais_por_ano[a] for a in anos_ordenados]
    media_historica = round(sum(valores_anuais) / len(valores_anuais), 4)
    div_ultimo_ano = round(valores_anuais[-1], 4)
    return div_ultimo_ano, media_historica, len(anos_ordenados)


def _estimar_anos_lucro(historico_fundamentos: list[sqlite3.Row]) -> int | None:
    if not historico_fundamentos:
        return None
    anos_com_lpa_positivo: set[str] = set()
    for reg in historico_fundamentos:
        lpa = _float_ou_none(reg, "lpa")
        if lpa is not None and lpa > 0:
            periodo = str(reg["periodo_ref"] or "")
            ano = periodo[:4] if len(periodo) >= 4 else periodo
            if ano:
                anos_com_lpa_positivo.add(ano)
    return len(anos_com_lpa_positivo) if anos_com_lpa_positivo else None


def executar_analise_ativo(
    conn: sqlite3.Connection,
    ticker: str,
    dy_alvo: float = 0.06,
    faixas_dy: tuple[float, ...] = FAIXAS_DY_PADRAO,
) -> AnaliseConsolidada:
    """Carrega dados do repositório e executa os motores Graham e Barsi."""
    ticker_clean = ticker.strip().upper()
    ativo = conn.execute(
        "SELECT id, ticker, nome, setor FROM ativos WHERE ticker = ?",
        (ticker_clean,),
    ).fetchone()
    if ativo is None:
        raise ValueError(f"Ativo '{ticker_clean}' não encontrado no cadastro.")

    cotacao = obter_ultima_cotacao(conn, ticker_clean)
    fundamento = obter_ultimo_fundamento(conn, ticker_clean)
    hist_fundamentos = listar_historico_fundamentos(conn, ticker_clean)
    proventos = listar_proventos(conn, ticker_clean)

    preco_atual = _float_ou_none(cotacao, "fechamento")
    lpa = _float_ou_none(fundamento, "lpa")
    vpa = _float_ou_none(fundamento, "vpa")
    pl = _float_ou_none(fundamento, "pl")
    p_vp = _float_ou_none(fundamento, "p_vp")
    roe = _float_ou_none(fundamento, "roe")
    roa = _float_ou_none(fundamento, "roa")
    liquidez_corrente = _float_ou_none(fundamento, "liquidez_corrente")
    divida_liq_ebitda = _float_ou_none(fundamento, "divida_liq_ebitda")
    payout = _float_ou_none(fundamento, "payout")

    div_projetado, div_medio_hist, anos_proventos = _estimar_dividendo_anual_e_anos(proventos)
    anos_lucro = _estimar_anos_lucro(hist_fundamentos)

    fonte = ""
    periodo_ref = ""
    if fundamento is not None:
        fonte = str(fundamento["fonte"] or "")
        periodo_ref = str(fundamento["periodo_ref"] or "")
    elif cotacao is not None:
        fonte = str(cotacao["fonte"] or "")
        periodo_ref = str(cotacao["data_ref"] or "")

    data_base = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    setor = ativo["setor"]

    graham_res = avaliar_graham(
        GrahamInput(
            ticker=ticker_clean,
            setor=setor,
            preco_atual=preco_atual,
            lpa=lpa,
            vpa=vpa,
            pl=pl,
            p_vp=p_vp,
            roe=roe,
            roa=roa,
            liquidez_corrente=liquidez_corrente,
            divida_liq_ebitda=divida_liq_ebitda,
            anos_lucro_consistente=anos_lucro,
            anos_proventos_consistente=anos_proventos,
            data_base=data_base,
            fonte_dados=fonte,
            periodo_referencia=periodo_ref,
        )
    )

    barsi_res = avaliar_barsi(
        BarsiInput(
            ticker=ticker_clean,
            preco_atual=preco_atual,
            dividendo_anual_projetado=div_projetado,
            dividendo_medio_historico=div_medio_hist,
            payout=payout,
            anos_proventos_consistente=anos_proventos,
            divida_liq_ebitda=divida_liq_ebitda,
            roe=roe,
            dy_alvo=dy_alvo,
            faixas_dy=faixas_dy,
            data_base=data_base,
            fonte_dados=fonte,
            periodo_referencia=periodo_ref,
        )
    )

    return AnaliseConsolidada(
        ticker=ticker_clean,
        nome=str(ativo["nome"]),
        setor=setor,
        graham=graham_res,
        barsi=barsi_res,
    )