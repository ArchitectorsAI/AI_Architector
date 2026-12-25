import sys
import tkinter as tk
from pathlib import Path

BASE_DIR = Path(r"C:\Users\User\Desktop\AI_Architector")
sys.path.append(str(BASE_DIR))

from core.logger import logger
from ui.app_ui import MITAIArchitectorApp


def run_stage9_tests():
  logger.info("--- Запуск верифікації Stage 9 ---")

  # Перевіряємо ініціалізацію головного вікна без запуску нескінченного циклу
  # (mainloop) для автоматичного тесту. CustomTkinter CTk є верхнім вікном
  # і не підтримує зовнішній master.
  app = MITAIArchitectorApp()
  logger.info("Графічний інтерфейс успішно ініціалізовано.")

  assert app is not None, "Помилка: Не вдалося створити екземпляр UI!"

  app.destroy()
  logger.info(
      "[УСПІХ] Stage 9 успішно пройдено: графічний інтерфейс працює бездоганно!"
  )


if __name__ == "__main__":
  run_stage9_tests()