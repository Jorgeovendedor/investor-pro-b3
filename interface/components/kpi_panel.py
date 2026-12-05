from __future__ import annotations

import customtkinter as ctk


STATUS_CORES: dict[str, tuple[str, str]] = {
    "favoravel": ("#166534", "#DCFCE7"),
    "atencao": ("#92400E", "#FEF3C7"),
    "desfavoravel": ("#991B1B", "#FEE2E2"),
    "insuficiente": ("#374151", "#E5E7EB"),
    "neutro": ("#1E3A8A", "#DBEAFE"),
}


class StatusBadge(ctk.CTkLabel):
    """Selo visual compacto para status de indicadores e classificações."""

    def __init__(self, master, texto: str = "N/D", nivel: str = "insuficiente", **kwargs):
        fg_txt, bg_badge = STATUS_CORES.get(nivel, STATUS_CORES["insuficiente"])
        super().__init__(
            master,
            text=texto,
            text_color=fg_txt,
            fg_color=bg_badge,
            corner_radius=6,
            padx=8,
            pady=2,
            font=ctk.CTkFont(size=11, weight="bold"),
            **kwargs,
        )

    def atualizar(self, texto: str, nivel: str) -> None:
        fg_txt, bg_badge = STATUS_CORES.get(nivel, STATUS_CORES["insuficiente"])
        self.configure(text=texto, text_color=fg_txt, fg_color=bg_badge)


class KpiCard(ctk.CTkFrame):
    """Cartão de métrica principal (KPI) com título, valor, subtítulo e selo."""

    def __init__(
        self,
        master,
        titulo: str,
        valor: str = "N/D",
        subtitulo: str = "",
        badge_texto: str = "Dados insuficientes",
        badge_nivel: str = "insuficiente",
        **kwargs,
    ):
        super().__init__(master, corner_radius=10, border_width=1, border_color="#CBD5E1", **kwargs)
        self.grid_columnconfigure(0, weight=1)

        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.grid(row=0, column=0, padx=12, pady=(10, 2), sticky="ew")
        topo.grid_columnconfigure(0, weight=1)

        self.lbl_titulo = ctk.CTkLabel(
            topo,
            text=titulo.upper(),
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#475569",
            anchor="w",
        )
        self.lbl_titulo.grid(row=0, column=0, sticky="w")

        self.badge = StatusBadge(topo, texto=badge_texto, nivel=badge_nivel)
        self.badge.grid(row=0, column=1, sticky="e")

        self.lbl_valor = ctk.CTkLabel(
            self,
            text=valor,
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        )
        self.lbl_valor.grid(row=1, column=0, padx=12, pady=(2, 2), sticky="w")

        self.lbl_subtitulo = ctk.CTkLabel(
            self,
            text=subtitulo,
            font=ctk.CTkFont(size=11),
            text_color="#64748B",
            anchor="w",
        )
        self.lbl_subtitulo.grid(row=2, column=0, padx=12, pady=(0, 10), sticky="w")

    def atualizar(
        self,
        valor: str,
        subtitulo: str,
        badge_texto: str,
        badge_nivel: str,
    ) -> None:
        self.lbl_valor.configure(text=valor)
        self.lbl_subtitulo.configure(text=subtitulo)
        self.badge.atualizar(badge_texto, badge_nivel)


