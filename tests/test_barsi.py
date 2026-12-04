import pytest

from analysis.barsi.engine import (
    BarsiInput,
    avaliar_barsi,
    calcular_preco_teto,
    calcular_precos_teto_faixas,
)


def test_preco_teto_e_faixas_dy():
    # Dividendo anual R$ 3.00 -> DY alvo 6% (0.06) => preço-teto R$ 50.00
    assert calcular_preco_teto(3.0, 0.06) == pytest.approx(50.0)

    faixas = calcular_precos_teto_faixas(3.0, (0.06, 0.08, 0.10))
    assert faixas["6.0%"] == pytest.approx(50.0)
    assert faixas["8.0%"] == pytest.approx(37.5)
    assert faixas["10.0%"] == pytest.approx(30.0)


def test_avaliacao_barsi_completa_e_margem_teto():
    res = avaliar_barsi(
        BarsiInput(
            ticker="TAEE11",
            preco_atual=36.0,
            dividendo_anual_projetado=3.24,  # 9% DY no preço atual
            dividendo_medio_historico=3.00,
            payout=0.70,
            anos_proventos_consistente=10,
            divida_liq_ebitda=2.2,
            roe=0.18,
            dy_alvo=0.06,  # Preço-teto = 3.24 / 0.06 = 54.00 (+50% de margem)
            data_base="2026-12-04",
            fonte_dados="RI / B3",
            periodo_referencia="2026-3T",
        )
    )
    assert res.preco_teto == pytest.approx(54.0)
    assert res.margem_preco_teto == pytest.approx(0.50)
    assert res.indicadores["dy_atual"] == pytest.approx(0.09)
    assert res.classificacao == "Forte foco em renda Barsi"
    assert res.dados_ausentes == []


def test_dados_ausentes_permanecem_none_sem_virar_zero():
    res = avaliar_barsi(
        BarsiInput(
            ticker="VALE3",
            preco_atual=60.0,
            dividendo_anual_projetado=None,
            dividendo_medio_historico=None,
            payout=None,
            anos_proventos_consistente=None,
        )
    )
    assert res.preco_teto is None
    assert res.margem_preco_teto is None
    assert res.indicadores["dy_atual"] is None
    assert res.indicadores["payout"] is None
    assert res.classificacao == "Dados insuficientes"
    assert "payout" in res.dados_ausentes