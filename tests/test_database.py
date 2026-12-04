import pytest
from core.database import (
    get_connection,
    init_db,
    salvar_ativo_com_log,
    buscar_ativos,
    listar_setores,
)


@pytest.fixture
def db_conn(tmp_path):
    test_db = tmp_path / "test_investor.db"
    conn = get_connection(test_db)
    init_db(conn)
    yield conn
    conn.close()


def test_cadastro_unico_itsa4_e_bbas3(db_conn):
    id_itsa_1 = salvar_ativo_com_log(
        db_conn,
        ticker="itsa4",
        nome="Itausa S.A.",
        classe="Acao",
        setor="Holdings",
        link_ri="https://ri.itausa.com.br",
    )
    id_bbas_1 = salvar_ativo_com_log(
        db_conn,
        ticker="BBAS3",
        nome="Banco do Brasil S.A.",
        classe="Acao",
        setor="Bancos",
        link_ri="https://ri.bb.com.br",
    )

    # Reenvia ITSA4 e BBAS3 com alterações para testar atualização sem duplicidade
    id_itsa_2 = salvar_ativo_com_log(
        db_conn,
        ticker=" ITSA4 ",
        nome="Itaúsa S.A.",
        classe="Acao",
        setor="Holdings",
        segmento="Novo Mercado",
    )
    id_bbas_2 = salvar_ativo_com_log(
        db_conn,
        ticker="bbas3",
        nome="Banco do Brasil S.A.",
        classe="Acao",
        setor="Bancos",
        segmento="Novo Mercado",
    )

    assert id_itsa_1 == id_itsa_2
    assert id_bbas_1 == id_bbas_2

    todos = buscar_ativos(db_conn)
    tickers = [row["ticker"] for row in todos]
    assert tickers == ["BBAS3", "ITSA4"]
    assert len(todos) == 2

    # Verifica se os 4 eventos ficaram registrados no histórico
    logs = db_conn.execute("SELECT COUNT(*) AS total FROM historico_atualizacoes").fetchone()
    assert logs["total"] == 4


def test_pesquisa_e_filtros(db_conn):
    salvar_ativo_com_log(db_conn, "ITSA4", "Itaúsa S.A.", "Acao", setor="Holdings")
    salvar_ativo_com_log(db_conn, "BBAS3", "Banco do Brasil S.A.", "Acao", setor="Bancos")
    salvar_ativo_com_log(db_conn, "HGLG11", "CSHG Logística", "FII", setor="Logística")

    assert len(buscar_ativos(db_conn, termo="bbas")) == 1
    assert len(buscar_ativos(db_conn, termo="itaúsa")) == 1
    assert len(buscar_ativos(db_conn, setor="Bancos")) == 1
    assert len(buscar_ativos(db_conn, classe="FII")) == 1

    setores = listar_setores(db_conn)
    assert setores == ["Todos", "Bancos", "Holdings", "Logística"]


def test_validacao_campos_obrigatorios(db_conn):
    with pytest.raises(ValueError):
        salvar_ativo_com_log(db_conn, ticker="", nome="Empresa Teste")

    with pytest.raises(ValueError):
        salvar_ativo_com_log(db_conn, ticker="PETR4", nome="   ")