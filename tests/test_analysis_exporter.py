import csv
from core.database import get_connection, init_db, salvar_ativo_com_log
from analysis.exporter import exportar_analises_csv


def test_exportar_analises_csv_gera_arquivo(tmp_path):
    conn = get_connection(tmp_path / "analise_exp.db")
    init_db(conn)
    salvar_ativo_com_log(conn, "BBAS3", "Banco do Brasil S.A.", "Acao", setor="Financeiro")

    saida = exportar_analises_csv(conn, tmp_path / "analises.csv")
    assert saida.exists()
    with saida.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert rows[0]["ticker"] == "BBAS3"
    conn.close()