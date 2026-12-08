"""Tokens visuais e configuração da identidade do Bar Resenhudo."""

import flet as ft


VERMELHO = "#E8493F"
VERMELHO_ESCURO = "#C93630"
GRAFITE = "#252525"
BRANCO = "#FFFFFF"
FUNDO = "#F5F5F5"
CINZA = "#777777"
VERDE = "#269B67"
AMARELO = "#FFC857"
BORDA = "#E8E8E8"
VERMELHO_CLARO = "#FDEBE9"


def configurar_pagina(page: ft.Page) -> None:
    """Aplica a paleta e os padrões básicos da janela desktop."""
    page.title = "Bar Resenhudo"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=VERMELHO)
    page.bgcolor = FUNDO
    page.padding = 24
    page.scroll = ft.ScrollMode.AUTO
    if not page.web:
        page.window.width = 1280
        page.window.height = 820
