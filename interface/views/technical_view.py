from __future__ import annotations

import sqlite3
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from technical.indicators import (
    _carregar_candles_sqlite,
    bandas_bollinger,
    calcular_resumo_tecnico,
    calcular_vwap,
    media_movel_simples,
)


class TechnicalView(ctk.CTkFrame):
    """Tela de análise técnica com indicadores e gráfico de série histórica."""

    def __init__(self, master, conn: sqlite3.Connection, **kwargs):
        super().__init__(master, **kwargs)
        self.conn = conn

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        topo = ctk.CTkFrame(self)
        topo.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="ew")

        ctk.CTkLabel(
            topo,
            text="Análise Técnica",
            font=ctk.CTkFont(weight="bold"),
        ).pack(side="left", padx=(12, 8), pady=10)

        self.entry_ticker = ctk.CTkEntry(topo, width=120, placeholder_text="Ticker (ex: ITSA4)")
        self.entry_ticker.pack(side="left", padx=6, pady=10)

        self.btn_carregar = ctk.CTkButton(
            topo,
            text="Plotar Indicadores",
            width=150,
            command=self.atualizar_grafico,
        )
        self.btn_carregar.pack(side="left", padx=6, pady=10)

        self.lbl_resumo = ctk.CTkLabel(topo, text="Informe um ticker e clique em Plotar Indicadores.")
        self.lbl_resumo.pack(side="left", padx=12, pady=10)

        area = ctk.CTkFrame(self)
        area.grid(row=1, column=0, padx=16, pady=(8, 16), sticky="nsew")
        area.grid_columnconfigure(0, weight=1)
        area.grid_rowconfigure(0, weight=1)

        self.fig = Figure(figsize=(8, 4.5), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=area)
        self.canvas.get_tk_widget().grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

    def atualizar_grafico(self, ticker: str | None = None) -> None:
        tk = (ticker or self.entry_ticker.get()).strip().upper()
        if not tk:
            self.lbl_resumo.configure(text="Digite um ticker válido (ex: ITSA4).")
            return
        self.entry_ticker.delete(0, "end")
        self.entry_ticker.insert(0, tk)

        resumo = calcular_resumo_tecnico(self.conn, tk)
        candles = _carregar_candles_sqlite(self.conn, tk)

        self.ax.clear()

        if not candles:
            self.ax.set_title(f"{tk} — Sem cotações cadastradas")
            self.lbl_resumo.configure(text=f"{tk}: sem cotações no banco.")
            self.canvas.draw()
            return

        fechamentos = [c["fechamento"] for c in candles]
        x = list(range(1, len(fechamentos) + 1))

        self.ax.plot(x, fechamentos, label="Fechamento", linewidth=1.8)

        # Desenha barras de máxima/mínima quando disponíveis
        for idx, c in enumerate(candles, start=1):
            hi = c.get("maxima")
            lo = c.get("minima")
            if hi is not None and lo is not None:
                self.ax.vlines(idx, lo, hi, linewidth=0.9, alpha=0.6)

        m21_serie = [media_movel_simples(fechamentos[:i], 21) for i in range(1, len(fechamentos) + 1)]
        if any(v is not None for v in m21_serie):
            self.ax.plot(x, m21_serie, label="MM21", linestyle="--")

        m72_serie = [media_movel_simples(fechamentos[:i], 72) for i in range(1, len(fechamentos) + 1)]
        if any(v is not None for v in m72_serie):
            self.ax.plot(x, m72_serie, label="MM72", linestyle="-.")

        bb_inf_s = []
        bb_sup_s = []
        for i in range(1, len(fechamentos) + 1):
            inf, _, sup = bandas_bollinger(fechamentos[:i], janela=20, desvio_mult=2.0)
            bb_inf_s.append(inf)
            bb_sup_s.append(sup)
        if any(v is not None for v in bb_sup_s):
            self.ax.plot(x, bb_sup_s, label="Bollinger Sup", linestyle=":")
            self.ax.plot(x, bb_inf_s, label="Bollinger Inf", linestyle=":")

        vwap_val = calcular_vwap(candles)
        if vwap_val is not None:
            self.ax.axhline(vwap_val, label=f"VWAP ({vwap_val:.2f})", linestyle="--", alpha=0.8)

        self.ax.set_title(f"{tk} — Preço, Médias, Bollinger e VWAP")
        self.ax.set_xlabel("Pregões (ordem cronológica)")
        self.ax.set_ylabel("Preço (R$)")
        self.ax.legend(loc="best", fontsize=8)
        self.ax.grid(True, alpha=0.25)

        atr_txt = f"{resumo.atr_14:.2f}" if resumo.atr_14 is not None else "N/D"
        vwap_txt = f"{resumo.vwap:.2f}" if resumo.vwap is not None else "N/D"
        self.lbl_resumo.configure(
            text=f"{tk} | Últ: {resumo.ultimo_fechamento} | ATR(14): {atr_txt} | VWAP: {vwap_txt}"
        )
        self.canvas.draw()