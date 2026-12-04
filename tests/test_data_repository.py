import pytest
from core.database import get_connection, init_db, salvar_ativo_com_log
from core.data_repository import (
    registrar_cotacao,
    registrar_fundamentos,
    registrar_provento,
    obter_ultimo_fundamento,
    obter_ultima_cotacao,
    listar_historico_fundamentos,
    listar_proventos,
)


@pytest.fixture
def db_conn(tmp_path):
    conn = get_connection(tmp_path / "test_fase2.db")
    init_db(conn)
    salvar_ativo_com_log(conn, "BBAS3", "Banco do Brasil S.A.", "Acao", setor="Bancos")
    salvar_ativo_com_log(conn, "ITSA4", "Itaúsa S.A.", "Acao", setor="Holdings")
    yield conn
    conn.close()


def test_preserva_historico_fundamentos_e_dados_ausentes_como_none(db_conn):
    # Primeiro registro (3T2026) — liquidez_corrente e divida_liq_ebitda ausentes (banco)
    registrar_fundamentos(
        db_conn,
        ticker="BBAS3",
        periodo_ref="2026-3T",
        fonte="CVM / ITR",
        lpa=6.45,
        vpa=31.20,
        roe=0.21,
        liquidez_corrente=None,
        divida_liq_ebitda=float("nan"),
    )

    # Segundo registro (4T2026) — não deve apagar o 3T2026
    registrar_fundamentos(
        db_conn,
        ticker="BBAS3",
        periodo_ref="2026-4T",
        fonte="CVM / DFP",
        lpa=6.80,
        vpa=32.50,
        roe=0.22,
    )

    historico = listar_historico_fundamentos(db_conn, "BBAS3")
    assert len(historico) == 2

    mais_recente = obter_ultimo_fundamento(db_conn, "BBAS3")
    assert mais_recente["periodo_ref"] == "2026-4T"
    assert mais_recente["lpa"] == 6.80

    # Verifica que o registro anterior manteve None (nunca 0.0)
    anterior = historico[1]
    assert anterior["periodo_ref"] == "2026-3T"
    assert anterior["liquidez_corrente"] is None
    assert anterior["divida_liq_ebitda"] is None


def test_cotacoes_e_proventos_com_rastreabilidade(db_conn):
    registrar_cotacao(
        db_conn,
        ticker="ITSA4",
        data_ref="2026-12-03",
        fechamento=10.45,
        fonte="B3 / Cotahist",
    )
    registrar_cotacao(
        db_conn,
        ticker="ITSA4",
        data_ref="2026-12-04",
        fechamento=10.60,
        fonte="yfinance",
    )

    ultima = obter_ultima_cotacao(db_conn, "ITSA4")
    assert ultima["fechamento"] == 10.60
    assert ultima["fonte"] == "yfinance"

    registrar_provento(
        db_conn,
        ticker="ITSA4",
        tipo="jcp",
        valor=0.235,
        data_com="2026-11-20",
        data_pagamento="2026-12-15",
        fonte="RI Itaúsa",
    )
    proventos = listar_proventos(db_conn, "ITSA4")
    assert len(proventos) == 1
    assert proventos[0]["tipo"] == "JCP"
    assert proventos[0]["fonte"] == "RI Itaúsa"


def test_falha_sem_fonte_ou_ativo_inexistente(db_conn):
    with pytest.raises(ValueError):
        registrar_cotacao(db_conn, "BBAS3", "2026-12-04", 28.50, fonte="")

    with pytest.raises(ValueError):
        registrar_cotacao(db_conn, "XXXX3", "2026-12-04", 10.00, fonte="B3")