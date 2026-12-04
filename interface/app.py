import customtkinter as ctk

from core.database import get_connection, init_db
from interface.views.analysis_view import AnalysisView


class InvestorProApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("INVESTOR PRO B3")
        self.geometry("1120x740")

        self.conn = get_connection()
        init_db(self.conn)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Barra superior de navegação entre telas
        nav = ctk.CTkFrame(self)
        nav.grid(row=0, column=0, padx=16, pady=(12, 6), sticky="ew")

        self.btn_cadastro = ctk.CTkButton(
            nav,
            text="Cadastro e Busca",
            command=lambda: self._mostrar_tela("cadastro"),
        )
        self.btn_cadastro.pack(side="left", padx=(10, 8), pady=8)

        self.btn_analise = ctk.CTkButton(
            nav,
            text="Análise (Graham + Barsi)",
            command=lambda: self._mostrar_tela("analise"),
        )
        self.btn_analise.pack(side="left", padx=8, pady=8)

        # Container principal onde as telas ficam empilhadas
        self.container = ctk.CTkFrame(self)
        self.container.grid(row=1, column=0, padx=16, pady=(6, 16), sticky="nsew")
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(0, weight=1)

        # Tela 1: Cadastro e Busca de Ativos (cole aqui os seus widgets atuais da Fase 1)
        self.frame_cadastro = ctk.CTkFrame(self.container)
        self.frame_cadastro.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(
            self.frame_cadastro,
            text="Módulo de Cadastro e Busca de Ativos (cole aqui o conteúdo atual do seu app.py).",
        ).pack(padx=20, pady=20)

        # Tela 2: Análise de Investimentos (Graham + Barsi)
        self.frame_analise = AnalysisView(self.container, conn=self.conn)
        self.frame_analise.grid(row=0, column=0, sticky="nsew")

        self._mostrar_tela("cadastro")

    def _mostrar_tela(self, nome: str) -> None:
        if nome == "analise":
            self.frame_analise.tkraise()
        else:
            self.frame_cadastro.tkraise()

    def destroy(self):
        try:
            self.conn.close()
        finally:
            super().destroy()


if __name__ == "__main__":
    app = InvestorProApp()
    app.mainloop()