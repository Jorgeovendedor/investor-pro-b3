from __future__ import annotations

from datetime import datetime, timezone
import sqlite3
from tkinter import filedialog
import customtkinter as ctk
from tkinter import filedialog
from portfolio.summary import exportar_resumo_carteira_csv, montar_resumo_carteira

from core.portfolio_repository import (
    calcular_posicoes,
    gerar_arquivo_modelo_csv,
    importar_movimentacoes_csv,
    registrar_movimentacao,
)


def _fmt_moeda(valor: float | None) -> str:
    if valor is None:
        return "N/D (ausente)"
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _parse_float_obrigatorio(texto: str) -> float:
    limpo = texto.strip().replace(",", ".")
    return float(limpo)


class PortfolioView(ctk.CTkFrame):
    """Tela de gestão de movimentações, CSV modelo e posições da carteira."""

    def __init__(self, master, conn: sqlite3.Connection, **kwargs):
        super().__init__(master, **kwargs)
        self.conn = conn

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Card 1: Registro manual de compra/venda
        card_op = ctk.CTkFrame(self)
        card_op.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="ew")

        ctk.CTkLabel(
            card_op,
            text="Registrar Movimentação",
            font=ctk.CTkFont(weight="bold"),
        ).grid(row=0, column=0, columnspan=8, padx=12, pady=(10, 4), sticky="w")

        self.entry_ticker = ctk.CTkEntry(card_op, width=90, placeholder_text="Ticker")
        self.entry_ticker.grid(row=1, column=0, padx=(12, 6), pady=(0, 10))

        self.combo_tipo = ctk.CTkComboBox(card_op, values=["COMPRA", "VENDA"], width=110)
        self.combo_tipo.set("COMPRA")
        self.combo_tipo.grid(row=1, column=1, padx=6, pady=(0, 10))

        self.entry_qtd = ctk.CTkEntry(card_op, width=90, placeholder_text="Qtd")
        self.entry_qtd.grid(row=1, column=2, padx=6, pady=(0, 10))

        self.entry_preco = ctk.CTkEntry(card_op, width=100, placeholder_text="Preço (R$)")
        self.entry_preco.grid(row=1, column=3, padx=6, pady=(0, 10))

        self.entry_taxas = ctk.CTkEntry(card_op, width=85, placeholder_text="Taxas")
        self.entry_taxas.insert(0, "0.00")
        self.entry_taxas.grid(row=1, column=4, padx=6, pady=(0, 10))

        self.entry_data = ctk.CTkEntry(card_op, width=115, placeholder_text="AAAA-MM-DD")
        self.entry_data.insert(0, datetime.now(timezone.utc).strftime("%Y-%m-%d"))
        self.entry_data.grid(row=1, column=5, padx=6, pady=(0, 10))

        self.entry_obs = ctk.CTkEntry(card_op, width=150, placeholder_text="Observação")
        self.entry_obs.grid(row=1, column=6, padx=6, pady=(0, 10))

        self.btn_salvar_op = ctk.CTkButton(
            card_op,
            text="Salvar",
            width=95,
            command=self._on_salvar_movimentacao,
        )
        self.btn_salvar_op.grid(row=1, column=7, padx=(6, 12), pady=(0, 10))

        # Card 2: CSV modelo e importação de movimentações
        card_csv = ctk.CTkFrame(self)
        card_csv.grid(row=1, column=0, padx=16, pady=8, sticky="ew")
        card_csv.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card_csv,
            text="CSV de Movimentações",
            font=ctk.CTkFont(weight="bold"),
        ).grid(row=0, column=0, columnspan=5, padx=12, pady=(10, 4), sticky="w")

        self.btn_baixar_modelo = ctk.CTkButton(
            card_csv,
            text="Baixar CSV Modelo",
            width=150,
            command=self._on_baixar_modelo,
        )
        self.btn_baixar_modelo.grid(row=1, column=0, padx=(12, 6), pady=(0, 10))

        self.entry_csv = ctk.CTkEntry(
            card_csv,
            placeholder_text="Caminho do arquivo CSV de movimentações",
        )
        self.entry_csv.grid(row=1, column=1, padx=6, pady=(0, 10), sticky="ew")

        self.btn_procurar_csv = ctk.CTkButton(
            card_csv,
            text="Procurar CSV",
            width=115,
            command=self._on_procurar_csv,
        )
        self.btn_procurar_csv.grid(row=1, column=2, padx=6, pady=(0, 10))

        self.btn_importar_csv = ctk.CTkButton(
            card_csv,
            text="Importar CSV",
            width=120,
            command=self._on_importar_csv,
        )
        self.btn_importar_csv.grid(row=1, column=3, padx=(6, 12), pady=(0, 10))

        # Card 3: Posições consolidadas e status
        self.txt_posicoes = ctk.CTkTextbox(self, height=260)
        self.txt_posicoes.grid(row=2, column=0, padx=16, pady=(8, 16), sticky="nsew")

        self.atualizar_posicoes()

    def _set_texto(self, conteudo: str) -> None:
        self.txt_posicoes.delete("1.0", "end")
        self.txt_posicoes.insert("1.0", conteudo)

    def atualizar_posicoes(self, mensagem_extra: str | None = None) -> None:
        linhas_resumo = montar_resumo_carteira(self.conn)
        linhas: list[str] = []
        if mensagem_extra:
            linhas.append(mensagem_extra)
            linhas.append("")

        linhas.append("POSIÇÕES CONSOLIDADAS E ANÁLISE:")
        if not linhas_resumo:
            linhas.append("- Nenhuma movimentação registrada até o momento.")
        else:
            for item in linhas_resumo:
                margem_txt = (
                    f"{item.margem_graham * 100:.1f}%"
                    if item.margem_graham is not None
                    else "N/D (ausente)"
                )
                linhas.append(
                    f"- {item.ticker}: Qtd={item.quantidade:g} | "
                    f"PM={_fmt_moeda(item.preco_medio)} | "
                    f"Últ.={_fmt_moeda(item.ultimo_preco)} | "
                    f"Valor Atual={_fmt_moeda(item.valor_atual)} | "
                    f"Lucro Aberto={_fmt_moeda(item.lucro_nao_realizado)} | "
                    f"Realizado={_fmt_moeda(item.resultado_realizado)} | "
                    f"Teto Barsi={_fmt_moeda(item.preco_teto_barsi)} | "
                    f"Margem Graham={margem_txt}"
                )

        self._set_texto("\n".join(linhas))


    def _on_exportar_resumo(self) -> None:
        destino = filedialog.asksaveasfilename(
            title="Exportar resumo da carteira",
            defaultextension=".csv",
            initialfile="resumo_carteira_b3.csv",
            filetypes=[("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")],
        )
        if not destino:
            return
        caminho = exportar_resumo_carteira_csv(self.conn, destino)
        self.atualizar_posicoes(f"Resumo exportado em: {caminho}")

    def _on_salvar_movimentacao(self) -> None:
        ticker = self.entry_ticker.get().strip().upper()
        tipo = self.combo_tipo.get().strip().upper()
        data_op = self.entry_data.get().strip()
        obs = self.entry_obs.get().strip() or None

        try:
            qtd = _parse_float_obrigatorio(self.entry_qtd.get())
            preco = _parse_float_obrigatorio(self.entry_preco.get())
            taxas_txt = self.entry_taxas.get().strip()
            taxas = _parse_float_obrigatorio(taxas_txt) if taxas_txt else 0.0

            registrar_movimentacao(
                conn=self.conn,
                ticker=ticker,
                tipo_operacao=tipo,
                quantidade=qtd,
                preco_unitario=preco,
                data_operacao=data_op,
                taxas=taxas,
                observacao=obs,
            )
            self.entry_qtd.delete(0, "end")
            self.entry_preco.delete(0, "end")
            self.entry_obs.delete(0, "end")
            self.atualizar_posicoes(f"Movimentação registrada para {ticker} ({tipo}).")
        except Exception as exc:
            self.atualizar_posicoes(f"ERRO ao registrar movimentação: {exc}")

    def _on_baixar_modelo(self) -> None:
        destino = filedialog.asksaveasfilename(
            title="Salvar CSV modelo de movimentações",
            defaultextension=".csv",
            initialfile="modelo_movimentacoes_carteira.csv",
            filetypes=[("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")],
        )
        if not destino:
            return
        caminho = gerar_arquivo_modelo_csv(destino)
        self.atualizar_posicoes(f"CSV modelo salvo em: {caminho}")

    def _on_procurar_csv(self) -> None:
        caminho = filedialog.askopenfilename(
            title="Selecionar CSV de movimentações",
            filetypes=[("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")],
        )
        if caminho:
            self.entry_csv.delete(0, "end")
            self.entry_csv.insert(0, caminho)

    def _on_importar_csv(self) -> None:
        caminho = self.entry_csv.get().strip()
        if not caminho:
            self.atualizar_posicoes("Informe ou selecione um arquivo CSV de movimentações.")
            return

        resumo = importar_movimentacoes_csv(self.conn, caminho)
        detalhe = (
            f"IMPORTAÇÃO CSV: importados={resumo.importados}, "
            f"ignorados={resumo.ignorados}, erros={len(resumo.erros)}"
        )
        if resumo.erros:
            detalhe += "\n" + "\n".join(f"  * {e}" for e in resumo.erros)
        self.atualizar_posicoes(detalhe)