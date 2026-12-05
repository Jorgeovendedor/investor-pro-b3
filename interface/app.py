from pathlib import Path
import customtkinter as ctk

from core.database import get_connection, init_db
from interface.views.analysis_view import AnalysisView
from interface.views.assets_view import AssetsView
from interface.views.barsi_view import BarsiView
from interface.views.graham_view import GrahamView
from interface.views.import_view import ImportView
from interface.views.portfolio_view import PortfolioView
from interface.views.technical_view import TechnicalView


class InvestorProApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("INVESTOR PRO B3")
        self.geometry("1220x780")

        raiz_projeto = Path(__file__).resolve().parent.parent
        caminho_db = raiz_projeto / "data" / "db" / "investor_pro_b3.db"
        caminho_db.parent.mkdir(parents=True, exist_ok=True)
        self.caminho_db = caminho_db

        self.conn = get_connection(caminho_db)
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
        self.btn_cadastro.pack(side="left", padx=(10, 6), pady=8)

        self.btn_graham = ctk.CTkButton(
            nav,
            text="Graham",
            command=lambda: self._mostrar_tela("graham"),
        )
        self.btn_graham.pack(side="left", padx=6, pady=8)

        self.btn_barsi = ctk.CTkButton(
            nav,
            text="Barsi",
            command=lambda: self._mostrar_tela("barsi"),
        )
        self.btn_barsi.pack(side="left", padx=6, pady=8)

        self.btn_analise = ctk.CTkButton(
            nav,
            text="Análise (Geral)",
            command=lambda: self._mostrar_tela("analise"),
        )
        self.btn_analise.pack(side="left", padx=6, pady=8)

        self.btn_tecnica = ctk.CTkButton(
            nav,
            text="Análise Técnica",
            command=lambda: self._mostrar_tela("tecnica"),
        )
        self.btn_tecnica.pack(side="left", padx=6, pady=8)

        self.btn_importacao = ctk.CTkButton(
            nav,
            text="Importação de Dados",
            command=lambda: self._mostrar_tela("importacao"),
        )
        self.btn_importacao.pack(side="left", padx=6, pady=8)

        self.btn_carteira = ctk.CTkButton(
            nav,
            text="Carteira e Posições",
            command=lambda: self._mostrar_tela("carteira"),
        )
        self.btn_carteira.pack(side="left", padx=6, pady=8)

        self.container = ctk.CTkFrame(self)
        self.container.grid(row=1, column=0, padx=16, pady=(6, 16), sticky="nsew")
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(0, weight=1)

        self.frame_cadastro = AssetsView(self.container, conn=self.conn, caminho_db=caminho_db)
        self.frame_cadastro.grid(row=0, column=0, sticky="nsew")

        self.frame_graham = GrahamView(self.container, conn=self.conn)
        self.frame_graham.grid(row=0, column=0, sticky="nsew")

        self.frame_barsi = BarsiView(self.container, conn=self.conn)
        self.frame_barsi.grid(row=0, column=0, sticky="nsew")

        self.frame_analise = AnalysisView(self.container, conn=self.conn)
        self.frame_analise.grid(row=0, column=0, sticky="nsew")

        self.frame_tecnica = TechnicalView(self.container, conn=self.conn)
        self.frame_tecnica.grid(row=0, column=0, sticky="nsew")

        self.frame_importacao = ImportView(self.container, conn=self.conn, caminho_db=caminho_db)
        self.frame_importacao.grid(row=0, column=0, sticky="nsew")

        self.frame_carteira = PortfolioView(self.container, conn=self.conn)
        self.frame_carteira.grid(row=0, column=0, sticky="nsew")

        self._mostrar_tela("cadastro")
        if hasattr(self.frame_cadastro, "atualizar_lista"):
            self.frame_cadastro.atualizar_lista()

    def _mostrar_tela(self, nome: str) -> None:
        if nome == "graham":
            if hasattr(self.frame_graham, "executar_painel"):
                self.frame_graham.executar_painel()
            self.frame_graham.tkraise()
        elif nome == "barsi":
            if hasattr(self.frame_barsi, "executar_painel"):
                self.frame_barsi.executar_painel()
            self.frame_barsi.tkraise()
        elif nome == "analise":
            self.frame_analise.tkraise()
        elif nome == "tecnica":
            self.frame_tecnica.tkraise()
        elif nome == "importacao":
            self.frame_importacao.tkraise()
        elif nome == "carteira":
            if hasattr(self.frame_carteira, "atualizar_posicoes"):
                self.frame_carteira.atualizar_posicoes()
            self.frame_carteira.tkraise()
        else:
            if hasattr(self.frame_cadastro, "atualizar_lista"):
                self.frame_cadastro.atualizar_lista()
            self.frame_cadastro.tkraise()

    def destroy(self):
        try:
            self.conn.close()
        finally:
            super().destroy()


if __name__ == "__main__":
    app = InvestorProApp()
    app.mainloop()