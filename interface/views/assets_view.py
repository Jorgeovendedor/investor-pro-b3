import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk

from core.database import (
    get_connection,
    salvar_ativo_com_log,
    buscar_ativos,
    listar_setores,
)


class AssetsView(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_form()
        self._build_search_and_table()
        self.refresh_table()

    def _build_header(self) -> None:
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))

        title = ctk.CTkLabel(
            header_frame,
            text="Ativos B3 — Cadastro Mestre e Pesquisa",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        title.pack(anchor="w")

        subtitle = ctk.CTkLabel(
            header_frame,
            text="Cadastro único por ticker. Atualizar um ticker existente preserva seu histórico.",
            text_color="gray70",
        )
        subtitle.pack(anchor="w")

    def _build_form(self) -> None:
        form_frame = ctk.CTkFrame(self)
        form_frame.grid(row=1, column=0, sticky="ew", padx=16, pady=8)
        for col in range(4):
            form_frame.grid_columnconfigure(col, weight=1)

        self.entry_ticker = ctk.CTkEntry(form_frame, placeholder_text="Ticker (ex: BBAS3)")
        self.entry_ticker.grid(row=0, column=0, padx=8, pady=8, sticky="ew")

        self.entry_nome = ctk.CTkEntry(form_frame, placeholder_text="Nome da Empresa")
        self.entry_nome.grid(row=0, column=1, columnspan=2, padx=8, pady=8, sticky="ew")

        self.combo_classe = ctk.CTkComboBox(
            form_frame,
            values=["Acao", "FII", "BDR", "ETF", "Unit"],
        )
        self.combo_classe.set("Acao")
        self.combo_classe.grid(row=0, column=3, padx=8, pady=8, sticky="ew")

        self.entry_setor = ctk.CTkEntry(form_frame, placeholder_text="Setor (ex: Bancos)")
        self.entry_setor.grid(row=1, column=0, padx=8, pady=8, sticky="ew")

        self.entry_subsetor = ctk.CTkEntry(form_frame, placeholder_text="Subsetor")
        self.entry_subsetor.grid(row=1, column=1, padx=8, pady=8, sticky="ew")

        self.entry_segmento = ctk.CTkEntry(form_frame, placeholder_text="Segmento")
        self.entry_segmento.grid(row=1, column=2, padx=8, pady=8, sticky="ew")

        self.entry_link_ri = ctk.CTkEntry(form_frame, placeholder_text="Link de RI (https://...)")
        self.entry_link_ri.grid(row=1, column=3, padx=8, pady=8, sticky="ew")

        btn_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        btn_frame.grid(row=2, column=0, columnspan=4, sticky="e", padx=8, pady=(4, 10))

        ctk.CTkButton(
            btn_frame,
            text="Limpar Campos",
            fg_color="gray35",
            hover_color="gray25",
            command=self.clear_form,
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            btn_frame,
            text="Abrir Portal RI",
            fg_color="#2B5B84",
            hover_color="#1F4363",
            command=self.open_ri_link,
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            btn_frame,
            text="Salvar Ativo",
            command=self.save_asset,
        ).pack(side="left", padx=6)

    def _build_search_and_table(self) -> None:
        list_frame = ctk.CTkFrame(self)
        list_frame.grid(row=2, column=0, sticky="nsew", padx=16, pady=(8, 16))
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(1, weight=1)

        filter_bar = ctk.CTkFrame(list_frame, fg_color="transparent")
        filter_bar.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        filter_bar.grid_columnconfigure(0, weight=2)
        filter_bar.grid_columnconfigure(1, weight=1)
        filter_bar.grid_columnconfigure(2, weight=1)

        self.entry_search = ctk.CTkEntry(
            filter_bar,
            placeholder_text="Pesquisar por ticker ou nome...",
        )
        self.entry_search.grid(row=0, column=0, padx=(0, 8), sticky="ew")
        self.entry_search.bind("<KeyRelease>", lambda _e: self.refresh_table())

        self.filter_setor = ctk.CTkComboBox(
            filter_bar,
            values=["Todos"],
            command=lambda _v: self.refresh_table(),
        )
        self.filter_setor.set("Todos")
        self.filter_setor.grid(row=0, column=1, padx=8, sticky="ew")

        self.filter_classe = ctk.CTkComboBox(
            filter_bar,
            values=["Todas", "Acao", "FII", "BDR", "ETF", "Unit"],
            command=lambda _v: self.refresh_table(),
        )
        self.filter_classe.set("Todas")
        self.filter_classe.grid(row=0, column=2, padx=(8, 0), sticky="ew")

        table_container = tk.Frame(list_frame, bg="#2b2b2b")
        table_container.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        table_container.grid_columnconfigure(0, weight=1)
        table_container.grid_rowconfigure(0, weight=1)

        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Treeview",
            background="#2b2b2b",
            foreground="white",
            fieldbackground="#2b2b2b",
            rowheight=28,
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background="#1f538d",
            foreground="white",
            font=("Segoe UI", 10, "bold"),
        )
        style.map("Treeview", background=[("selected", "#144870")])

        columns = ("ticker", "nome", "classe", "setor", "subsetor", "segmento", "link_ri")
        self.tree = ttk.Treeview(table_container, columns=columns, show="headings")

        headings = {
            "ticker": ("Ticker", 90),
            "nome": ("Empresa", 220),
            "classe": ("Classe", 80),
            "setor": ("Setor", 140),
            "subsetor": ("Subsetor", 140),
            "segmento": ("Segmento", 140),
            "link_ri": ("Portal RI", 200),
        }
        for col, (text, width) in headings.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor="w")

        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self.on_select_row)

    def save_asset(self) -> None:
        ticker = self.entry_ticker.get().strip().upper()
        nome = self.entry_nome.get().strip()
        if not ticker or not nome:
            messagebox.showwarning(
                "Campos obrigatórios",
                "Informe pelo menos o Ticker e o Nome da empresa.",
            )
            return

        conn = get_connection()
        try:
            salvar_ativo_com_log(
                conn=conn,
                ticker=ticker,
                nome=nome,
                classe=self.combo_classe.get(),
                setor=self.entry_setor.get().strip() or None,
                subsetor=self.entry_subsetor.get().strip() or None,
                segmento=self.entry_segmento.get().strip() or None,
                link_ri=self.entry_link_ri.get().strip() or None,
            )
        finally:
            conn.close()

        self.refresh_table()
        messagebox.showinfo("Sucesso", f"Ativo {ticker} salvo no cadastro mestre.")

    def refresh_table(self) -> None:
        conn = get_connection()
        try:
            setores = listar_setores(conn)
            atual_setor = self.filter_setor.get()
            self.filter_setor.configure(values=setores)
            if atual_setor not in setores:
                self.filter_setor.set("Todos")

            rows = buscar_ativos(
                conn=conn,
                termo=self.entry_search.get(),
                setor=self.filter_setor.get(),
                classe=self.filter_classe.get(),
            )
        finally:
            conn.close()

        for item in self.tree.get_children():
            self.tree.delete(item)

        for row in rows:
            self.tree.insert(
                "",
                "end",
                values=(
                    row["ticker"],
                    row["nome"],
                    row["classe"],
                    row["setor"] or "",
                    row["subsetor"] or "",
                    row["segmento"] or "",
                    row["link_ri"] or "",
                ),
            )

    def on_select_row(self, _event: tk.Event) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.clear_form()
        self.entry_ticker.insert(0, values[0])
        self.entry_nome.insert(0, values[1])
        self.combo_classe.set(values[2])
        self.entry_setor.insert(0, values[3])
        self.entry_subsetor.insert(0, values[4])
        self.entry_segmento.insert(0, values[5])
        self.entry_link_ri.insert(0, values[6])

    def clear_form(self) -> None:
        for entry in (
            self.entry_ticker,
            self.entry_nome,
            self.entry_setor,
            self.entry_subsetor,
            self.entry_segmento,
            self.entry_link_ri,
        ):
            entry.delete(0, "end")
        self.combo_classe.set("Acao")

    def open_ri_link(self) -> None:
        url = self.entry_link_ri.get().strip()
        if not url:
            messagebox.showinfo("Portal RI", "Nenhum link de RI informado para este ativo.")
            return
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        webbrowser.open(url)