from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any

from config import GRAHAM_WEIGHTS_V1


SETORES_BANCARIOS = {
    "bancos",
    "banco",
    "instituicao financeira",
    "instituição financeira",
    "financeiro",
}


@dataclass
class GrahamInput:
    ticker: str
    setor: str | None = None
    preco_atual: float | None = None
    lpa: float | None = None
    vpa: float | None = None
    pl: float | None = None
    p_vp: float | None = None
    roe: float | None = None
    roa: float | None = None
    liquidez_corrente: float | None = None
    divida_liq_ebitda: float | None = None
    anos_lucro_consistente: int | None = None
    anos_proventos_consistente: int | None = None
    tendencia_tecnica_positiva: bool | None = None
    data_base: str = ""
    fonte_dados: str = ""
    periodo_referencia: str = ""


@dataclass
class GrahamResult:
    ticker: str
    metodologia: str = "graham"
    versao_metodologia: str = "1.0.0"
    data_base: str = ""
    fonte_dados: str = ""
    periodo_referencia: str = ""
    numero_graham: float | None = None
    margem_seguranca: float | None = None
    indicadores: dict[str, float | None] = field(default_factory=dict)
    pontuacoes: dict[str, float] = field(default_factory=dict)
    pontuacao_total: float = 0.0
    pontuacao_maxima_avaliada: float = 0.0
    classificacao: str = "Dados insuficientes"
    justificativas: list[str] = field(default_factory=list)
    dados_ausentes: list[str] = field(default_factory=list)
    alertas: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)


def _numero_valido_positivo(valor: float | None) -> bool:
    if valor is None:
        return False
    try:
        num = float(valor)
    except (TypeError, ValueError):
        return False
    return not math.isnan(num) and not math.isinf(num) and num > 0


def _numero_valido(valor: float | None) -> bool:
    if valor is None:
        return False
    try:
        num = float(valor)
    except (TypeError, ValueError):
        return False
    return not math.isnan(num) and not math.isinf(num)


def _normalizar_setor(setor: str | None) -> str:
    if not setor:
        return ""
    return setor.strip().lower()


def calcular_numero_graham(lpa: float | None, vpa: float | None) -> float | None:
    """Calcula sqrt(22.5 * LPA * VPA) apenas quando LPA > 0 e VPA > 0."""
    if not (_numero_valido_positivo(lpa) and _numero_valido_positivo(vpa)):
        return None
    assert lpa is not None and vpa is not None
    return round(math.sqrt(22.5 * float(lpa) * float(vpa)), 4)


def calcular_margem_seguranca(preco_atual: float | None, numero_graham: float | None) -> float | None:
    """Retorna a margem de segurança em proporção (ex.: 0.25 = 25% acima do preço atual)."""
    if not (_numero_valido_positivo(preco_atual) and _numero_valido_positivo(numero_graham)):
        return None
    assert preco_atual is not None and numero_graham is not None
    return round((float(numero_graham) - float(preco_atual)) / float(preco_atual), 4)


