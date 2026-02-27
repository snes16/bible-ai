import flet as ft
import httpx
import json
import asyncio
from datetime import datetime

API_URL = "http://localhost:8000"

# Настройки по умолчанию
DEFAULT_LLM = "gemini"
DEFAULT_MODEL = ""


def main(page: ft.Page):
    page.title = "Bible AI"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.fonts = {
        "Serif": "https://fonts.gstatic.com/s/merriweather/v30/u-440qyriQwlOrhSvowK_l5-fCZM.woff2"
    }


    history = []  # [{question, answer, verses, time}]
    settings = {
        "llm_provider": DEFAULT_LLM,
        "api_key": "",
        "model_name": DEFAULT_MODEL,
    }

    # --- Цвета темы ---
    def colors():
        dark = page.theme_mode == ft.ThemeMode.DARK
        return {
            "bg": "#1a1a2e" if dark else "#fdf6ec",
            "surface": "#16213e" if dark else "#ffffff",
            "primary": "#c8a96e" if dark else "#8b5e3c",
            "secondary": "#0f3460" if dark else "#f0e6d3",
            "text": "#e0d5c5" if dark else "#2c1810",
            "subtext": "#9a8a7a" if dark else "#7a6a5a",
            "border": "#2a2a4a" if dark else "#e0d0c0",
            "bubble_q": "#c8a96e" if dark else "#8b5e3c",
            "bubble_a": "#1e2a4a" if dark else "#f5ede0",
            "input_bg": "#0d1b2a" if dark else "#ffffff",
        }


    # Шапка
    header_title = ft.Text(
        "✝ Bible AI",
        size=20,
        weight=ft.FontWeight.BOLD,
        font_family="Serif",
    )

    theme_btn = ft.IconButton(
        icon=ft.Icons.DARK_MODE,
        tooltip="Переключить тему",
    )

    settings_btn = ft.IconButton(
        icon=ft.Icons.SETTINGS,
        tooltip="Настройки",
    )

    header = ft.Container(
        content=ft.Row(
            [header_title, ft.Row([theme_btn, settings_btn])],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        padding=ft.padding.symmetric(horizontal=16, vertical=12),
        border=ft.border.only(bottom=ft.BorderSide(1)),
    )

    history_list = ft.ListView(spacing=4, padding=8)

    history_panel = ft.Container(
        content=ft.Column(
            [
                ft.Text("История", size=13, weight=ft.FontWeight.BOLD),
                ft.Divider(height=1),
                history_list,
            ],
            spacing=4,
        ),
        width=200,
        padding=8,
        border=ft.border.only(right=ft.BorderSide(1)),
        visible=False,  # на мобиле скрыта по умолчанию
    )

    chat_list = ft.ListView(
        spacing=12,
        padding=ft.padding.symmetric(horizontal=16, vertical=12),
        auto_scroll=True,
        expand=True,
    )

    verses_list = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO)

    verses_panel = ft.Container(
        content=ft.Column(
            [
                ft.Text("Стихи из Библии", size=13, weight=ft.FontWeight.BOLD),
                ft.Divider(height=1),
                verses_list,
            ],
            spacing=4,
            scroll=ft.ScrollMode.AUTO,
        ),
        width=240,
        padding=12,
        border=ft.border.only(left=ft.BorderSide(1)),
        visible=False,
    )

    question_field = ft.TextField(
        hint_text="Задай вопрос Библии...",
        multiline=True,
        min_lines=1,
        max_lines=4,
        expand=True,
        border_radius=24,
        content_padding=ft.padding.symmetric(horizontal=16, vertical=10),
        on_click=lambda e: page.run_task(send_question),
    )

    send_btn = ft.IconButton(
        icon=ft.Icons.SEND_ROUNDED,
        tooltip="Отправить",
        on_click=lambda e: page.run_task(send_question),
    )

    loading = ft.ProgressRing(width=24, height=24, visible=False)

    input_row = ft.Container(
        content=ft.Row([question_field, loading, send_btn], spacing=8),
        padding=ft.padding.symmetric(horizontal=16, vertical=10),
        border=ft.border.only(top=ft.BorderSide(1)),
    )

    # --- Функции ---

    def apply_colors():
        c = colors()
        page.bgcolor = c["bg"]
        header.bgcolor = c["surface"]
        header.border = ft.border.only(bottom=ft.BorderSide(1, c["border"]))
        header_title.color = c["primary"]
        history_panel.bgcolor = c["surface"]
        history_panel.border = ft.border.only(right=ft.BorderSide(1, c["border"]))
        verses_panel.bgcolor = c["surface"]
        verses_panel.border = ft.border.only(left=ft.BorderSide(1, c["border"]))
        input_row.bgcolor = c["surface"]
        input_row.border = ft.border.only(top=ft.BorderSide(1, c["border"]))
        question_field.bgcolor = c["input_bg"]
        question_field.color = c["text"]
        question_field.hint_style = ft.TextStyle(color=c["subtext"])
        question_field.border_color = c["border"]
        question_field.focused_border_color = c["primary"]
        send_btn.icon_color = c["primary"]
        theme_btn.icon_color = c["subtext"]
        settings_btn.icon_color = c["subtext"]
        page.update()

    def toggle_theme(e):
        if page.theme_mode == ft.ThemeMode.LIGHT:
            page.theme_mode = ft.ThemeMode.DARK
            theme_btn.icon = ft.Icons.LIGHT_MODE
        else:
            page.theme_mode = ft.ThemeMode.LIGHT
            theme_btn.icon = ft.Icons.DARK_MODE
        apply_colors()


    def make_bubble_question(text: str):
        c = colors()
        return ft.Row(
            [
                ft.Container(expand=True),  # пустой спейсер слева
                ft.Container(
                    content=ft.Text(text, color="#ffffff", size=14, selectable=True),
                    bgcolor=c["bubble_q"],
                    border_radius=ft.border_radius.only(
                        top_left=16, top_right=4, bottom_left=16, bottom_right=16
                    ),
                    padding=ft.padding.symmetric(horizontal=14, vertical=10),
                    width=320,
                ),
            ],
        )

    def make_bubble_answer(text: str):
        c = colors()
        return ft.Row(
            [
                ft.Container(
                    content=ft.Text(text, color=c["text"], size=14, selectable=True),
                    bgcolor=c["bubble_a"],
                    border_radius=ft.border_radius.only(
                        top_left=4, top_right=16, bottom_left=16, bottom_right=16
                    ),
                    padding=ft.padding.symmetric(horizontal=14, vertical=10),
                    width=320,
                    border=ft.border.all(1, c["border"]),
                ),
                ft.Container(expand=True),  
            ],
        )

    def show_verses(verses: list):
        c = colors()
        verses_list.controls.clear()
        for v in verses:
            score_pct = int(v["score"] * 100)
            verses_list.controls.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(
                                v["source"],
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=c["primary"],
                            ),
                            ft.Text(v["text"], size=12, color=c["text"]),
                            ft.Text(
                                f"Релевантность: {score_pct}%",
                                size=10,
                                color=c["subtext"],
                            ),
                        ],
                        spacing=4,
                    ),
                    bgcolor=c["secondary"],
                    border_radius=8,
                    padding=10,
                    border=ft.border.all(1, c["border"]),
                )
            )
        verses_panel.visible = True
        page.update()

    def add_to_history(question: str, answer: str, verses: list):
        time_str = datetime.now().strftime("%H:%M")
        entry = {
            "question": question,
            "answer": answer,
            "verses": verses,
            "time": time_str,
        }
        history.append(entry)

        c = colors()
        idx = len(history) - 1

        def on_history_click(e, i=idx):
            item = history[i]
            chat_list.controls.clear()
            chat_list.controls.append(make_bubble_question(item["question"]))
            chat_list.controls.append(make_bubble_answer(item["answer"]))
            show_verses(item["verses"])
            page.update()

        history_list.controls.append(
            ft.Container(
                content=ft.Column(
                    [
                        ft.Text(
                            question[:30] + "..." if len(question) > 30 else question,
                            size=12,
                            color=c["text"],
                            max_lines=2,
                        ),
                        ft.Text(time_str, size=10, color=c["subtext"]),
                    ],
                    spacing=2,
                ),
                padding=ft.padding.symmetric(horizontal=8, vertical=6),
                border_radius=8,
                on_click=on_history_click,
                ink=True,
            )
        )
        history_panel.visible = True
        page.update()

    async def send_question():
        question = question_field.value.strip()
        if not question:
            return

        if not settings["api_key"] and settings["llm_provider"] != "ollama":
            show_snack("Сначала введи API ключ в настройках ⚙️")
            return

        # Блокируем ввод
        question_field.value = ""
        question_field.disabled = True
        send_btn.disabled = True
        loading.visible = True
        page.update()

        # Показываем вопрос в чате
        chat_list.controls.append(make_bubble_question(question))
        page.update()

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(
                    f"{API_URL}/ask",
                    json={
                        "question": question,
                        "llm_provider": settings["llm_provider"],
                        "api_key": settings["api_key"] or None,
                        "model_name": settings["model_name"] or None,
                    },
                )

            if response.status_code == 200:
                data = response.json()
                answer = data["answer"]
                verses = data["verses_used"]

                chat_list.controls.append(make_bubble_answer(answer))
                show_verses(verses)
                add_to_history(question, answer, verses)

            elif response.status_code == 503:
                show_snack("Библия не проиндексирована. Запусти indexer.py на сервере.")
            else:
                detail = response.json().get("detail", "Неизвестная ошибка")
                show_snack(f"Ошибка: {detail}")

        except httpx.ConnectError:
            show_snack(
                "Не удалось подключиться к серверу. Проверь что main.py запущен."
            )
        except Exception as e:
            show_snack(f"Ошибка: {str(e)}")
        finally:
            question_field.disabled = False
            send_btn.disabled = False
            loading.visible = False
            page.update()

    def show_snack(message: str):
        page.snack_bar = ft.SnackBar(
            content=ft.Text(message),
            duration=4000,
        )
        page.snack_bar.open = True
        page.update()

    def open_settings(e):
        provider_dropdown = ft.Dropdown(
            label="LLM провайдер",
            value=settings["llm_provider"],
            options=[
                ft.dropdown.Option("claude", "Claude (Anthropic)"),
                ft.dropdown.Option("gemini", "Gemini (Google)"),
                ft.dropdown.Option("groq", "Groq (бесплатный)"),
                ft.dropdown.Option("ollama", "Ollama (локальный)"),
            ],
            width=280,
        )

        api_key_field = ft.TextField(
            label="API ключ",
            value=settings["api_key"],
            password=True,
            can_reveal_password=True,
            width=280,
            hint_text="Не нужен для Ollama",
        )

        model_field = ft.TextField(
            label="Модель (необязательно)",
            value=settings["model_name"],
            width=280,
            hint_text="Оставь пустым для модели по умолчанию",
        )

        server_field = ft.TextField(
            label="Адрес сервера",
            value=API_URL,
            width=280,
        )

        def close_dialog():
            settings_dialog.open = False
            page.update()

        def save_settings(e):
            global API_URL
            settings["llm_provider"] = provider_dropdown.value
            settings["api_key"] = api_key_field.value.strip()
            settings["model_name"] = model_field.value.strip()
            API_URL = server_field.value.strip()
            close_dialog()
            show_snack("Настройки сохранены ✓")

        settings_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Настройки", font_family="Serif"),
            content=ft.Column(
                [
                    provider_dropdown,
                    api_key_field,
                    model_field,
                    ft.Divider(),
                    server_field,
                ],
                spacing=12,
                tight=True,
            ),
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: close_dialog()),
                ft.FilledButton("Сохранить", on_click=save_settings),
            ],
        )

        page.overlay.append(settings_dialog)
        settings_dialog.open = True
        page.update()

    def show_welcome():
        c = colors()
        chat_list.controls.append(
            ft.Container(
                content=ft.Column(
                    [
                        ft.Text("✝", size=40, text_align=ft.TextAlign.CENTER),
                        ft.Text(
                            "Добро пожаловать в Bible AI",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER,
                            font_family="Serif",
                            color=c["primary"],
                        ),
                        ft.Text(
                            "Задай любой вопрос и получи ответ,\nосновананный на Библии",
                            size=13,
                            text_align=ft.TextAlign.CENTER,
                            color=c["subtext"],
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                ),
                padding=40,
            )
        )

    # --- Привязка событий ---
    theme_btn.on_click = toggle_theme
    settings_btn.on_click = open_settings

    # --- Сборка UI ---
    body = ft.Row(
        [
            history_panel,
            ft.Column([chat_list, input_row], expand=True, spacing=0),
            verses_panel,
        ],
        expand=True,
        spacing=0,
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    page.add(ft.Column([header, body], expand=True, spacing=0))

    apply_colors()
    show_welcome()
    page.update()


if __name__ == "__main__":
    # Явно указываем режим открытия: в отдельном окне Flet
    ft.app(target=main, view=ft.AppView.FLET_APP)
