from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ResultadoLancamentoCoberto:
    ticker: str
    preco_acao: float
    strike: float
    premio_opcao: float
    quantidade: int
    custo_liquido_unitario: float
    ponto_equilibrio: float
    retorno_max_percentual: float
    lucro_maximo_total: float


def analisar_lancamento_coberto(
    ticker: str,
    preco_acao: float,
    strike: float,
    premio_opcao: float,
    quantidade: int = 100,
) -> ResultadoLancamentoCoberto:
    tk = ticker.strip().upper()
    if preco_acao <= 0 or strike <= 0 or premio_opcao < 0 or quantidade <= 0:
        raise ValueError("Parâmetros inválidos para lançamento coberto.")

    custo_liq = round(preco_acao - premio_opcao, 4)
    breakeven = round(custo_liq, 4)
    ganho_ate_strike = max(0.0, strike - preco_acao) + premio_opcao
    lucro_total = round(ganho_ate_strike * quantidade, 2)
    retorno_pct = round((ganho_ate_strike / preco_acao) * 100.0, 2)

    return ResultadoLancamentoCoberto(
        ticker=tk,
        preco_acao=round(preco_acao, 4),
        strike=round(strike, 4),
        premio_opcao=round(premio_opcao, 4),
        quantidade=quantidade,
        custo_liquido_unitario=custo_liq,
        ponto_equilibrio=breakeven,
        retorno_max_percentual=retorno_pct,
        lucro_maximo_total=lucro_total,
    )


def payoff_opcao_europeia(
    spot_no_vencimento: float,
    strike: float,
    premio: float,
    tipo: str = "CALL",
    posicao: str = "COMPRADA",
) -> float:
    t = tipo.strip().upper()
    p = posicao.strip().upper()
    if t not in ("CALL", "PUT"):
        raise ValueError("Tipo deve ser CALL ou PUT.")
    if p not in ("COMPRADA", "VENDIDA"):
        raise ValueError("Posição deve ser COMPRADA ou VENDIDA.")

    if t == "CALL":
        valor_intrinseco = max(0.0, spot_no_vencimento - strike)
    else:
        valor_intrinseco = max(0.0, strike - spot_no_vencimento)

    if p == "COMPRADA":
        resultado = valor_intrinseco - premio
    else:
        resultado = premio - valor_intrinseco

    return round(resultado, 4)