"""Кастомные иконки из PNG-файлов вместо Material Icons"""
import flet as ft

def nav_icon(name: str, size: int = 24):
    """Иконка навигации из assets/icons/nav_*.png"""
    return ft.Image(
        src=f"icons/nav_{name}.png",
        width=size,
        height=size,
        fit=ft.ImageFit.CONTAIN,
    )

def action_icon(name: str, size: int = 20):
    """Иконка действия из assets/icons/action_*.png"""
    return ft.Image(
        src=f"icons/action_{name}.png",
        width=size,
        height=size,
        fit=ft.ImageFit.CONTAIN,
    )

def status_icon(name: str, size: int = 16):
    """Иконка статуса из assets/icons/status_*.png"""
    return ft.Image(
        src=f"icons/status_{name}.png",
        width=size,
        height=size,
        fit=ft.ImageFit.CONTAIN,
    )

def logo_icon(size: int = 80):
    """Логотип приложения"""
    return ft.Image(
        src="icons/logo.png",
        width=size,
        height=size,
        fit=ft.ImageFit.CONTAIN,
    )
