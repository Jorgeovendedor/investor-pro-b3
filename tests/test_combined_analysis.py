from analysis.combined import avaliar_ativo_combinado, gerar_ranking_combinado
from core.data_repository import registrar_cotacao
from core.database import get_connection, init_db, salvar_ativo_com_log


def test_avaliacao_combinada_e_ranking(tmp_path):
    conn = get_connection(tmp_path / "comb.db")
    init_db(conn)
    salvar_ativo_com_log(conn, "ITSA4", "Itausa S.A.", "Acao", setor="Financeiro")
    salvar_ativo_com_log(conn, "BBAS3", "Banco do Brasil S.A.", "Acao", setor="Financeiro")

    registrar_cotacao(
        conn,
        ticker="ITSA4",
        data_ref="2026-12-01",
        fechamento=10.50,
        fonte="teste",
        coletado_em="2026-12-01T14:00:00+00:00",
    )

    item = avaliar_ativo_combinado(conn, "ITSA4")
    assert item.ticker == "ITSA4"
    assert 0.0 <= item.score_combinado <= 100.0
    assert item.classificacao

    ranking = gerar_ranking_combinado(conn)
    assert len(ranking) == 2
    assert ranking[0].score_combinado >= ranking[1].score_combinado
    conn.close()