# -*- coding: utf-8 -*-
"""Presentation-ready one-click scenarios shared by desktop and Web."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class QuickPreset:
    key: str
    mode: str
    label: str
    label_en: str
    prompt: str
    app_name: str = ""
    sample_input: str = ""


QUICK_PRESETS = (
    QuickPreset(
        key="landing",
        mode="web",
        label="Лендінг стартапу",
        label_en="Startup landing",
        prompt=(
            "Створи професійний односторінковий лендінг для SaaS-стартапу: hero-секція з CTA, "
            "три переваги, тарифна картка, форма підписки та адаптивна верстка. "
            "Використовуй лише HTML, CSS і JavaScript у одному файлі."
        ),
        app_name="Pulse SaaS",
    ),
    QuickPreset(
        key="calculator",
        mode="python",
        label="Калькулятор %",
        label_en="Percentage calculator",
        prompt=(
            "Напиши Python-калькулятор відсотків і суми двох чисел. Приймай аргументи "
            "командного рядка, валідуй числові значення та виводь зрозумілий результат."
        ),
        app_name="Калькулятор відсотків",
        sample_input="1250 15",
    ),
    QuickPreset(
        key="game",
        mode="web",
        label="Мінігра 2048",
        label_en="2048 mini-game",
        prompt=(
            "Створи мінігру 2048 на JavaScript у одному HTML-файлі: сітка 4×4, керування "
            "стрілками та свайпами, рух плиток, рахунок, перезапуск і адаптивний інтерфейс."
        ),
        app_name="2048 Neon",
    ),
    QuickPreset(
        key="telegram",
        mode="python",
        label="Telegram-бот",
        label_en="Telegram bot",
        prompt=(
            "Створи Telegram-бот на Python з модулем python-telegram-bot: команди /start і "
            "/help, обробка текстового повідомлення, обробка помилок та конфігурація токена "
            "через змінну оточення TELEGRAM_BOT_TOKEN."
        ),
        app_name="Telegram Assistant",
        sample_input="Привіт",
    ),
    QuickPreset(
        key="android",
        mode="android",
        label="Android Finance",
        label_en="Android finance",
        prompt=(
            "Створи Android-застосунок «Фінансовий калькулятор» для розрахунку суми та "
            "відсотка. Побудуй сучасний інтерфейс програмно на Java, перевіряй ввід і "
            "показуй результат."
        ),
        app_name="Фінансовий калькулятор",
    ),
)

QUICK_PRESETS_BY_KEY = {preset.key: preset for preset in QUICK_PRESETS}
