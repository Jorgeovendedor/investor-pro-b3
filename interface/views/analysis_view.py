from __future__ import annotations

import sqlite3
import customtkinter as ctk

from analysis.service import executar_analise_ativo


def _fmt_moeda(valor: float | None) -> str:
    if valor is None:
        return "N/D (ausente)"
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_pct(valor: float | None) -> str:
    if valor is None:
        return "N/D (ausente)"
    return f"{valor * 100:.1f}%"


class AnalysisView(ctk.CTkFrame):
    """Tela de análise fundamentalista (Graham) e de renda passiva (Barsi)."""

    def __init__(self, master, conn: sqlite3.Connection, **kwargs):
        super().__init__(master, **kwargs)
        self.conn = conn

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)

        barra = ctk.CTkFrame(self)
        barra.grid(row=0, column=0, columnspan=2, padx=16, pady=(16, 8), sticky="ew")

        ctk.CTkLabel(barra, text="Ticker:").pack(side="left", padx=(12, 6), pady=10)
        self.entry_ticker = ctk.CTkEntry(barra, width=110, placeholder_text="Ex: BBAS3")
        self.entry_ticker.pack(side="left", padx=(0, 12), pady=10)

        ctk.CTkLabel(barra, text="DY Alvo (%):").pack(side="left", padx=(0, 6), pady=10)
        self.entry_dy = ctk.CTkEntry(barra, width=70)
        self.entry_dy.insert(0, "6.0")
        self.entry_dy.pack(side="left", padx=(0, 12), pady=10)

        self.btn_analisar = ctk.CTkButton(barra, text="Executar Análise", command=self._on_analisar)
        self.btn_analisar.pack(side="left", padx=(0, 12), pady=10)

        self.lbl_status = ctk.CTkLabel(barra, text="Informe um ticker cadastrado para analisar.")
        self.lbl_status.pack(side="left", padx=8, pady=10)

        self.card_graham = ctk.CTkFrame(self)
        self.card_graham.grid(row=1, column=0, padx=(16, 8), pady=8, sticky="nsew")
        self.txt_graham = ctk.CTkTextbox(self.card_graham, height=230)
        self.txt_graham.pack(fill="both", expand=True, padx=10, pady=10)

        self.card_barsi = ctk.CTkFrame(self)
        self.card_barsi.grid(row=1, column=1, padx=(8, 16), pady=8, sticky="nsew")
        self.txt_barsi = ctk.CTkTextbox(self.card_barsi, height=230)
        self.txt_barsi.pack(fill="both", expand=True, padx=10, pady=10)

        self.txt_detalhes = ctk.CTkTextbox(self, height=180)
        self.txt_detalhes.grid(row=2, column=0, columnspan=2, padx=16, pady=(8, 16), sticky="nsew")

    def _set_texto(self, widget: ctk.CTkTextbox, conteudo: str) -> None:
        widget.delete("1.0", "end")
        widget.insert("1.0", conteudo)

    def _on_analisar(self) -> None:
        ticker = self.entry_ticker.get().strip().upper()
        if not ticker:
            self.lbl_status.configure(text="Digite um ticker válido.")
            return

        try:
            dy_pct = float(self.entry_dy.get().replace(",", "."))
            if dy_pct <= 0:
                raise ValueError
            dy_alvo = dy_pct / 100.0
        except ValueError:
            self.lbl_status.configure(text="DY alvo inválido (use valor positivo, ex.: 6.0).")
            return

        try:
            res = executar_analise_ativo(self.conn, ticker, dy_alvo=dy_alvo)
        except Exception as exc:
            self.lbl_status.configure(text=f"Erro: {exc}")
            return

        g = res.graham
        resumo_g = (
            f"MOTOR GRAHAM — {res.ticker} ({res.nome})\n"
            f"Setor: {res.setor or 'N/D (ausente)'}\n"
            f"Classificação: {g.classificacao}\n"
            f"Pontuação: {g.pontuacao_total:.1f} / {g.pontuacao_maxima_avaliada:.1f}\n"
            f"Número de Graham: {_fmt_moeda(g.numero_graham)}\n"
            f"Margem de Segurança: {_fmt_pct(g.margem_seguranca)}\n"
            f"P/L: {g.indicadores.get('pl') if g.indicadores.get('pl') is not None else 'N/D (ausente)'} | "
            f"P/VP: {g.indicadores.get('p_vp') if g.indicadores.get('p_vp') is not None else 'N/D (ausente)'}\n"
            f"Fonte: {g.fonte_dados or 'N/D'} | Ref: {g.periodo_referencia or 'N/D'}"
        )
        self._set_texto(self.txt_graham, resumo_g)

        b = res.barsi
        faixas_str = ", ".join(
            f"{faixa}: {_fmt_moeda(val)}" for faixa, val in b.precos_teto_faixas.items()
        )
        resumo_b = (
            f"MOTOR BARSI — {res.ticker} ({res.nome})\n"
            f"Classificação: {b.classificacao}\n"
            f"Pontuação: {b.pontuacao_total:.1f} / {b.pontuacao_maxima_avaliada:.1f}\n"
            f"Preço-Teto ({dy_pct:.1f}%): {_fmt_moeda(b.preco_teto)}\n"
            f"Margem vs Preço-Teto: {_fmt_pct(b.margem_preco_teto)}\n"
            f"DY Atual: {_fmt_pct(b.indicadores.get('dy_atual'))} | "
            f"DY Médio Hist.: {_fmt_pct(b.indicadores.get('dy_historico_medio'))}\n"
            f"Payout: {_fmt_pct(b.indicadores.get('payout'))}\n"
            f"Faixas DY: {faixas_str or 'N/D'}"
        )
        self._set_texto(self.txt_barsi, resumo_b)

        ausentes_g = ", ".join(g.dados_ausentes) if g.dados_ausentes else "nenhum"
        ausentes_b = ", ".join(b.dados_ausentes) if b.dados_ausentes else "nenhum"
        linhas_just = ["JUSTIFICATIVAS:"] + [f"- {j}" for j in (g.justificativas + b.justificativas)]
        linhas_alert = ["ALERTAS:"] + [f"- {a}" for a in (g.alertas + b.alertas)]

        detalhes = (
            f"DADOS AUSENTES (GRAHAM): {ausentes_g}\n"
            f"DADOS AUSENTES (BARSI): {ausentes_b}\n\n"
            + "\n".join(linhas_just)
            + "\n\n"
            + "\n".join(linhas_alert)
        )
        self._set_texto(self.txt_detalhes, detalhes)
        self.lbl_status.configure(text=f"Análise concluída para {res.ticker}.")