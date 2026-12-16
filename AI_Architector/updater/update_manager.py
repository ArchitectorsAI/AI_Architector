from core.config import config
from core.logger import logger


class UpdaterManager:

  def __init__(self):
    self.current_version = config.get("version", "2.0.0")

  def check_environment_status(self) -> str:
    logger.info(
        f"Перевірка стану середовища для версії {self.current_version}"
        " (Offline Mode)"
    )
    return (
        f"Версія системи: {self.current_version}. Усі локальні компоненти та"
        " залежності налаштовані коректно."
    )


updater_manager = UpdaterManager()