from core.data_repository import registrar_cotacao
from core.database import get_connection, init_db, salvar_ativo_com_log
from options.strategy import analisar_lancamento_coberto, payoff_opcao_europeia
from portfolio.dividends import (
    listar_dividendos_recebidos,
    registrar_dividendo_recebido,
    total_dividendos_por_ticker,
)
from reports.excel_exporter import exportar_relatorio_excel
from sync.manager import (
    listar_historico_avaliacoes,
    recalcular_lote_e_registrar,
    sincronizar_relatorios_csv,
)


def test_fases_6_e_7_fluxo_completo(tmp_path):
    conn = get_connection(tmp_path / "final.db")
    init_db(conn)
    salvar_ativo_com_log(conn, "ITSA4", "Itausa S.A.", "Acao", setor="Financeiro")
    registrar_cotacao(
        conn,
        ticker="ITSA4",
        data_ref="2026-12-04",
        fechamento=10.20,
        fonte="teste",
        coletado_em="2026-12-04T15:00:00+00:00",
    )

    res_lote = recalcular_lote_e_registrar(conn)
    assert res_lote["processados"] == 1
    assert len(listar_historico_avaliacoes(conn, "ITSA4")) == 1

    registrar_dividendo_recebido(conn, "ITSA4", "2026-12-02", 85.50, tipo="JCP")
    assert total_dividendos_por_ticker(conn)["ITSA4"] == 85.50
    assert len(listar_dividendos_recebidos(conn, "ITSA4")) == 1

    sync_files = sincronizar_relatorios_csv(conn, tmp_path / "sync_out")
    assert sync_files["analises_csv"].exists()
    assert sync_files["carteira_csv"].exists()

    xlsx_path = exportar_relatorio_excel(conn, tmp_path / "relatorio_investor_pro.xlsx")
    assert xlsx_path.exists()

    lc = analisar_lancamento_coberto("ITSA4", preco_acao=10.20, strike=10.80, premio_opcao=0.35)
    assert lc.custo_liquido_unitario == 9.85
    assert payoff_opcao_europeia(11.00, strike=10.80, premio=0.35, tipo="CALL", posicao="VENDIDA") == 0.15

    conn.close()