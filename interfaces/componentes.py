"""Componentes reutilizáveis para formulários, diálogos e navegação."""

from collections.abc import Callable, Sequence

import flet as ft

from interfaces.tema import (
    BORDA,
    BRANCO,
    GRAFITE,
    VERMELHO,
)


def campo_texto(label: str, **kwargs) -> ft.TextField:
    """Cria campos consistentes com os formulários do aplicativo."""
    opcoes = {
        "border_radius": 12,
        "border_color": BORDA,
        "focused_border_color": VERMELHO,
        "cursor_color": VERMELHO,
        "filled": True,
        "fill_color": BRANCO,
        "content_padding": 14,
        "text_size": 14,
    }
    opcoes.update(kwargs)
    return ft.TextField(label=label, **opcoes)


def campo_suspenso(label: str, **kwargs) -> ft.Dropdown:
    """Cria seletores com o mesmo acabamento dos campos de texto."""
    opcoes = {
        "border_radius": 12,
        "border_color": BORDA,
        "focused_border_color": VERMELHO,
        "filled": True,
        "fill_color": BRANCO,
        "content_padding": 14,
        "text_size": 14,
    }
    opcoes.update(kwargs)
    return ft.Dropdown(label=label, **opcoes)


def cartao(
    content: ft.Control,
    *,
    padding: int | float = 18,
    bgcolor: str = BRANCO,
    radius: int | float = 18,
    **kwargs,
) -> ft.Container:
    """Base visual para blocos de conteúdo e painéis."""
    return ft.Container(
        content=content,
        padding=padding,
        bgcolor=bgcolor,
        border=ft.Border.all(1, BORDA),
        border_radius=radius,
        **kwargs,
    )


def botao_primario(
    texto: str,
    *,
    on_click: Callable | None = None,
    icon=None,
    expand: bool | None = None,
    disabled: bool = False,
) -> ft.FilledButton:
    """Botão de ação principal no vermelho da marca."""
    return ft.FilledButton(
        texto,
        icon=icon,
        on_click=on_click,
        expand=expand,
        disabled=disabled,
        height=46,
        style=ft.ButtonStyle(
            bgcolor=VERMELHO,
            color=BRANCO,
            shape=ft.RoundedRectangleBorder(radius=12),
        ),
    )


def dialogo_padrao(
    titulo: str,
    *,
    content: ft.Control | None = None,
    actions: Sequence[ft.Control] | None = None,
    modal: bool = True,
    width: int | float | None = None,
    scrollable: bool = False,
    actions_alignment=ft.MainAxisAlignment.END,
) -> ft.AlertDialog:
    """Diálogo com cantos, cores e tipografia consistentes."""
    return ft.AlertDialog(
        modal=modal,
        title=ft.Text(titulo, size=20, weight=ft.FontWeight.BOLD, color=GRAFITE),
        content=ft.Container(width=width, content=content) if width and content else content,
        actions=list(actions or []),
        actions_alignment=actions_alignment,
        bgcolor=BRANCO,
        shape=ft.RoundedRectangleBorder(radius=20),
        elevation=12,
        inset_padding=20,
        scrollable=scrollable,
    )