class IndicatorTable(ctk.CTkFrame):
    """Grade estruturada de indicadores (Indicador | Observado | Referência | Status)."""

    def __init__(self, master, titulo: str, **kwargs):
        super().__init__(master, corner_radius=10, border_width=1, border_color="#CBD5E1", **kwargs)
        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=2)
        self.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(
            self,
            text=titulo,
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, columnspan=4, padx=12, pady=(10, 6), sticky="w")

        cabecalhos = ("Indicador", "Observado", "Referência / Critério", "Status")
        for col, texto in enumerate(cabecalhos):
            ctk.CTkLabel(
                self,
                text=texto,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="#475569",
                anchor="w" if col != 3 else "e",
            ).grid(
                row=1,
                column=col,
                padx=(12 if col == 0 else 6, 12 if col == 3 else 6),
                pady=(0, 6),
                sticky="ew",
            )

        self._body = ctk.CTkFrame(self, fg_color="transparent")
        self._body.grid(row=2, column=0, columnspan=4, padx=6, pady=(0, 10), sticky="ew")
        self._body.grid_columnconfigure(0, weight=2)
        self._body.grid_columnconfigure(1, weight=1)
        self._body.grid_columnconfigure(2, weight=2)
        self._body.grid_columnconfigure(3, weight=1)

    def set_linhas(self, linhas: list[tuple[str, str, str, str, str]]) -> None:
        """Recebe lista de (indicador, observado, referencia, badge_texto, badge_nivel)."""
        for widget in self._body.winfo_children():
            widget.destroy()

        for idx, (nome, obs, ref, st_txt, st_nivel) in enumerate(linhas):
            bg = "#F8FAFC" if idx % 2 == 0 else "transparent"
            row_frame = ctk.CTkFrame(self._body, fg_color=bg, corner_radius=6)
            row_frame.grid(row=idx, column=0, columnspan=4, padx=4, pady=2, sticky="ew")
            row_frame.grid_columnconfigure(0, weight=2)
            row_frame.grid_columnconfigure(1, weight=1)
            row_frame.grid_columnconfigure(2, weight=2)
            row_frame.grid_columnconfigure(3, weight=1)

            ctk.CTkLabel(row_frame, text=nome, font=ctk.CTkFont(size=12, weight="bold"), anchor="w").grid(
                row=0, column=0, padx=(8, 6), pady=6, sticky="w"
            )
            ctk.CTkLabel(row_frame, text=obs, font=ctk.CTkFont(size=12), anchor="w").grid(
                row=0, column=1, padx=6, pady=6, sticky="w"
            )
            ctk.CTkLabel(
                row_frame, text=ref, font=ctk.CTkFont(size=11), text_color="#475569", anchor="w"
            ).grid(row=0, column=2, padx=6, pady=6, sticky="w")
            StatusBadge(row_frame, texto=st_txt, nivel=st_nivel).grid(
                row=0, column=3, padx=(6, 8), pady=5, sticky="e"
            )


class PillarBreakdownCard(ctk.CTkFrame):
    """Exibe a pontuação obtida vs. peso máximo avaliado por pilar."""

    def __init__(self, master, titulo: str, **kwargs):
        super().__init__(master, corner_radius=10, border_width=1, border_color="#CBD5E1", **kwargs)
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text=titulo,
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=12, pady=(10, 6), sticky="w")

        self._body = ctk.CTkFrame(self, fg_color="transparent")
        self._body.grid(row=1, column=0, padx=12, pady=(0, 10), sticky="ew")
        self._body.grid_columnconfigure(0, weight=1)

    def set_pilares(self, itens: list[tuple[str, float, float]]) -> None:
        """Recebe lista de (rotulo_pilar, pontos_obtidos, peso_maximo)."""
        for widget in self._body.winfo_children():
            widget.destroy()

        for idx, (rotulo, obtido, maximo) in enumerate(itens):
            bloco = ctk.CTkFrame(self._body, fg_color="transparent")
            bloco.grid(row=idx, column=0, pady=4, sticky="ew")
            bloco.grid_columnconfigure(0, weight=1)

            topo = ctk.CTkFrame(bloco, fg_color="transparent")
            topo.grid(row=0, column=0, sticky="ew")
            topo.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(topo, text=rotulo, font=ctk.CTkFont(size=11, weight="bold"), anchor="w").grid(
                row=0, column=0, sticky="w"
            )
            ctk.CTkLabel(
                topo,
                text=f"{obtido:.1f} / {maximo:.1f} pts",
                font=ctk.CTkFont(size=11),
                text_color="#475569",
                anchor="e",
            ).grid(row=0, column=1, sticky="e")

            barra = ctk.CTkProgressBar(bloco, height=8)
            barra.grid(row=1, column=0, pady=(2, 0), sticky="ew")
            progresso = min(max(obtido / maximo, 0.0), 1.0) if maximo > 0 else 0.0
            barra.set(progresso)
