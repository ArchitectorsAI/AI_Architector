import threading
import time
from core.logger import logger


class BackgroundService:

  def __init__(self):
    self._running = False

  def start_monitoring(self):
    self._running = True
    threading.Thread(target=self._loop, daemon=True).start()

  def _loop(self):
    while self._running:
      # Фоновий моніторинг середовища
      time.sleep(60)

  def stop(self):
    self._running = False


background_service = BackgroundService()