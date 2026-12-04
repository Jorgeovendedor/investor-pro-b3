import math
import pytest

from analysis.graham.engine import (
    GrahamInput,
    avaliar_graham,
    calcular_numero_graham,
    calcular_margem_seguranca,
)


def test_calculo_numero_graham_e_margem_seguranca():
    # sqrt(22.5 * 4.0 * 10.0) = sqrt(900) = 30.0
    vi = calcular_numero_graham(lpa=4.0, vpa=10.0)
    assert vi == pytest.approx(30.0)

    # Preço atual 24.0 -> margem de segurança de (30 - 24) / 24 = 0.25 (25%)
    ms = calcular_margem_seguranca(preco_atual=24.0, numero_graham=vi)
    assert ms == pytest.approx(0.25)


@pytest.mark.parametrize("lpa,vpa", [
    (None, 10.0),
    (4.0, None),
    (0.0, 10.0),
    (-2.5, 10.0),
    (4.0, -1.0),
    (math.nan, 10.0),
])
def test_nao_calcula_graham_quando_lpa_ou_vpa_invalido(lpa, vpa):
    assert calcular_numero_graham(lpa=lpa, vpa=vpa) is None

    res = avaliar_graham(
        GrahamInput(
            ticker="PETR4",
            setor="Petróleo, Gás e Biocombustíveis",
            preco_atual=35.0,
            lpa=lpa,
            vpa=vpa,
            data_base="2026-12-04",
            fonte_dados="CVM",
            periodo_referencia="2026-3T",
        )
    )
    assert res.numero_graham is None
    assert res.margem_seguranca is None


def test_banco_nao_usa_regras_industriais_e_mantem_ausentes_como_none():
    res = avaliar_graham(
        GrahamInput(
            ticker="BBAS3",
            setor="Bancos",
            preco_atual=26.0,
            lpa=6.5,
            vpa=31.0,
            roe=0.21,
            liquidez_corrente=None,
            divida_liq_ebitda=None,
            anos_lucro_consistente=10,
            anos_proventos_consistente=10,
            tendencia_tecnica_positiva=True,
            data_base="2026-12-04",
            fonte_dados="CVM",
            periodo_referencia="2026-3T",
        )
    )
    assert res.meta["setor_bancario"] is True
    assert res.indicadores["liquidez_corrente"] is None
    assert res.indicadores["divida_liq_ebitda"] is None
    assert res.pontuacoes["saude_financeira"] == 25.0
    assert "liquidez_corrente" not in res.dados_ausentes
    assert "divida_liq_ebitda" not in res.dados_ausentes
    assert res.classificacao == "Destaque em triagem Graham"