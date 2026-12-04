from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any

from config import BARSI_WEIGHTS_V1


FAIXAS_DY_PADRAO: tuple[float, ...] = (0.06, 0.08, 0.10)


@dataclass
class BarsiInput:
    ticker: str
    preco_atual: float | None = None
    dividendo_anual_projetado: float | None = None
    dividendo_medio_historico: float | None = None
    dy_atual: float | None = None
    dy_historico_medio: float | None = None
    payout: float | None = None
    anos_proventos_consistente: int | None = None
    divida_liq_ebitda: float | None = None
    roe: float | None = None
    dy_alvo: float = 0.06
    faixas_dy: tuple[float, ...] = FAIXAS_DY_PADRAO
    data_base: str = ""
    fonte_dados: str = ""
    periodo_referencia: str = ""


@dataclass
class BarsiResult:
    ticker: str
    metodologia: str = "barsi"
    versao_metodologia: str = "1.0.0"
    data_base: str = ""
    fonte_dados: str = ""
    periodo_referencia: str = ""
    preco_teto: float | None = None
    precos_teto_faixas: dict[str, float | None] = field(default_factory=dict)
    margem_preco_teto: float | None = None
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


def calcular_preco_teto(dividendo_anual: float | None, dy_alvo: float) -> float | None:
    """Calcula dividendo_anual / dy_alvo apenas para valores positivos válidos."""
    if not (_numero_valido_positivo(dividendo_anual) and _numero_valido_positivo(dy_alvo)):
        return None
    assert dividendo_anual is not None
    return round(float(dividendo_anual) / float(dy_alvo), 4)


def calcular_precos_teto_faixas(
    dividendo_anual: float | None,
    faixas_dy: tuple[float, ...] = FAIXAS_DY_PADRAO,
) -> dict[str, float | None]:
    """Retorna mapa de preço-teto para cada faixa de DY (ex.: {'6.0%': 50.0, ...})."""
    resultado: dict[str, float | None] = {}
    for dy in faixas_dy:
        chave = f"{dy * 100:.1f}%"
        resultado[chave] = calcular_preco_teto(dividendo_anual, dy)
    return resultado


def calcular_dy(dividendo_por_acao: float | None, preco_atual: float | None) -> float | None:
    """Calcula dividendo_por_acao / preco_atual quando ambos são positivos e válidos."""
    if not (_numero_valido_positivo(dividendo_por_acao) and _numero_valido_positivo(preco_atual)):
        return None
    assert dividendo_por_acao is not None and preco_atual is not None
    return round(float(dividendo_por_acao) / float(preco_atual), 4)


