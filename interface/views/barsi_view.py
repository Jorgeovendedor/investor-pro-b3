from __future__ import annotations

import sqlite3
import customtkinter as ctk

from analysis.barsi.engine import BarsiInput, BarsiResult, avaliar_barsi
from config import BARSI_WEIGHTS_V1
from interface.components.kpi_panel import (
    IndicatorTable,
    KpiCard,
    PillarBreakdownCard,
    StatusBadge,
)


def _fmt_moeda(v: float | None) -> str:
    if v is None:
        return "N/D"
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_pct(v: float | None) -> str:
    if v is None:
        return "N/D"
    return f"{v * 100.0:,.2f}%".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_mult(v: float | None) -> str:
    if v is None:
        return "N/D"
    return f"{v:,.2f}x".replace(",", "X").replace(".", ",").replace("X", ".")


class BarsiView(ctk.CTkFrame):
    """Painel visual de indicadores de renda e dividendos (Motor Barsi)."""

    def __init__(self, master, conn: sqlite3.Connection, **kwargs):
        super().__init__(master, **kwargs)
        self.conn = conn
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        barra = ctk.CTkFrame(self, corner_radius=10, border_width=1, border_color="#CBD5E1")
        barra.grid(row=0, column=0, padx=16, pady=(14, 8), sticky="ew")
        barra.grid_columnconfigure(4, weight=1)

        ctk.CTkLabel(
            barra,
            text="PAINEL BARSI · RENDA PASSIVA & PREÇO-TETO",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=6, padx=12, pady=(10, 6), sticky="w")

        self.combo_ticker = ctk.CTkComboBox(barra, values=self._listar_tickers(), width=130)
        self.combo_ticker.grid(row=1, column=0, padx=(12, 6), pady=(0, 10), sticky="w")

        ctk.CTkLabel(barra, text="DY Alvo (%):", font=ctk.CTkFont(size=11, weight="bold")).grid(
            row=1, column=1, padx=(8, 4), pady=(0, 10), sticky="w"
        )
        self.entry_dy_alvo = ctk.CTkEntry(barra, width=65)
        self.entry_dy_alvo.insert(0, "6.0")
        self.entry_dy_alvo.grid(row=1, column=2, padx=(0, 6), pady=(0, 10), sticky="w")

        self.btn_analisar = ctk.CTkButton(
            barra,
            text="Calcular Preço-Teto",
            width=150,
            command=self.executar_painel,
        )
        self.btn_analisar.grid(row=1, column=3, padx=6, pady=(0, 10), sticky="w")

        self.lbl_meta = ctk.CTkLabel(
            barra,
            text="Data-base: N/D | Fonte: N/D",
            font=ctk.CTkFont(size=11),
            text_color="#475569",
            anchor="w",
        )
        self.lbl_meta.grid(row=1, column=4, padx=10, pady=(0, 10), sticky="ew")

        self.badge_classificacao = StatusBadge(barra, texto="Aguardando ativo", nivel="insuficiente")
        self.badge_classificacao.grid(row=1, column=5, padx=(6, 12), pady=(0, 10), sticky="e")

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)

        grid_kpis = ctk.CTkFrame(self.scroll, fg_color="transparent")
        grid_kpis.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        for c in range(4):
            grid_kpis.grid_columnconfigure(c, weight=1)

        self.kpi_teto = KpiCard(grid_kpis, "Preço-Teto Barsi", "N/D", "Cotação: N/D")
        self.kpi_teto.grid(row=0, column=0, padx=(4, 6), sticky="nsew")

        self.kpi_margem = KpiCard(grid_kpis, "Margem até o Teto", "N/D", "Faixas: 6% · 8% · 10%")
        self.kpi_margem.grid(row=0, column=1, padx=6, sticky="nsew")

        self.kpi_dy = KpiCard(grid_kpis, "DY Atual  ·  DY Médio", "N/D", "Proventos por ação")
        self.kpi_dy.grid(row=0, column=2, padx=6, sticky="nsew")

        self.kpi_score = KpiCard(grid_kpis, "Pontuação Barsi", "0.0 / 0.0", "Aproveitamento: N/D")
        self.kpi_score.grid(row=0, column=3, padx=(6, 4), sticky="nsew")

        corpo = ctk.CTkFrame(self.scroll, fg_color="transparent")
        corpo.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        corpo.grid_columnconfigure(0, weight=3)
        corpo.grid_columnconfigure(1, weight=2)

        self.tabela_indicadores = IndicatorTable(corpo, "Indicadores de Proventos & Sustentabilidade")
        self.tabela_indicadores.grid(row=0, column=0, padx=(4, 6), sticky="nsew")

        coluna_dir = ctk.CTkFrame(corpo, fg_color="transparent")
        coluna_dir.grid(row=0, column=1, padx=(6, 4), sticky="nsew")
        coluna_dir.grid_columnconfigure(0, weight=1)

        self.card_pilares = PillarBreakdownCard(coluna_dir, "Pontuação por Pilar Barsi")
        self.card_pilares.grid(row=0, column=0, pady=(0, 8), sticky="ew")

        card_pesos = ctk.CTkFrame(coluna_dir, corner_radius=10, border_width=1, border_color="#CBD5E1")
        card_pesos.grid(row=1, column=0, sticky="ew")
        card_pesos.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card_pesos,
            text="Pesos Editáveis dos Pilares",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=12, pady=(10, 6), sticky="w")

        self._entries_pesos: dict[str, ctk.CTkEntry] = {}
        rotulos_pesos = [
            ("consistencia_proventos", "Consistência Proventos"),
            ("dividend_yield", "Dividend Yield"),
            ("sustentabilidade_payout", "Sustentabilidade / Payout"),
            ("margem_preco_teto", "Margem Preço-Teto"),
        ]
        for idx, (chave, rotulo) in enumerate(rotulos_pesos, start=1):
            ctk.CTkLabel(card_pesos, text=rotulo, font=ctk.CTkFont(size=11)).grid(
                row=idx, column=0, padx=(12, 6), pady=3, sticky="w"
            )
            ent = ctk.CTkEntry(card_pesos, width=70)
            ent.insert(0, str(BARSI_WEIGHTS_V1.get(chave, 0.0)))
            ent.grid(row=idx, column=1, padx=(6, 12), pady=3, sticky="e")
            self._entries_pesos[chave] = ent

        card_notas = ctk.CTkFrame(self.scroll, corner_radius=10, border_width=1, border_color="#CBD5E1")
        card_notas.grid(row=2, column=0, padx=4, pady=(0, 6), sticky="ew")
        card_notas.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card_notas,
            text="Diagnóstico de Renda, Dados Ausentes e Alertas",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=0, padx=12, pady=(10, 4), sticky="w")

        self.txt_diagnostico = ctk.CTkTextbox(card_notas, height=130)
        self.txt_diagnostico.grid(row=1, column=0, padx=12, pady=(0, 10), sticky="ew")

        tickers = self._listar_tickers()
        if tickers:
            self.combo_ticker.set(tickers[0])
            self.executar_painel()

    def _listar_tickers(self) -> list[str]:
        try:
            rows = self.conn.execute("SELECT ticker FROM ativos ORDER BY ticker ASC").fetchall()
            return [str(r[0]).strip().upper() for r in rows if r and r[0]]
        except sqlite3.OperationalError:
            return []

    def _ler_dy_alvo(self) -> float:
        try:
            val_pct = float(self.entry_dy_alvo.get().replace(",", ".").strip())
            if val_pct > 0:
                return round(val_pct / 100.0, 4)
        except ValueError:
            pass
        self.entry_dy_alvo.delete(0, "end")
        self.entry_dy_alvo.insert(0, "6.0")
        return 0.06

    def _ler_pesos_interface(self) -> dict[str, float]:
        pesos: dict[str, float] = {}
        for chave, entry in self._entries_pesos.items():
            try:
                pesos[chave] = max(0.0, float(entry.get().replace(",", ".").strip()))
            except ValueError:
                pesos[chave] = float(BARSI_WEIGHTS_V1.get(chave, 0.0))
        return pesos

    def _montar_input_sqlite(self, ticker: str, dy_alvo: float) -> BarsiInput:
        preco_atual = None
        data_base = ""
        fonte_dados = "SQLite"
        fund: dict = {}
        div_12m: float | None = None
        div_medio_hist: float | None = None

        try:
            r_cot = self.conn.execute(
                "SELECT fechamento, data FROM cotacoes WHERE UPPER(ticker) = ? ORDER BY data DESC LIMIT 1",
                (ticker,),
            ).fetchone()
            if r_cot:
                preco_atual = r_cot[0]
                data_base = str(r_cot[1] or "")
        except sqlite3.OperationalError:
            pass

        try:
            r_fund = self.conn.execute(
                "SELECT * FROM fundamentos WHERE UPPER(ticker) = ? ORDER BY ROWID DESC LIMIT 1",
                (ticker,),
            ).fetchone()
            if r_fund and hasattr(r_fund, "keys"):
                fund = dict(r_fund)
                fonte_dados = str(fund.get("fonte") or fonte_dados)
                data_base = str(fund.get("data_base") or data_base)
        except sqlite3.OperationalError:
            pass

        try:
            rows_prov = self.conn.execute(
                """
                SELECT strftime('%Y', data_com) AS ano, SUM(valor) AS total_ano
                FROM proventos
                WHERE UPPER(ticker) = ? AND valor > 0
                GROUP BY ano
                ORDER BY ano DESC
                LIMIT 5
                """,
                (ticker,),
            ).fetchall()
            if rows_prov:
                totais = [float(r[1]) for r in rows_prov if r[1] is not None and float(r[1]) > 0]
                if totais:
                    div_12m = round(totais[0], 4)
                    div_medio_hist = round(sum(totais) / len(totais), 4)
        except sqlite3.OperationalError:
            pass

        return BarsiInput(
            ticker=ticker,
            preco_atual=preco_atual if preco_atual is not None else fund.get("preco_atual"),
            dividendo_anual_projetado=fund.get("dividendo_anual_projetado") or div_12m,
            dividendo_medio_historico=fund.get("dividendo_medio_historico") or div_medio_hist,
            dy_atual=fund.get("dy_atual"),
            dy_historico_medio=fund.get("dy_historico_medio"),
            payout=fund.get("payout"),
            anos_proventos_consistente=fund.get("anos_proventos_consistente"),
            divida_liq_ebitda=fund.get("divida_liq_ebitda") if "divida_liq_ebitda" in fund else fund.get("divida_liquida_ebitda"),
            roe=fund.get("roe"),
            dy_alvo=dy_alvo,
            data_base=data_base,
            fonte_dados=fonte_dados,
        )

    def executar_painel(self) -> None:
        tickers_atualizados = self._listar_tickers()
        if tickers_atualizados:
            self.combo_ticker.configure(values=tickers_atualizados)

        ticker = self.combo_ticker.get().strip().upper()
        if not ticker:
            return

        dy_alvo = self._ler_dy_alvo()
        entrada = self._montar_input_sqlite(ticker, dy_alvo=dy_alvo)
        resultado: BarsiResult = avaliar_barsi(entrada, pesos=self._ler_pesos_interface())
        self._renderizar_resultado(resultado)

    def _renderizar_resultado(self, res: BarsiResult) -> None:
        dy_alvo = float(res.meta.get("dy_alvo", 0.06))
        self.lbl_meta.configure(
            text=f"DY Alvo: {dy_alvo * 100:.1f}% | Data-base: {res.data_base or 'N/D'} | Fonte: {res.fonte_dados or 'N/D'}"
        )

        if res.pontuacao_maxima_avaliada == 0:
            nivel_geral = "insuficiente"
        elif (res.pontuacao_total / res.pontuacao_maxima_avaliada) >= 0.75:
            nivel_geral = "favoravel"
        elif (res.pontuacao_total / res.pontuacao_maxima_avaliada) >= 0.50:
            nivel_geral = "atencao"
        else:
            nivel_geral = "desfavoravel"
        self.badge_classificacao.atualizar(res.classificacao, nivel_geral)

        ind = res.indicadores
        preco = ind.get("preco_atual")

        if res.preco_teto is None:
            self.kpi_teto.atualizar("N/D", f"Cotação: {_fmt_moeda(preco)}", "Dados insuficientes", "insuficiente")
        elif preco is not None and preco <= res.preco_teto:
            self.kpi_teto.atualizar(
                _fmt_moeda(res.preco_teto),
                f"Cotação atual: {_fmt_moeda(preco)}",
                "Abaixo do Preço-Teto",
                "favoravel",
            )
        else:
            self.kpi_teto.atualizar(
                _fmt_moeda(res.preco_teto),
                f"Cotação atual: {_fmt_moeda(preco)}",
                "Acima do Teto" if preco is not None else "Sem cotação",
                "desfavoravel" if preco is not None else "insuficiente",
            )

        faixas_txt = " · ".join(
            f"{k}: {_fmt_moeda(v)}" for k, v in res.precos_teto_faixas.items()
        ) or "Faixas: N/D"
        if res.margem_preco_teto is None:
            self.kpi_margem.atualizar("N/D", faixas_txt, "Dados insuficientes", "insuficiente")
        else:
            m_nivel = "favoravel" if res.margem_preco_teto >= 0.15 else ("atencao" if res.margem_preco_teto >= 0 else "desfavoravel")
            m_badge = "Margem >= 15%" if res.margem_preco_teto >= 0.15 else ("Dentro do teto" if res.margem_preco_teto >= 0 else "Acima do teto")
            self.kpi_margem.atualizar(
                _fmt_pct(res.margem_preco_teto),
                faixas_txt,
                m_badge,
                m_nivel,
            )

        dy_a, dy_h = ind.get("dy_atual"), ind.get("dy_historico_medio")
        if dy_a is None and dy_h is None:
            self.kpi_dy.atualizar("N/D", f"Meta DY: {dy_alvo * 100:.1f}%", "Dados insuficientes", "insuficiente")
        else:
            dy_ok = (dy_a is not None and dy_a >= dy_alvo) or (dy_h is not None and dy_h >= dy_alvo)
            self.kpi_dy.atualizar(
                f"{_fmt_pct(dy_a)} · {_fmt_pct(dy_h)}",
                f"DY Atual · DY Médio (meta {dy_alvo * 100:.1f}%)",
                "Atinge DY-alvo" if dy_ok else "Abaixo DY-alvo",
                "favoravel" if dy_ok else "atencao",
            )

        if res.pontuacao_maxima_avaliada > 0:
            aprov = (res.pontuacao_total / res.pontuacao_maxima_avaliada) * 100.0
            self.kpi_score.atualizar(
                f"{res.pontuacao_total:.1f} / {res.pontuacao_maxima_avaliada:.1f}",
                f"Aproveitamento: {aprov:.1f}%",
                res.classificacao,
                nivel_geral,
            )
        else:
            self.kpi_score.atualizar("0.0 / 0.0", "Sem pilares avaliados", "Dados insuficientes", "insuficiente")

        def _linha(nome: str, valor: float | None, fmt: str, ref: str, ok_fn) -> tuple[str, str, str, str, str]:
            if valor is None:
                return (nome, "N/D", ref, "Insuficiente", "insuficiente")
            ok = ok_fn(valor)
            return (nome, fmt, ref, "Favorável" if ok else "Atenção", "favoravel" if ok else "atencao")

        linhas = [
            _linha("Dividendo Anual Projetado", ind.get("dividendo_anual_projetado"), _fmt_moeda(ind.get("dividendo_anual_projetado")), "> R$ 0,00", lambda x: x > 0),
            _linha("Dividendo Médio Histórico", ind.get("dividendo_medio_historico"), _fmt_moeda(ind.get("dividendo_medio_historico")), "> R$ 0,00", lambda x: x > 0),
            _linha("DY Atual", dy_a, _fmt_pct(dy_a), f">= {dy_alvo * 100:.1f}%", lambda x: x >= dy_alvo),
            _linha("DY Histórico Médio", dy_h, _fmt_pct(dy_h), f">= {dy_alvo * 100:.1f}%", lambda x: x >= dy_alvo),
            _linha("Payout", ind.get("payout"), _fmt_pct(ind.get("payout")), "0% < Payout <= 75%", lambda x: 0 < x <= 0.75),
            _linha("Dívida Líq. / EBITDA", ind.get("divida_liq_ebitda"), _fmt_mult(ind.get("divida_liq_ebitda")), "<= 2,50x", lambda x: x <= 2.5),
            _linha("ROE", ind.get("roe"), _fmt_pct(ind.get("roe")), ">= 12,0%", lambda x: x >= 0.12),
        ]
        self.tabela_indicadores.set_linhas(linhas)

        pesos_used = res.meta.get("pesos_utilizados", {})
        pilares_ui = [
            ("Consistência de Proventos", res.pontuacoes.get("consistencia_proventos", 0.0), float(pesos_used.get("consistencia_proventos", 0.0))),
            ("Dividend Yield", res.pontuacoes.get("dividend_yield", 0.0), float(pesos_used.get("dividend_yield", 0.0))),
            ("Sustentabilidade / Payout", res.pontuacoes.get("sustentabilidade_payout", 0.0), float(pesos_used.get("sustentabilidade_payout", 0.0))),
            ("Margem Preço-Teto", res.pontuacoes.get("margem_preco_teto", 0.0), float(pesos_used.get("margem_preco_teto", 0.0))),
        ]
        self.card_pilares.set_pilares(pilares_ui)

        blocos: list[str] = ["JUSTIFICATIVAS:"]
        blocos.extend(f"• {j}" for j in res.justificativas)
        if res.dados_ausentes:
            blocos.append("")
            blocos.append(f"DADOS AUSENTES ({len(res.dados_ausentes)}): {', '.join(res.dados_ausentes)}")
        blocos.append("")
        blocos.append("ALERTAS:")
        blocos.extend(f"• {a}" for a in res.alertas)

        self.txt_diagnostico.delete("1.0", "end")
        self.txt_diagnostico.insert("1.0", "\n".join(blocos))
