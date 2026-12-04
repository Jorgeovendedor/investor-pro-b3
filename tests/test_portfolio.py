import csv
import pytest

from core.database import get_connection, init_db
from core.portfolio_repository import (
    COLUNAS_CSV_MOVIMENTACOES,
    calcular_posicoes,
    gerar_arquivo_modelo_csv,
    importar_movimentacoes_csv,
)


def test_gerar_e_importar_modelo_csv_carteira(tmp_path):
    conn = get_connection(tmp_path / "carteira.db")
    init_db(conn)

    modelo_path = gerar_arquivo_modelo_csv(tmp_path / "modelo_movimentacoes_carteira.csv")
    assert modelo_path.exists()

    with modelo_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == COLUNAS_CSV_MOVIMENTACOES

    resumo = importar_movimentacoes_csv(conn, modelo_path)
    assert resumo.importados == 2
    assert resumo.ignorados == 0
    assert not resumo.erros

    posicoes = calcular_posicoes(conn)
    bbas = posicoes["BBAS3"]
    assert bbas.quantidade == pytest.approx(150.0)
    # Compras: (100*26.50 + 0.20) + (50*27.10 + 0.10) = 2650.20 + 1355.10 = 4005.30 / 150 = 26.702
    assert bbas.custo_total == pytest.approx(4005.30)
    assert bbas.preco_medio == pytest.approx(26.702)
    conn.close()