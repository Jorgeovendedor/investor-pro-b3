from __future__ import annotations

from pathlib import Path
import sqlite3
import threading
from tkinter import filedialog
import customtkinter as ctk

from core.database import get_connection
from ingestion.importer import (
    ImportSummary,
    importar_cotacoes_csv,
    importar_dados_yfinance,
    importar_fundamentos_csv,
    importar_proventos_csv,
)


class ImportView(ctk.CTkFrame):
    """Tela de importação de dados via CSV e yfinance com resumo e rastreabilidade."""

    def __init__(
        self,
        master,
        conn: sqlite3.Connection,
        caminho_db: Path | str | None = None,
        **kwargs,
    ):
        super().__init__(master, **kwargs)
        self.conn = conn
        self.caminho_db = (
            Path(caminho_db)
            if caminho_db is not None
            else Path(__file__).resolve().parents[2] / "data" / "db" / "investor_pro_b3.db"
        )

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Card 1: Importação via CSV
        card_csv = ctk.CTkFrame(self)
        card_csv.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="ew")
        card_csv.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card_csv,
            text="Importação via CSV",
            font=ctk.CTkFont(weight="bold"),
        ).grid(row=0, column=0, columnspan=4, padx=12, pady=(10, 4), sticky="w")

        ctk.CTkLabel(card_csv, text="Tipo:").grid(row=1, column=0, padx=(12, 6), pady=8, sticky="w")
        self.combo_tipo = ctk.CTkComboBox(
            card_csv,
            values=["cotacoes", "fundamentos", "proventos"],
            width=140,
        )
        self.combo_tipo.set("cotacoes")
        self.combo_tipo.grid(row=1, column=1, padx=6, pady=8, sticky="w")

        self.entry_arquivo = ctk.CTkEntry(
            card_csv,
            placeholder_text="Selecione ou informe o caminho do arquivo .csv",
        )
        self.entry_arquivo.grid(row=2, column=0, columnspan=2, padx=(12, 6), pady=(0, 10), sticky="ew")

        self.btn_procurar = ctk.CTkButton(
            card_csv,
            text="Procurar CSV",
            width=120,
            command=self._on_procurar_csv,
        )
        self.btn_procurar.grid(row=2, column=2, padx=6, pady=(0, 10))

        self.btn_importar_csv = ctk.CTkButton(
            card_csv,
            text="Importar CSV",
            width=130,
            command=self._on_importar_csv,
        )
        self.btn_importar_csv.grid(row=2, column=3, padx=(6, 12), pady=(0, 10))

        # Card 2: Atualização via yfinance
        card_yf = ctk.CTkFrame(self)
        card_yf.grid(row=1, column=0, padx=16, pady=8, sticky="ew")
        card_yf.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card_yf,
            text="Atualização via yfinance (B3)",
            font=ctk.CTkFont(weight="bold"),
        ).grid(row=0, column=0, columnspan=4, padx=12, pady=(10, 4), sticky="w")

        ctk.CTkLabel(card_yf, text="Tickers:").grid(row=1, column=0, padx=(12, 6), pady=(0, 10), sticky="w")
        self.entry_tickers = ctk.CTkEntry(
            card_yf,
            placeholder_text="Ex: BBAS3, ITSA4, PETR4",
        )
        self.entry_tickers.grid(row=1, column=1, padx=6, pady=(0, 10), sticky="ew")

        self.combo_periodo = ctk.CTkComboBox(
            card_yf,
            values=["1mo", "3mo", "6mo", "1y", "2y", "5y"],
            width=100,
        )
        self.combo_periodo.set("1mo")
        self.combo_periodo.grid(row=1, column=2, padx=6, pady=(0, 10))

        self.btn_importar_yf = ctk.CTkButton(
            card_yf,
            text="Buscar yfinance",
            width=130,
            command=self._on_importar_yf,
        )
        self.btn_importar_yf.grid(row=1, column=3, padx=(6, 12), pady=(0, 10))

        # Área de resumo e erros
        self.txt_resultado = ctk.CTkTextbox(self, height=220)
        self.txt_resultado.grid(row=2, column=0, padx=16, pady=(8, 16), sticky="nsew")
        self._set_resultado("Pronto para importar dados via CSV ou yfinance.")

    def _abrir_conexao_thread(self) -> sqlite3.Connection:
        try:
            return get_connection(self.caminho_db)
        except TypeError:
            conn = sqlite3.connect(
                str(self.caminho_db),
                timeout=30.0,
                check_same_thread=False,
            )
            conn.row_factory = sqlite3.Row
            return conn

    def _set_resultado(self, texto: str) -> None:
        self.txt_resultado.delete("1.0", "end")
        self.txt_resultado.insert("1.0", texto)

    def _exibir_resumo(self, resumo: ImportSummary) -> None:
        linhas = [
            f"ORIGEM: {resumo.origem}",
            f"IMPORTADOS: {resumo.importados} | IGNORADOS: {resumo.ignorados}",
        ]
        if resumo.erros:
            linhas.append("")
            linhas.append("ERROS / AVISOS:")
            linhas.extend(f"- {erro}" for erro in resumo.erros)
        else:
            linhas.append("ERROS: nenhum")
        self._set_resultado("\n".join(linhas))

    def _on_procurar_csv(self) -> None:
        caminho = filedialog.askopenfilename(
            title="Selecionar arquivo CSV",
            filetypes=[("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")],
        )
        if caminho:
            self.entry_arquivo.delete(0, "end")
            self.entry_arquivo.insert(0, caminho)

    def _on_importar_csv(self) -> None:
        caminho = self.entry_arquivo.get().strip()
        if not caminho:
            self._set_resultado("Informe ou selecione um arquivo CSV antes de importar.")
            return

        tipo = self.combo_tipo.get().strip().lower()
        if tipo == "cotacoes":
            resumo = importar_cotacoes_csv(self.conn, caminho)
        elif tipo == "fundamentos":
            resumo = importar_fundamentos_csv(self.conn, caminho)
        elif tipo == "proventos":
            resumo = importar_proventos_csv(self.conn, caminho)
        else:
            self._set_resultado(f"Tipo de CSV não suportado: {tipo}")
            return

        self._exibir_resumo(resumo)

    def _on_importar_yf(self) -> None:
        bruto = self.entry_tickers.get().strip()
        tickers = [item.strip().upper() for item in bruto.split(",") if item.strip()]
        if not tickers:
            self._set_resultado("Informe ao menos um ticker (ex.: BBAS3, ITSA4).")
            return

        periodo = self.combo_periodo.get().strip() or "1mo"
        self.btn_importar_yf.configure(state="disabled", text="Buscando...")
        self._set_resultado(f"Buscando {', '.join(tickers)} ({periodo}) via yfinance...")

        def _worker() -> None:
            thread_conn = self._abrir_conexao_thread()
            try:
                resumo = importar_dados_yfinance(thread_conn, tickers, periodo=periodo)
                self.after(0, lambda r=resumo: self._finalizar_yf(resumo=r))
            except Exception as exc:
                msg_erro = str(exc)
                self.after(0, lambda e=msg_erro: self._finalizar_yf(erro=e))
            finally:
                try:
                    thread_conn.close()
                except Exception:
                    pass

        threading.Thread(target=_worker, daemon=True).start()

    def _finalizar_yf(
        self,
        resumo: ImportSummary | None = None,
        erro: str | None = None,
    ) -> None:
        self.btn_importar_yf.configure(state="normal", text="Buscar yfinance")
        if erro is not None:
            self._set_resultado(f"Falha ao buscar via yfinance: {erro}")
            return
        if resumo is not None:
            self._exibir_resumo(resumo)