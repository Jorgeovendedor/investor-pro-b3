import pytest

from analysis.service import executar_analise_ativo
from core.data_repository import (
    registrar_cotacao,
    registrar_fundamentos,
    registrar_provento,
)
from core.database import get_connection, init_db, salvar_ativo_com_log


@pytest.fixture
def conn_com_dados(tmp_path):
    conn = get_connection(tmp_path / "test_service.db")
    init_db(conn)
    salvar_ativo_com_log(conn, "BBAS3", "Banco do Brasil S.A.", "Acao", setor="Bancos")
    registrar_cotacao(conn, "BBAS3", "2026-12-04", 26.0, fonte="B3")
    registrar_fundamentos(
        conn,
        ticker="BBAS3",
        periodo_ref="2026-3T",
        fonte="CVM",
        lpa=6.5,
        vpa=31.0,
        roe=0.21,
        payout=0.45,
        liquidez_corrente=None,
        divida_liq_ebitda=None,
    )
    registrar_provento(
        conn,
        ticker="BBAS3",
        tipo="DIVIDENDO",
        valor=2.60,
        data_pagamento="2026-11-25",
        fonte="RI",
    )
    yield conn
    conn.close()


def test_executar_analise_ativo_graham_e_barsi(conn_com_dados):
    res = executar_analise_ativo(conn_com_dados, "BBAS3", dy_alvo=0.06)
    assert res.ticker == "BBAS3"
    assert res.graham.numero_graham is not None
    assert res.graham.indicadores["liquidez_corrente"] is None
    assert res.barsi.preco_teto is not None
    assert res.barsi.indicadores["payout"] == pytest.approx(0.45)