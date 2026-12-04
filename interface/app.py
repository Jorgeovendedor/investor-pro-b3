import customtkinter as ctk
from config import APP_TITLE
from interface.views.assets_view import AssetsView


class InvestorProApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title(APP_TITLE)
        self.geometry("1220x760")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1)

        self.content = ctk.CTkFrame(self, corner_radius=10)
        self.content.grid(row=0, column=1, sticky="nsew", padx=12, pady=12)

        self._build_sidebar()
        self.show_section("Ativos B3")

    def _build_sidebar(self) -> None:
        title = ctk.CTkLabel(
            self.sidebar,
            text=APP_TITLE,
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        title.grid(row=0, column=0, padx=16, pady=(20, 12))

        sections = [
            "Painel",
            "Ativos B3",
            "Análise de Investimentos",
            "Análise Técnica",
            "Carteira",
            "Opções",
            "Relatórios",
            "Configurações",
        ]
        for idx, name in enumerate(sections, start=1):
            btn = ctk.CTkButton(
                self.sidebar,
                text=name,
                anchor="w",
                command=lambda s=name: self.show_section(s),
            )
            btn.grid(row=idx, column=0, padx=14, pady=5, sticky="ew")

    def show_section(self, section_name: str) -> None:
        for widget in self.content.winfo_children():
            widget.destroy()

        if section_name == "Ativos B3":
            view = AssetsView(self.content)
            view.pack(fill="both", expand=True)
            return

        header = ctk.CTkLabel(
            self.content,
            text=section_name,
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        header.pack(anchor="w", padx=20, pady=(20, 10))

        info = ctk.CTkLabel(
            self.content,
            text="Módulo inicializado. Conecte os serviços de dados e análise desta tela.",
        )
        info.pack(anchor="w", padx=20, pady=6)