import customtkinter as ctk

from core.database import get_connection, init_db
from interface.views.analysis_view import AnalysisView
from interface.views.import_view import ImportView
from interface.views.portfolio_view import PortfolioView


class InvestorProApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("INVESTOR PRO B3")
        self.geometry("1160x760")

        self.conn = get_connection()
        init_db(self.conn)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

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

        self.btn_importacao = ctk.CTkButton(
            nav,
            text="Importação de Dados",
            command=lambda: self._mostrar_tela("importacao"),
        )
        self.btn_importacao.pack(side="left", padx=8, pady=8)

        self.btn_carteira = ctk.CTkButton(
            nav,
            text="Carteira e Posições",
            command=lambda: self._mostrar_tela("carteira"),
        )
        self.btn_carteira.pack(side="left", padx=8, pady=8)

        self.container = ctk.CTkFrame(self)
        self.container.grid(row=1, column=0, padx=16, pady=(6, 16), sticky="nsew")
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(0, weight=1)

        # Mantenha aqui os widgets da tela de Cadastro e Busca da Fase 1
        self.frame_cadastro = ctk.CTkFrame(self.container)
        self.frame_cadastro.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(
            self.frame_cadastro,
            text="Módulo de Cadastro e Busca de Ativos (mantenha aqui o conteúdo atual da Fase 1).",
        ).pack(padx=20, pady=20)

        self.frame_analise = AnalysisView(self.container, conn=self.conn)
        self.frame_analise.grid(row=0, column=0, sticky="nsew")

        self.frame_importacao = ImportView(self.container, conn=self.conn)
        self.frame_importacao.grid(row=0, column=0, sticky="nsew")

        self.frame_carteira = PortfolioView(self.container, conn=self.conn)
        self.frame_carteira.grid(row=0, column=0, sticky="nsew")

        self._mostrar_tela("cadastro")

    def _mostrar_tela(self, nome: str) -> None:
        if nome == "analise":
            self.frame_analise.tkraise()
        elif nome == "importacao":
            self.frame_importacao.tkraise()
        elif nome == "carteira":
            self.frame_carteira.atualizar_posicoes()
            self.frame_carteira.tkraise()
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