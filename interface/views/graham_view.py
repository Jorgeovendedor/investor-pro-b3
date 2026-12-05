from __future__ import annotations

import sqlite3
import customtkinter as ctk

from analysis.graham.engine import GrahamInput, GrahamResult, avaliar_graham
from config import GRAHAM_WEIGHTS_V1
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


def _fmt_pct(v: float | None, escala_100: bool = True) -> str:
    if v is None:
        return "N/D"
    val = v * 100.0 if escala_100 else v
    return f"{val:,.2f}%".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_mult(v: float | None) -> str:
    if v is None:
        return "N/D"
    return f"{v:,.2f}x".replace(",", "X").replace(".", ",").replace("X", ".")


class GrahamView(ctk.CTkFrame):
    """Painel visual de indicadores fundamentalistas (Motor Graham)."""

    def __init__(self, master, conn: sqlite3.Connection, **kwargs):
        super().__init__(master, **kwargs)
        self.conn = conn
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        barra = ctk.CTkFrame(self, corner_radius=10, border_width=1, border_color="#CBD5E1")
        barra.grid(row=0, column=0, padx=16, pady=(14, 8), sticky="ew")
        barra.grid_columnconfigure(2, weight=1)

        ctk.CTkLabel(
            barra,
            text="PAINEL GRAHAM · VALOR & MARGEM DE SEGURANÇA",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, columnspan=4, padx=12, pady=(10, 6), sticky="w")

        self.combo_ticker = ctk.CTkComboBox(barra, values=self._listar_tickers(), width=140)
        self.combo_ticker.grid(row=1, column=0, padx=(12, 6), pady=(0, 10), sticky="w")

        self.btn_analisar = ctk.CTkButton(
            barra,
            text="Executar Análise",
            width=140,
            command=self.executar_painel,
        )
        self.btn_analisar.grid(row=1, column=1, padx=6, pady=(0, 10), sticky="w")

        self.lbl_meta = ctk.CTkLabel(
            barra,
            text="Data-base: N/D | Fonte: N/D | Metodologia: 1.0.0",
            font=ctk.CTkFont(size=11),
            text_color="#475569",
            anchor="w",
        )
        self.lbl_meta.grid(row=1, column=2, padx=10, pady=(0, 10), sticky="ew")

        self.badge_classificacao = StatusBadge(barra, texto="Aguardando ativo", nivel="insuficiente")
        self.badge_classificacao.grid(row=1, column=3, padx=(6, 12), pady=(0, 10), sticky="e")

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)

        grid_kpis = ctk.CTkFrame(self.scroll, fg_color="transparent")
        grid_kpis.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        for c in range(4):
            grid_kpis.grid_columnconfigure(c, weight=1)

        self.kpi_vi = KpiCard(grid_kpis, "Número de Graham (VI)", "N/D", "Cotação: N/D")
        self.kpi_vi.grid(row=0, column=0, padx=(4, 6), sticky="nsew")

        self.kpi_margem = KpiCard(grid_kpis, "Margem de Segurança", "N/D", "Meta referência: >= 20,0%")
        self.kpi_margem.grid(row=0, column=1, padx=6, sticky="nsew")

        self.kpi_multiplos = KpiCard(grid_kpis, "P/L  ·  P/VP", "N/D", "Teto clássico: P/L<=15 · P/VP<=1,5")
        self.kpi_multiplos.grid(row=0, column=2, padx=6, sticky="nsew")

        self.kpi_score = KpiCard(grid_kpis, "Pontuação Graham", "0.0 / 0.0", "Aproveitamento: N/D")
        self.kpi_score.grid(row=0, column=3, padx=(6, 4), sticky="nsew")

        corpo = ctk.CTkFrame(self.scroll, fg_color="transparent")
        corpo.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        corpo.grid_columnconfigure(0, weight=3)
        corpo.grid_columnconfigure(1, weight=2)

        self.tabela_indicadores = IndicatorTable(corpo, "Indicadores Fundamentalistas")
        self.tabela_indicadores.grid(row=0, column=0, padx=(4, 6), sticky="nsew")

        coluna_dir = ctk.CTkFrame(corpo, fg_color="transparent")
        coluna_dir.grid(row=0, column=1, padx=(6, 4), sticky="nsew")
        coluna_dir.grid_columnconfigure(0, weight=1)

        self.card_pilares = PillarBreakdownCard(coluna_dir, "Pontuação por Pilar")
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
            ("saude_financeira", "Saúde Financeira"),
            ("valuation", "Valuation"),
            ("rentabilidade", "Rentabilidade"),
            ("historico_lucros_proventos", "Histórico Lucros/Prov."),
            ("tendencia_tecnica", "Tendência Técnica"),
        ]
        for idx, (chave, rotulo) in enumerate(rotulos_pesos, start=1):
            ctk.CTkLabel(card_pesos, text=rotulo, font=ctk.CTkFont(size=11)).grid(
                row=idx, column=0, padx=(12, 6), pady=3, sticky="w"
            )
            ent = ctk.CTkEntry(card_pesos, width=70)
            ent.insert(0, str(GRAHAM_WEIGHTS_V1.get(chave, 0.0)))
            ent.grid(row=idx, column=1, padx=(6, 12), pady=3, sticky="e")
            self._entries_pesos[chave] = ent

        card_notas = ctk.CTkFrame(self.scroll, corner_radius=10, border_width=1, border_color="#CBD5E1")
        card_notas.grid(row=2, column=0, padx=4, pady=(0, 6), sticky="ew")
        card_notas.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card_notas,
            text="Diagnóstico, Dados Ausentes e Alertas Metodológicos",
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

    def _ler_pesos_interface(self) -> dict[str, float]:
        pesos: dict[str, float] = {}
        for chave, entry in self._entries_pesos.items():
            try:
                pesos[chave] = max(0.0, float(entry.get().replace(",", ".").strip()))
            except ValueError:
                pesos[chave] = float(GRAHAM_WEIGHTS_V1.get(chave, 0.0))
        return pesos

    def _montar_input_sqlite(self, ticker: str) -> GrahamInput:
        setor = None
        preco_atual = None
        data_base = ""
        fonte_dados = "SQLite"
        fund: dict = {}

        try:
            r_ativo = self.conn.execute(
                "SELECT setor FROM ativos WHERE UPPER(ticker) = ? LIMIT 1",
                (ticker,),
            ).fetchone()
            if r_ativo:
                setor = r_ativo[0]
        except sqlite3.OperationalError:
            pass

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

        return GrahamInput(
            ticker=ticker,
            setor=setor,
            preco_atual=preco_atual if preco_atual is not None else fund.get("preco_atual"),
            lpa=fund.get("lpa"),
            vpa=fund.get("vpa"),
            pl=fund.get("pl"),
            p_vp=fund.get("p_vp") if "p_vp" in fund else fund.get("pvp"),
            roe=fund.get("roe"),
            roa=fund.get("roa"),
            liquidez_corrente=fund.get("liquidez_corrente"),
            divida_liq_ebitda=fund.get("divida_liq_ebitda") if "divida_liq_ebitda" in fund else fund.get("divida_liquida_ebitda"),
            anos_lucro_consistente=fund.get("anos_lucro_consistente"),
            anos_proventos_consistente=fund.get("anos_proventos_consistente"),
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

        entrada = self._montar_input_sqlite(ticker)
        resultado: GrahamResult = avaliar_graham(entrada, pesos=self._ler_pesos_interface())
        self._renderizar_resultado(resultado)

    def _renderizar_resultado(self, res: GrahamResult) -> None:
        self.lbl_meta.configure(
            text=f"Data-base: {res.data_base or 'N/D'} | Fonte: {res.fonte_dados or 'N/D'} | Metodologia: {res.versao_metodologia}"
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

        if res.numero_graham is None:
            self.kpi_vi.atualizar("N/D", f"Cotação: {_fmt_moeda(preco)}", "Dados insuficientes", "insuficiente")
        elif preco is not None and preco < res.numero_graham:
            self.kpi_vi.atualizar(
                _fmt_moeda(res.numero_graham),
                f"Cotação atual: {_fmt_moeda(preco)}",
                "Abaixo do VI",
                "favoravel",
            )
        else:
            self.kpi_vi.atualizar(
                _fmt_moeda(res.numero_graham),
                f"Cotação atual: {_fmt_moeda(preco)}",
                "Acima do VI" if preco is not None else "Sem cotação",
                "desfavoravel" if preco is not None else "insuficiente",
            )

        if res.margem_seguranca is None:
            self.kpi_margem.atualizar("N/D", "Meta referência: >= 20,0%", "Dados insuficientes", "insuficiente")
        else:
            ms_nivel = "favoravel" if res.margem_seguranca >= 0.20 else ("atencao" if res.margem_seguranca > 0 else "desfavoravel")
            ms_badge = "Margem >= 20%" if res.margem_seguranca >= 0.20 else ("Margem positiva" if res.margem_seguranca > 0 else "Sem desconto")
            self.kpi_margem.atualizar(
                _fmt_pct(res.margem_seguranca, escala_100=True),
                "Desconto sobre preço atual",
                ms_badge,
                ms_nivel,
            )

        pl_val, pvp_val = ind.get("pl"), ind.get("p_vp")
        if pl_val is None and pvp_val is None:
            self.kpi_multiplos.atualizar("N/D", "Teto clássico: P/L<=15 · P/VP<=1,5", "Dados insuficientes", "insuficiente")
        else:
            ok_mult = (pl_val is not None and 0 < pl_val <= 15.0) and (pvp_val is not None and 0 < pvp_val <= 1.5)
            self.kpi_multiplos.atualizar(
                f"{_fmt_mult(pl_val)} · {_fmt_mult(pvp_val)}",
                "P/L e P/VP observados",
                "Dentro do teto" if ok_mult else "Avaliar múltiplos",
                "favoravel" if ok_mult else "atencao",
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
            status_ok = ok_fn(valor)
            return (
                nome,
                fmt,
                ref,
                "Favorável" if status_ok else "Atenção",
                "favoravel" if status_ok else "atencao",
            )

        linhas = [
            _linha("LPA (Lucro por Ação)", ind.get("lpa"), _fmt_moeda(ind.get("lpa")), "> R$ 0,00", lambda x: x > 0),
            _linha("VPA (Valor Patrimonial)", ind.get("vpa"), _fmt_moeda(ind.get("vpa")), "> R$ 0,00", lambda x: x > 0),
            _linha("P/L", pl_val, _fmt_mult(pl_val), "0 < P/L <= 15,0x", lambda x: 0 < x <= 15.0),
            _linha("P/VP", pvp_val, _fmt_mult(pvp_val), "0 < P/VP <= 1,50x", lambda x: 0 < x <= 1.5),
            _linha("ROE", ind.get("roe"), _fmt_pct(ind.get("roe"), True), ">= 15,0%", lambda x: x >= 0.15),
            _linha("ROA", ind.get("roa"), _fmt_pct(ind.get("roa"), True), ">= 8,0%", lambda x: x >= 0.08),
            _linha("Liquidez Corrente", ind.get("liquidez_corrente"), _fmt_mult(ind.get("liquidez_corrente")), ">= 1,50x", lambda x: x >= 1.5),
            _linha("Dívida Líq. / EBITDA", ind.get("divida_liq_ebitda"), _fmt_mult(ind.get("divida_liq_ebitda")), "<= 2,00x", lambda x: x <= 2.0),
        ]
        self.tabela_indicadores.set_linhas(linhas)

        pesos_used = res.meta.get("pesos_utilizados", {})
        pilares_ui = [
            ("Saúde Financeira", res.pontuacoes.get("saude_financeira", 0.0), float(pesos_used.get("saude_financeira", 0.0))),
            ("Valuation", res.pontuacoes.get("valuation", 0.0), float(pesos_used.get("valuation", 0.0))),
            ("Rentabilidade", res.pontuacoes.get("rentabilidade", 0.0), float(pesos_used.get("rentabilidade", 0.0))),
            ("Histórico Lucros/Proventos", res.pontuacoes.get("historico_lucros_proventos", 0.0), float(pesos_used.get("historico_lucros_proventos", 0.0))),
            ("Tendência Técnica", res.pontuacoes.get("tendencia_tecnica", 0.0), float(pesos_used.get("tendencia_tecnica", 0.0))),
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
