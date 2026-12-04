import pytest

from core.data_repository import registrar_cotacao
from core.database import get_connection, init_db, salvar_ativo_com_log
from technical.indicators import (
    bandas_bollinger,
    calcular_atr,
    calcular_resumo_tecnico,
    calcular_vwap,
    media_movel_simples,
)


def test_medias_bollinger_atr_e_vwap():
    fechamentos = [10.0 + i * 0.5 for i in range(25)]
    assert media_movel_simples(fechamentos, 21) is not None
    assert media_movel_simples(fechamentos, 72) is None

    inf, mid, sup = bandas_bollinger(fechamentos, janela=20, desvio_mult=2.0)
    assert inf is not None and mid is not None and sup is not None
    assert inf < mid < sup

    candles = [
        {"maxima": 11.0 + i, "minima": 9.0 + i, "fechamento": 10.0 + i, "volume": 1000 * (i + 1)}
        for i in range(16)
    ]
    assert calcular_atr(candles, periodo=14) is not None
    assert calcular_vwap(candles) is not None


def test_resumo_tecnico_no_banco_e_dados_insuficientes(tmp_path):
    conn = get_connection(tmp_path / "tec.db")
    init_db(conn)
    salvar_ativo_com_log(conn, "ITSA4", "Itausa S.A.", "Acao", setor="Financeiro")

    for dia in range(1, 6):
        registrar_cotacao(
            conn,
            ticker="ITSA4",
            data_ref=f"2026-11-0{dia}",
            fechamento=10.0 + dia * 0.2,
            fonte="teste",
            coletado_em="2026-11-05T14:00:00+00:00",
        )

    resumo = calcular_resumo_tecnico(conn, "ITSA4")
    assert resumo.ultimo_fechamento == pytest.approx(11.0)
    assert resumo.media_21 is None
    assert resumo.media_72 is None
    assert resumo.atr_14 is None
    conn.close()