def avaliar_graham(
    dados: GrahamInput,
    pesos: dict[str, float] | None = None,
    versao: str = "1.0.0",
) -> GrahamResult:
    """Executa a análise Graham com transparência de dados ausentes e regras setoriais."""
    weights = dict(pesos or GRAHAM_WEIGHTS_V1)
    setor_norm = _normalizar_setor(dados.setor)
    eh_banco = setor_norm in SETORES_BANCARIOS

    ausentes: list[str] = []
    alertas: list[str] = [
        "Referência de triagem baseada na fórmula clássica de Graham; não constitui recomendação de compra nem garantia de valor justo."
    ]
    justificativas: list[str] = []

    pl_calc = dados.pl
    if pl_calc is None and _numero_valido_positivo(dados.preco_atual) and _numero_valido_positivo(dados.lpa):
        assert dados.preco_atual is not None and dados.lpa is not None
        pl_calc = round(float(dados.preco_atual) / float(dados.lpa), 2)

    pvp_calc = dados.p_vp
    if pvp_calc is None and _numero_valido_positivo(dados.preco_atual) and _numero_valido_positivo(dados.vpa):
        assert dados.preco_atual is not None and dados.vpa is not None
        pvp_calc = round(float(dados.preco_atual) / float(dados.vpa), 2)

    numero_graham = calcular_numero_graham(dados.lpa, dados.vpa)
    margem_seguranca = calcular_margem_seguranca(dados.preco_atual, numero_graham)

    if numero_graham is None:
        if not _numero_valido_positivo(dados.lpa):
            ausentes.append("lpa_positivo")
        if not _numero_valido_positivo(dados.vpa):
            ausentes.append("vpa_positivo")
        justificativas.append(
            "Número de Graham não calculado porque LPA e/ou VPA estão ausentes, zerados ou negativos."
        )
    else:
        justificativas.append(f"Número de Graham calculado em R$ {numero_graham:.2f}.")

    if _numero_valido_positivo(dados.preco_atual) and numero_graham is not None and margem_seguranca is not None:
        pct_ms = margem_seguranca * 100
        justificativas.append(f"Margem de segurança frente ao preço atual: {pct_ms:.1f}%.")
    elif not _numero_valido_positivo(dados.preco_atual):
        ausentes.append("preco_atual")

    indicadores: dict[str, float | None] = {
        "preco_atual": dados.preco_atual if _numero_valido(dados.preco_atual) else None,
        "lpa": dados.lpa if _numero_valido(dados.lpa) else None,
        "vpa": dados.vpa if _numero_valido(dados.vpa) else None,
        "pl": pl_calc if _numero_valido(pl_calc) else None,
        "p_vp": pvp_calc if _numero_valido(pvp_calc) else None,
        "roe": dados.roe if _numero_valido(dados.roe) else None,
        "roa": dados.roa if _numero_valido(dados.roa) else None,
        "liquidez_corrente": dados.liquidez_corrente if _numero_valido(dados.liquidez_corrente) else None,
        "divida_liq_ebitda": dados.divida_liq_ebitda if _numero_valido(dados.divida_liq_ebitda) else None,
    }

    pontuacoes: dict[str, float] = {}
    peso_avaliado_total = 0.0

    # 1. Saúde financeira
    w_saude = float(weights.get("saude_financeira", 0.0))
    if eh_banco:
        alertas.append(
            "Setor bancário identificado: métricas industriais de liquidez corrente e dívida líquida/EBITDA não são aplicadas como reprovação."
        )
        if _numero_valido(dados.roe) and float(dados.roe) >= 0.12:
            pts = w_saude
            peso_avaliado_total += w_saude
            justificativas.append("Saúde/solvência bancária apoiada por ROE adequado.")
        elif _numero_valido(dados.roe):
            pts = round(w_saude * 0.5, 2)
            peso_avaliado_total += w_saude
            justificativas.append("Saúde/solvência bancária moderada com base no ROE.")
        else:
            pts = 0.0
            ausentes.append("roe_bancario")
            justificativas.append("Saúde financeira bancária sem ROE informado para avaliação.")
        pontuacoes["saude_financeira"] = pts
    else:
        sinais_saude: list[float] = []
        if _numero_valido(dados.liquidez_corrente):
            assert dados.liquidez_corrente is not None
            sinais_saude.append(
                1.0 if float(dados.liquidez_corrente) >= 1.5 else (0.5 if float(dados.liquidez_corrente) >= 1.0 else 0.0)
            )
        else:
            ausentes.append("liquidez_corrente")

        if _numero_valido(dados.divida_liq_ebitda):
            assert dados.divida_liq_ebitda is not None
            sinais_saude.append(
                1.0 if float(dados.divida_liq_ebitda) <= 2.0 else (0.5 if float(dados.divida_liq_ebitda) <= 3.5 else 0.0)
            )
        else:
            ausentes.append("divida_liq_ebitda")

        if sinais_saude and w_saude > 0:
            media_sinal = sum(sinais_saude) / len(sinais_saude)
            pts = round(w_saude * media_sinal, 2)
            peso_avaliado_total += w_saude
            justificativas.append(f"Saúde financeira avaliada em {pts:.1f}/{w_saude:.1f} pontos.")
        else:
            pts = 0.0
            justificativas.append("Saúde financeira sem indicadores disponíveis; pontuação não atribuída.")
        pontuacoes["saude_financeira"] = pts

    # 2. Valuation
    w_val = float(weights.get("valuation", 0.0))
    sinais_val: list[float] = []
    if margem_seguranca is not None:
        sinais_val.append(1.0 if margem_seguranca >= 0.20 else (0.5 if margem_seguranca > 0 else 0.0))
    if _numero_valido_positivo(pl_calc):
        assert pl_calc is not None
        sinais_val.append(1.0 if float(pl_calc) <= 15.0 else (0.5 if float(pl_calc) <= 22.5 else 0.0))
    else:
        ausentes.append("pl")

    if _numero_valido_positivo(pvp_calc):
        assert pvp_calc is not None
        sinais_val.append(1.0 if float(pvp_calc) <= 1.5 else (0.5 if float(pvp_calc) <= 2.5 else 0.0))
    else:
        ausentes.append("p_vp")

    if sinais_val and w_val > 0:
        pts_val = round(w_val * (sum(sinais_val) / len(sinais_val)), 2)
        peso_avaliado_total += w_val
        justificativas.append(f"Valuation avaliado em {pts_val:.1f}/{w_val:.1f} pontos.")
    else:
        pts_val = 0.0
        justificativas.append("Valuation sem dados suficientes para cálculo.")
    pontuacoes["valuation"] = pts_val

    # 3. Rentabilidade
    w_rent = float(weights.get("rentabilidade", 0.0))
    sinais_rent: list[float] = []
    if _numero_valido(dados.roe):
        assert dados.roe is not None
        sinais_rent.append(1.0 if float(dados.roe) >= 0.15 else (0.5 if float(dados.roe) >= 0.08 else 0.0))
    else:
        ausentes.append("roe")

    if _numero_valido(dados.roa):
        assert dados.roa is not None
        sinais_rent.append(1.0 if float(dados.roa) >= 0.08 else (0.5 if float(dados.roa) >= 0.04 else 0.0))
    else:
        ausentes.append("roa")

    if sinais_rent and w_rent > 0:
        pts_rent = round(w_rent * (sum(sinais_rent) / len(sinais_rent)), 2)
        peso_avaliado_total += w_rent
        justificativas.append(f"Rentabilidade avaliada em {pts_rent:.1f}/{w_rent:.1f} pontos.")
    else:
        pts_rent = 0.0
        justificativas.append("Rentabilidade sem indicadores disponíveis.")
    pontuacoes["rentabilidade"] = pts_rent

    # 4. Histórico de lucros e proventos
    w_hist = float(weights.get("historico_lucros_proventos", 0.0))
    sinais_hist: list[float] = []
    if dados.anos_lucro_consistente is not None:
        sinais_hist.append(
            1.0 if dados.anos_lucro_consistente >= 5 else (0.5 if dados.anos_lucro_consistente >= 3 else 0.0)
        )
    else:
        ausentes.append("anos_lucro_consistente")

    if dados.anos_proventos_consistente is not None:
        sinais_hist.append(
            1.0 if dados.anos_proventos_consistente >= 5 else (0.5 if dados.anos_proventos_consistente >= 3 else 0.0)
        )
    else:
        ausentes.append("anos_proventos_consistente")

    if sinais_hist and w_hist > 0:
        pts_hist = round(w_hist * (sum(sinais_hist) / len(sinais_hist)), 2)
        peso_avaliado_total += w_hist
        justificativas.append(f"Histórico de lucros/proventos avaliado em {pts_hist:.1f}/{w_hist:.1f} pontos.")
    else:
        pts_hist = 0.0
        justificativas.append("Histórico de lucros/proventos não informado.")
    pontuacoes["historico_lucros_proventos"] = pts_hist

    # 5. Tendência técnica
    w_tec = float(weights.get("tendencia_tecnica", 0.0))
    if dados.tendencia_tecnica_positiva is not None and w_tec > 0:
        pts_tec = w_tec if dados.tendencia_tecnica_positiva else 0.0
        peso_avaliado_total += w_tec
        justificativas.append(f"Tendência técnica avaliada em {pts_tec:.1f}/{w_tec:.1f} pontos.")
    else:
        pts_tec = 0.0
        ausentes.append("tendencia_tecnica")
        justificativas.append("Tendência técnica não informada.")
    pontuacoes["tendencia_tecnica"] = pts_tec

    pontuacao_total = round(sum(pontuacoes.values()), 2)

    if peso_avaliado_total == 0:
        classificacao = "Dados insuficientes"
    else:
        aproveitamento = pontuacao_total / peso_avaliado_total
        if aproveitamento >= 0.75:
            classificacao = "Destaque em triagem Graham"
        elif aproveitamento >= 0.50:
            classificacao = "Moderado em triagem Graham"
        else:
            classificacao = "Abaixo dos critérios de triagem Graham"

    return GrahamResult(
        ticker=dados.ticker.strip().upper(),
        versao_metodologia=versao,
        data_base=dados.data_base,
        fonte_dados=dados.fonte_dados,
        periodo_referencia=dados.periodo_referencia,
        numero_graham=numero_graham,
        margem_seguranca=margem_seguranca,
        indicadores=indicadores,
        pontuacoes=pontuacoes,
        pontuacao_total=pontuacao_total,
        pontuacao_maxima_avaliada=round(peso_avaliado_total, 2),
        classificacao=classificacao,
        justificativas=justificativas,
        dados_ausentes=sorted(set(ausentes)),
        alertas=alertas,
        meta={
            "pesos_utilizados": weights,
            "setor_bancario": eh_banco,
        },
    )