def avaliar_barsi(
    dados: BarsiInput,
    pesos: dict[str, float] | None = None,
    versao: str = "1.0.0",
) -> BarsiResult:
    """Avalia o ativo sob a ótica de renda passiva e sustentabilidade de proventos."""
    weights = dict(pesos or BARSI_WEIGHTS_V1)
    ausentes: list[str] = []
    justificativas: list[str] = []
    alertas: list[str] = [
        "Preço-teto e Dividend Yield projetado são referências metodológicas; dividendos passados não garantem pagamentos futuros."
    ]

    div_base = (
        dados.dividendo_anual_projetado
        if _numero_valido_positivo(dados.dividendo_anual_projetado)
        else dados.dividendo_medio_historico
    )

    if not _numero_valido_positivo(dados.dividendo_anual_projetado):
        ausentes.append("dividendo_anual_projetado")
    if not _numero_valido_positivo(dados.dividendo_medio_historico):
        ausentes.append("dividendo_medio_historico")

    preco_teto = calcular_preco_teto(div_base, dados.dy_alvo)
    precos_faixas = calcular_precos_teto_faixas(div_base, dados.faixas_dy)

    dy_atual = dados.dy_atual
    if dy_atual is None:
        dy_atual = calcular_dy(dados.dividendo_anual_projetado, dados.preco_atual)
    if dy_atual is None:
        ausentes.append("dy_atual")

    dy_hist = dados.dy_historico_medio
    if dy_hist is None:
        dy_hist = calcular_dy(dados.dividendo_medio_historico, dados.preco_atual)
    if dy_hist is None:
        ausentes.append("dy_historico_medio")

    if not _numero_valido_positivo(dados.preco_atual):
        ausentes.append("preco_atual")

    margem_teto: float | None = None
    if _numero_valido_positivo(dados.preco_atual) and _numero_valido_positivo(preco_teto):
        assert dados.preco_atual is not None and preco_teto is not None
        margem_teto = round((float(preco_teto) - float(dados.preco_atual)) / float(dados.preco_atual), 4)
        justificativas.append(
            f"Preço-teto (DY alvo {dados.dy_alvo * 100:.1f}%): R$ {preco_teto:.2f} | Margem frente ao preço atual: {margem_teto * 100:.1f}%."
        )
    elif preco_teto is not None:
        justificativas.append(f"Preço-teto calculado em R$ {preco_teto:.2f} (sem preço atual para margem).")
    else:
        justificativas.append("Preço-teto não calculado por ausência ou invalidade de base de proventos/DY alvo.")

    indicadores: dict[str, float | None] = {
        "preco_atual": dados.preco_atual if _numero_valido(dados.preco_atual) else None,
        "dividendo_anual_projetado": (
            dados.dividendo_anual_projetado if _numero_valido(dados.dividendo_anual_projetado) else None
        ),
        "dividendo_medio_historico": (
            dados.dividendo_medio_historico if _numero_valido(dados.dividendo_medio_historico) else None
        ),
        "dy_atual": dy_atual if _numero_valido(dy_atual) else None,
        "dy_historico_medio": dy_hist if _numero_valido(dy_hist) else None,
        "payout": dados.payout if _numero_valido(dados.payout) else None,
        "divida_liq_ebitda": dados.divida_liq_ebitda if _numero_valido(dados.divida_liq_ebitda) else None,
        "roe": dados.roe if _numero_valido(dados.roe) else None,
    }

    pontuacoes: dict[str, float] = {}
    peso_avaliado_total = 0.0

    # 1. Consistência e histórico de proventos
    w_cons = float(weights.get("consistencia_proventos", 0.0))
    if dados.anos_proventos_consistente is not None and w_cons > 0:
        anos = dados.anos_proventos_consistente
        fator = 1.0 if anos >= 7 else (0.7 if anos >= 5 else (0.4 if anos >= 3 else 0.0))
        pts_cons = round(w_cons * fator, 2)
        peso_avaliado_total += w_cons
        justificativas.append(f"Consistência de proventos ({anos} anos): {pts_cons:.1f}/{w_cons:.1f} pontos.")
    else:
        pts_cons = 0.0
        ausentes.append("anos_proventos_consistente")
        justificativas.append("Histórico de anos consistentes de proventos não informado.")
    pontuacoes["consistencia_proventos"] = pts_cons

    # 2. Dividend Yield atual e histórico
    w_dy = float(weights.get("dividend_yield", 0.0))
    sinais_dy: list[float] = []
    if _numero_valido(dy_atual):
        assert dy_atual is not None
        sinais_dy.append(
            1.0 if float(dy_atual) >= dados.dy_alvo else (0.5 if float(dy_atual) >= dados.dy_alvo * 0.75 else 0.0)
        )
    if _numero_valido(dy_hist):
        assert dy_hist is not None
        sinais_dy.append(
            1.0 if float(dy_hist) >= dados.dy_alvo else (0.5 if float(dy_hist) >= dados.dy_alvo * 0.75 else 0.0)
        )

    if sinais_dy and w_dy > 0:
        pts_dy = round(w_dy * (sum(sinais_dy) / len(sinais_dy)), 2)
        peso_avaliado_total += w_dy
        justificativas.append(f"Dividend Yield avaliado em {pts_dy:.1f}/{w_dy:.1f} pontos.")
    else:
        pts_dy = 0.0
        justificativas.append("Dividend Yield atual/histórico indisponível para pontuação.")
    pontuacoes["dividend_yield"] = pts_dy

    # 3. Sustentabilidade e payout
    w_sust = float(weights.get("sustentabilidade_payout", 0.0))
    sinais_sust: list[float] = []
    if _numero_valido(dados.payout):
        assert dados.payout is not None
        payout_val = float(dados.payout)
        if 0.0 < payout_val <= 0.75:
            sinais_sust.append(1.0)
        elif 0.75 < payout_val <= 1.0:
            sinais_sust.append(0.5)
        else:
            sinais_sust.append(0.0)
            alertas.append("Payout acima de 100% pode indicar distribuição extraordinária ou não recorrente.")
    else:
        ausentes.append("payout")

    if _numero_valido(dados.divida_liq_ebitda):
        assert dados.divida_liq_ebitda is not None
        sinais_sust.append(
            1.0 if float(dados.divida_liq_ebitda) <= 2.5 else (0.5 if float(dados.divida_liq_ebitda) <= 4.0 else 0.0)
        )
    else:
        ausentes.append("divida_liq_ebitda")

    if sinais_sust and w_sust > 0:
        pts_sust = round(w_sust * (sum(sinais_sust) / len(sinais_sust)), 2)
        peso_avaliado_total += w_sust
        justificativas.append(f"Sustentabilidade/payout avaliada em {pts_sust:.1f}/{w_sust:.1f} pontos.")
    else:
        pts_sust = 0.0
        justificativas.append("Sustentabilidade/payout sem indicadores suficientes.")
    pontuacoes["sustentabilidade_payout"] = pts_sust

    # 4. Margem frente ao preço-teto
    w_teto = float(weights.get("margem_preco_teto", 0.0))
    if margem_teto is not None and w_teto > 0:
        if margem_teto >= 0.15:
            fator_teto = 1.0
        elif margem_teto >= 0.0:
            fator_teto = 0.7
        else:
            fator_teto = 0.0
        pts_teto = round(w_teto * fator_teto, 2)
        peso_avaliado_total += w_teto
        justificativas.append(f"Posição frente ao preço-teto: {pts_teto:.1f}/{w_teto:.1f} pontos.")
    else:
        pts_teto = 0.0
        justificativas.append("Margem frente ao preço-teto não avaliada por falta de preço ou preço-teto.")
    pontuacoes["margem_preco_teto"] = pts_teto

    pontuacao_total = round(sum(pontuacoes.values()), 2)

    if peso_avaliado_total == 0:
        classificacao = "Dados insuficientes"
    else:
        aproveitamento = pontuacao_total / peso_avaliado_total
        if aproveitamento >= 0.75:
            classificacao = "Forte foco em renda Barsi"
        elif aproveitamento >= 0.50:
            classificacao = "Moderado em foco de renda Barsi"
        else:
            classificacao = "Abaixo da meta de renda Barsi"

    return BarsiResult(
        ticker=dados.ticker.strip().upper(),
        versao_metodologia=versao,
        data_base=dados.data_base,
        fonte_dados=dados.fonte_dados,
        periodo_referencia=dados.periodo_referencia,
        preco_teto=preco_teto,
        precos_teto_faixas=precos_faixas,
        margem_preco_teto=margem_teto,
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
            "dy_alvo": dados.dy_alvo,
            "base_dividendo_utilizada": div_base,
        },
    )