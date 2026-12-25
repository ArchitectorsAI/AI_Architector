import sys
from pathlib import Path

BASE_DIR = Path(r"C:\Users\User\Desktop\AI_Architector")
sys.path.append(str(BASE_DIR))

from core.logger import logger
from knowledge.knowledge_base import knowledge_base


def run_stage4_tests():
  logger.info("--- Запуск верифікації Stage 4 ---")

  # 1. Перевіряємо отримання інформації про існуючий компонент (Button)
  button_info = knowledge_base.get_component_info("Button")
  logger.info(f"Інформація про Button: {button_info}")

  assert button_info is not None, "Помилка: Компонент Button не знайдено!"
  assert (
      button_info["category"] == "User Interface"
  ), "Помилка категорії Button!"
  assert "Click()" in button_info["events"], "Помилка: Відсутня подія Click()!"

  # 2. Перевіряємо отримання інформації про TinyDB
  tinydb_info = knowledge_base.get_component_info("TinyDB")
  logger.info(f"Інформація про TinyDB: {tinydb_info}")
  assert tinydb_info is not None, "Помилка: Компонент TinyDB не знайдено!"
  assert (
      "StoreValue(tag, value)" in tinydb_info["methods"]
  ), "Помилка методу TinyDB!"

  # 3. Додаємо новий компонент динамічно
  knowledge_base.add_component_knowledge(
      "Canvas",
      {
          "category": "Drawing and Animation",
          "description": "Полотно для малювання та роботи зі спрайтами.",
          "properties": {
              "BackgroundColor": "Колір фону",
              "PaintColor": "Колір пензля",
          },
          "events": ["Touched(x, y, pegged)", "Dragged(...)"],
          "methods": ["DrawCircle(x, y, r, fill)", "Clear()"],
          "examples": ["Створення інтерактивної дошки для малювання."],
          "limitations": ["Великі зображення на Canvas можуть споживати багато пам'яті."],
          "source": "MIT App Inventor Official Reference",
      },
  )

  canvas_info = knowledge_base.get_component_info("Canvas")
  assert canvas_info is not None, "Помилка додавання нового компонента Canvas!"
  logger.info(f"Успішно перевірено доданий Canvas: {canvas_info['description']}")

  logger.info(
      "[УСПІХ] Stage 4 успішно пройдено: база знань MIT App Inventor працює"
      " бездоганно!"
  )


if __name__ == "__main__":
  run_stage4_tests()