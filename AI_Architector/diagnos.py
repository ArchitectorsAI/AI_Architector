# -*- coding: utf-8 -*-
"""
Завантаження більшої моделі в сховище проєкту (для кращого коду у складних задачах).

Покласти в корінь проєкту і запустити кнопкою Run. Потрібен інтернет.
Програма сама запустить свій сервер Ollama і завантажить модель у ollama_engine/models —
жодних ручних команд і налаштувань.

Яку модель обрати:
  qwen2.5-coder:3b   ~2 ГБ  — помітно краща за 1.5b, швидка;
  qwen2.5-coder:7b   ~4.7 ГБ — найкращий вибір для складних задач, потрібно від 8 ГБ вільної пам'яті;
  qwen2.5-coder:14b  ~9 ГБ  — ще точніша, але повільна на процесорі.
Після завантаження програма сама почне користуватись найбільшою кодовою моделлю.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ai.ollama_manager import ollama_manager

DEFAULT_MODEL = "qwen2.5-coder:7b"


def main():
    try:
        name = input(f"Яку модель завантажити? [Enter = {DEFAULT_MODEL}]: ").strip()
    except EOFError:
        name = ""
    name = name or DEFAULT_MODEL

    print(f"\nЗапускаю сервер і завантажую {name} (може тривати кілька хвилин)...\n")
    if ollama_manager.pull_model(name):
        print(f"\nГОТОВО. Модель {name} додано. Перезапустіть програму, щоб вона її підхопила.")
    else:
        print("\nНе вдалося завантажити модель. Перегляньте повідомлення вище.")

    try:
        print("\nМоделі в сховищі проєкту:", ", ".join(ollama_manager._tags()))
    except Exception:
        pass


if __name__ == "__main__":
    main()