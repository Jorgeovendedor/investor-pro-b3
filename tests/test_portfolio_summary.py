import csv
import pytest

from core.data_repository import registrar_cotacao
from core.database import get_connection, init_db, salvar_ativo_com_log
from core.portfolio_repository import registrar_movimentacao
from portfolio.summary import exportar_resumo_carteira_csv, montar_resumo_carteira


def test_resumo_carteira_e_exportacao_csv(tmp_path):
    conn = get_connection(tmp_path / "resumo.db")
    init_db(conn)
    salvar_ativo_com_log(conn, "ITSA4", "Itausa S.A.", "Acao", setor="Financeiro")

    registrar_movimentacao(conn, "ITSA4", "COMPRA", 100, 10.00, "2026-10-01", taxas=0.0)
    registrar_cotacao(
        conn,
        ticker="ITSA4",
        data_ref="2026-12-04",
        fechamento=11.50,
        fonte="teste",
        coletado_em="2026-12-04T14:00:00+00:00",
    )

    resumo = montar_resumo_carteira(conn)
    assert len(resumo) == 1
    assert resumo[0].valor_atual == pytest.approx(1150.0)
    assert resumo[0].lucro_nao_realizado == pytest.approx(150.0)

    csv_out = exportar_resumo_carteira_csv(conn, tmp_path / "resumo.csv")
    assert csv_out.exists()
    with csv_out.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert rows[0]["ticker"] == "ITSA4"
    assert float(rows[0]["valor_atual"]) == pytest.approx(1150.0)
    conn.close()