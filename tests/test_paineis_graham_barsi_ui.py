from __future__ import annotations

import sqlite3
import customtkinter as ctk
import pytest

from interface.views.barsi_view import BarsiView
from interface.views.graham_view import GrahamView


def _criar_banco_teste() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE ativos (ticker TEXT PRIMARY KEY, nome TEXT, classe TEXT, setor TEXT)")
    conn.execute("CREATE TABLE cotacoes (ticker TEXT, data TEXT, fechamento REAL)")
    conn.execute(
        """
        CREATE TABLE fundamentos (
            ticker TEXT, data_base TEXT, fonte TEXT,
            lpa REAL, vpa REAL, pl REAL, p_vp REAL,
            roe REAL, roa REAL, liquidez_corrente REAL,
            divida_liq_ebitda REAL, anos_lucro_consistente INTEGER,
            anos_proventos_consistente INTEGER,
            dividendo_anual_projetado REAL, dividendo_medio_historico REAL,
            dy_atual REAL, dy_historico_medio REAL, payout REAL
        )
        """
    )
    conn.execute(
        "CREATE TABLE proventos (ticker TEXT, data_com TEXT, valor REAL)"
    )

    conn.execute(
        "INSERT INTO ativos VALUES ('ITSA4', 'Itausa', 'Acao', 'Financeiro')"
    )
    conn.execute(
        "INSERT INTO cotacoes VALUES ('ITSA4', '2026-12-01', 9.80)"
    )
    conn.execute(
        """
        INSERT INTO fundamentos VALUES (
            'ITSA4', '2026-12-01', 'SQLite',
            1.45, 8.20, 6.76, 1.20,
            0.17, 0.14, 1.40,
            0.80, 10, 10,
            0.85, 0.72, 0.086, 0.078, 0.55
        )
        """
    )
    conn.commit()
    return conn


def test_paineis_graham_e_barsi_executam_sem_erro():
    try:
        root = ctk.CTk()
    except Exception as exc:
        pytest.skip(f"Ambiente gráfico indisponível para Tk/CTk: {exc}")

    conn = _criar_banco_teste()
    try:
        graham_view = GrahamView(root, conn=conn)
        graham_view.pack(fill="both", expand=True)
        graham_view.executar_painel()
        assert "R$" in graham_view.kpi_vi.lbl_valor.cget("text")

        barsi_view = BarsiView(root, conn=conn)
        barsi_view.pack(fill="both", expand=True)
        barsi_view.entry_dy_alvo.delete(0, "end")
        barsi_view.entry_dy_alvo.insert(0, "8.0")
        barsi_view.executar_painel()
        assert "R$" in barsi_view.kpi_teto.lbl_valor.cget("text")
    finally:
        conn.close()
        root.destroy()