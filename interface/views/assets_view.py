from __future__ import annotations

from pathlib import Path
import sqlite3
import threading
import webbrowser
import customtkinter as ctk

from core import database as db_mod
from ingestion.importer import importar_dados_yfinance


class AssetsView(ctk.CTkFrame):
    def __init__(self, master, conn, caminho_db: Path | str | None = None, **kwargs):
        super().__init__(master, **kwargs)
        self.conn = conn
        self.caminho_db = (
            Path(caminho_db)
            if caminho_db is not None
            else Path(__file__).resolve().parents[2] / "data" / "db" / "investor_pro_b3.db"
        )
        self._ultimo_link_ri: str | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Card 1: Cadastro de ativo
        card_cad = ctk.CTkFrame(self)
        card_cad.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="ew")
        card_cad.grid_columnconfigure(1, weight=1)
        card_cad.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(
            card_cad,
            text="Cadastrar Ativo",
            font=ctk.CTkFont(weight="bold"),
        ).grid(row=0, column=0, columnspan=5, padx=12, pady=(10, 4), sticky="w")

        self.entry_ticker = ctk.CTkEntry(card_cad, width=105, placeholder_text="Ticker (ex: ITSA4)")
        self.entry_ticker.grid(row=1, column=0, padx=(12, 6), pady=(0, 8), sticky="ew")

        self.entry_nome = ctk.CTkEntry(card_cad, width=220, placeholder_text="Nome do ativo")
        self.entry_nome.grid(row=1, column=1, padx=6, pady=(0, 8), sticky="ew")

        self.combo_classe = ctk.CTkComboBox(
            card_cad,
            values=["Acao", "FII", "ETF", "BDR"],
            width=110,
        )
        self.combo_classe.set("Acao")
        self.combo_classe.grid(row=1, column=2, padx=6, pady=(0, 8))

        self.entry_setor = ctk.CTkEntry(card_cad, width=170, placeholder_text="Setor (ex: Financeiro)")
        self.entry_setor.grid(row=1, column=3, padx=6, pady=(0, 8), sticky="ew")

        self.btn_salvar = ctk.CTkButton(
            card_cad,
            text="Salvar Ativo",
            width=120,
            command=self._on_salvar_ativo,
        )
        self.btn_salvar.grid(row=1, column=4, padx=(6, 12), pady=(0, 8))

        self.entry_link_ri = ctk.CTkEntry(
            card_cad,
            placeholder_text="Site de RI (ex: https://ri.itausa.com.br)",
        )
        self.entry_link_ri.grid(row=2, column=0, columnspan=4, padx=(12, 6), pady=(0, 10), sticky="ew")

        self.btn_abrir_ri = ctk.CTkButton(
            card_cad,
            text="Abrir RI",
            width=120,
            command=lambda: self._abrir_link_ri(self.entry_link_ri.get() or self._ultimo_link_ri),
        )
        self.btn_abrir_ri.grid(row=2, column=4, padx=(6, 12), pady=(0, 10))

        # Card 2: Busca e filtros
        card_busca = ctk.CTkFrame(self)
        card_busca.grid(row=1, column=0, padx=16, pady=8, sticky="ew")
        card_busca.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card_busca,
            text="Buscar e Filtrar Ativos",
            font=ctk.CTkFont(weight="bold"),
        ).grid(row=0, column=0, columnspan=4, padx=12, pady=(10, 4), sticky="w")

        self.entry_busca = ctk.CTkEntry(
            card_busca,
            placeholder_text="Buscar por ticker ou nome...",
        )
        self.entry_busca.grid(row=1, column=0, padx=(12, 6), pady=(0, 10), sticky="ew")

        self.combo_filtro_classe = ctk.CTkComboBox(
            card_busca,
            values=["Todas", "Acao", "FII", "ETF", "BDR"],
            width=115,
        )
        self.combo_filtro_classe.set("Todas")
        self.combo_filtro_classe.grid(row=1, column=1, padx=6, pady=(0, 10))

        self.entry_filtro_setor = ctk.CTkEntry(
            card_busca,
            width=150,
            placeholder_text="Filtrar setor",
        )
        self.entry_filtro_setor.grid(row=1, column=2, padx=6, pady=(0, 10))

        self.btn_buscar = ctk.CTkButton(
            card_busca,
            text="Buscar / Atualizar",
            width=145,
            command=self._on_buscar_ou_importar,
        )
        self.btn_buscar.grid(row=1, column=3, padx=(6, 12), pady=(0, 10))

        # Card 3: Listagem e mensagens
        self.txt_ativos = ctk.CTkTextbox(self, height=260)
        self.txt_ativos.grid(row=2, column=0, padx=16, pady=(8, 16), sticky="nsew")

        self.atualizar_lista()

    def _abrir_conexao_thread(self) -> sqlite3.Connection:
        try:
            return db_mod.get_connection(self.caminho_db)
        except TypeError:
            conn = sqlite3.connect(
                str(self.caminho_db),
                timeout=30.0,
                check_same_thread=False,
            )
            conn.row_factory = sqlite3.Row
            return conn

    def _set_texto(self, texto: str) -> None:
        self.txt_ativos.delete("1.0", "end")
        self.txt_ativos.insert("1.0", texto)

    def _carregar_registros(self) -> list[dict]:
        termo = self.entry_busca.get().strip()
        classe = self.combo_filtro_classe.get().strip()
        setor = self.entry_filtro_setor.get().strip()

        classe_arg = None if classe in ("", "Todas") else classe
        setor_arg = setor or None

        rows = []
        if hasattr(db_mod, "buscar_ativos"):
            try:
                rows = db_mod.buscar_ativos(
                    self.conn,
                    termo=termo,
                    classe=classe_arg,
                    setor=setor_arg,
                )
            except TypeError:
                rows = db_mod.listar_ativos(self.conn)
        elif hasattr(db_mod, "listar_ativos"):
            rows = db_mod.listar_ativos(self.conn)
        else:
            cur = self.conn.execute("SELECT * FROM ativos ORDER BY ticker ASC")
            rows = cur.fetchall()

        resultado: list[dict] = []
        for r in rows:
            item = dict(r) if hasattr(r, "keys") else r
            t = str(item.get("ticker") or "").strip().upper()
            n = str(item.get("nome") or "").strip()
            c = str(item.get("classe") or item.get("tipo") or "").strip()
            s = str(item.get("setor") or "").strip()
            link_ri = str(item.get("link_ri") or item.get("ri_url") or "").strip()

            if termo:
                alvo = termo.lower()
                if alvo not in t.lower() and alvo not in n.lower() and alvo not in s.lower():
                    continue
            if classe_arg and c.lower() != classe_arg.lower():
                continue
            if setor_arg and setor_arg.lower() not in s.lower():
                continue

            resultado.append(
                {
                    "ticker": t,
                    "nome": n,
                    "classe": c,
                    "setor": s,
                    "link_ri": link_ri,
                }
            )

        return resultado

    def atualizar_lista(self, mensagem_extra: str | None = None) -> None:
        registros = self._carregar_registros()
        self._ultimo_link_ri = next((reg["link_ri"] for reg in registros if reg["link_ri"]), None)

        linhas: list[str] = []
        if mensagem_extra:
            linhas.append(mensagem_extra)
            linhas.append("")

        linhas.append(f"ATIVOS CADASTRADOS ({len(registros)}):")
        if not registros:
            linhas.append("- Nenhum ativo encontrado com os filtros atuais.")
        else:
            for reg in registros:
                setor_txt = reg["setor"] if reg["setor"] else "N/D"
                classe_txt = reg["classe"] if reg["classe"] else "N/D"
                ri_txt = f" | RI={reg['link_ri']}" if reg["link_ri"] else ""
                linhas.append(
                    f"- {reg['ticker']}: {reg['nome']} | "
                    f"Classe={classe_txt} | Setor={setor_txt}{ri_txt}"
                )

        self._set_texto("\n".join(linhas))

    def _on_salvar_ativo(self) -> None:
        ticker = self.entry_ticker.get().strip().upper()
        nome = self.entry_nome.get().strip()
        classe = self.combo_classe.get().strip()
        setor = self.entry_setor.get().strip() or None
        link_ri = self.entry_link_ri.get().strip() or None

        if not ticker:
            self.atualizar_lista("ERRO ao salvar ativo: informe o ticker.")
            return

        try:
            try:
                db_mod.salvar_ativo_com_log(
                    self.conn,
                    ticker,
                    nome,
                    classe,
                    setor=setor,
                    link_ri=link_ri,
                )
            except TypeError:
                db_mod.salvar_ativo_com_log(
                    self.conn,
                    ticker,
                    nome,
                    classe,
                    setor=setor,
                )
                if link_ri:
                    self.conn.execute(
                        "UPDATE ativos SET link_ri = ? WHERE ticker = ?",
                        (link_ri, ticker),
                    )
                    self.conn.commit()

            self.entry_ticker.delete(0, "end")
            self.entry_nome.delete(0, "end")
            self.entry_setor.delete(0, "end")
            self.entry_link_ri.delete(0, "end")
            self._ultimo_link_ri = link_ri or self._ultimo_link_ri
            self.atualizar_lista(f"Ativo {ticker} salvo com sucesso.")
            self._buscar_e_salvar_yfinance(ticker, periodo="1mo")
        except Exception as exc:
            self.atualizar_lista(f"ERRO ao salvar ativo: {exc}")

    def _abrir_link_ri(self, url: str | None) -> None:
        destino = (url or "").strip()
        if not destino:
            self.atualizar_lista("Nenhum link de RI informado ou cadastrado para abrir.")
            return
        if not destino.startswith(("http://", "https://")):
            destino = f"https://{destino}"
        webbrowser.open(destino)

    def _buscar_e_salvar_yfinance(self, ticker: str, periodo: str = "1mo") -> None:
        ticker_limpo = ticker.strip().upper()
        if not ticker_limpo:
            self.atualizar_lista("Informe um ticker para buscar no yfinance.")
            return

        self.btn_salvar.configure(state="disabled")
        self.atualizar_lista(f"Buscando {ticker_limpo} ({periodo}) via yfinance...")

        def _worker() -> None:
            thread_conn = self._abrir_conexao_thread()
            try:
                resumo = importar_dados_yfinance(thread_conn, [ticker_limpo], periodo=periodo)
                self.after(0, lambda r=resumo: self._concluir_busca_yf(ticker_limpo, r))
            except Exception as exc:
                msg_erro = str(exc)
                self.after(0, lambda e=msg_erro: self._falhar_busca_yf(ticker_limpo, e))
            finally:
                thread_conn.close()

        threading.Thread(target=_worker, daemon=True).start()

    def _concluir_busca_yf(self, ticker: str, resumo) -> None:
        self.btn_salvar.configure(state="normal")
        msg = (
            f"yfinance {ticker}: {resumo.importados} registro(s) importado(s), "
            f"{resumo.ignorados} ignorado(s)."
        )
        if resumo.erros:
            msg += f" Erros: {'; '.join(resumo.erros)}"
        self.atualizar_lista(msg)

    def _falhar_busca_yf(self, ticker: str, erro: str) -> None:
        self.btn_salvar.configure(state="normal")
        self.atualizar_lista(f"ERRO ao buscar {ticker} no yfinance: {erro}")

    def _on_buscar_ou_importar(self) -> None:
        registros = self._carregar_registros()
        termo_ticker = self.entry_busca.get().strip().upper()

        if registros or not termo_ticker:
            self.atualizar_lista()
            return

        self.btn_buscar.configure(state="disabled", text="Buscando...")
        self.atualizar_lista(
            f"Ticker '{termo_ticker}' não encontrado no banco. Buscando via yfinance..."
        )

        def _worker() -> None:
            thread_conn = self._abrir_conexao_thread()
            try:
                if hasattr(db_mod, "salvar_ativo_com_log"):
                    try:
                        db_mod.salvar_ativo_com_log(
                            thread_conn,
                            termo_ticker,
                            termo_ticker,
                            "Acao",
                        )
                    except Exception:
                        pass

                resumo = importar_dados_yfinance(thread_conn, [termo_ticker], periodo="1mo")
                self.after(0, lambda r=resumo: self._finalizar_busca_filtro_yf(termo_ticker, r))
            except Exception as exc:
                msg_erro = str(exc)
                self.after(0, lambda e=msg_erro: self._falhar_busca_filtro_yf(termo_ticker, e))
            finally:
                thread_conn.close()

        threading.Thread(target=_worker, daemon=True).start()

    def _finalizar_busca_filtro_yf(self, ticker: str, resumo) -> None:
        self.btn_buscar.configure(state="normal", text="Buscar / Atualizar")
        msg = (
            f"Busca yfinance ({ticker}): {resumo.importados} registro(s) importado(s), "
            f"{resumo.ignorados} ignorado(s)."
        )
        if resumo.erros:
            msg += f" Erros: {'; '.join(resumo.erros)}"
        self.atualizar_lista(msg)

    def _falhar_busca_filtro_yf(self, ticker: str, erro: str) -> None:
        self.btn_buscar.configure(state="normal", text="Buscar / Atualizar")
        self.atualizar_lista(f"ERRO ao buscar '{ticker}' no yfinance: {erro}")