# -*- coding: utf-8 -*-
import logging
from typing import Any, Dict, Union
from ai.local_model_client import local_model
from ai.offline_fallback import generate_python_fallback

# Імпортуємо ваш менеджер мов
try:
    from language.lang_manager import lang_manager
except ImportError:
    lang_manager = None

logger = logging.getLogger("PythonGenerator")


class PythonGenerator:
    """Генератор Python-проєктів із підтримкою локальної Ollama-моделі та повною локалізацією."""

    def __init__(self) -> None:
        # Резервні словники перекладів для логів Python-генератора
        self.fallbacks = {
            "uk": {
                "start_gen": "Початок генерації Python-проєкту '{project_name}' через Ollama...",
                "success_ollama": "Успішно отримано код від Ollama!",
                "err_ollama": "Помилка зв'язку з Ollama: {e}",
                "fallback_used": "Використовується резервний генератор...",
                "fallback_code": "# Помилка генерації через Ollama. Перевірте, чи запущена служба.\nimport sys\nprint('Аргументи:', sys.argv[1:])"
            },
            "en": {
                "start_gen": "Starting Python project generation '{project_name}' via Ollama...",
                "success_ollama": "Successfully received code from Ollama!",
                "err_ollama": "Ollama connection error: {e}",
                "fallback_used": "Using fallback generator...",
                "fallback_code": "# Ollama generation error. Check if the service is running.\nimport sys\nprint('Arguments:', sys.argv[1:])"
            },
            "cs": {
                "start_gen": "Zahájení generování projektu Python '{project_name}' přes Ollama...",
                "success_ollama": "Kód byl úspěšně získán z Ollama!",
                "err_ollama": "Chyba připojení k Ollama: {e}",
                "fallback_used": "Používá se záložní generátor...",
                "fallback_code": "# Chyba generování přes Ollama. Zkontrolujte, zda služba běží.\nimport sys\nprint('Argumenty:', sys.argv[1:])"
            },
            "de": {
                "start_gen": "Starte Python-Projektgenerierung '{project_name}' über Ollama...",
                "success_ollama": "Erfolgreich Code von Ollama erhalten!",
                "err_ollama": "Ollama-Verbindungsfehler: {e}",
                "fallback_used": "Verwende Fallback-Generator...",
                "fallback_code": "# Ollama-Generierungsfehler. Überprüfen Sie, ob der Dienst läuft.\nimport sys\nprint('Argumente:', sys.argv[1:])"
            },
            "es": {
                "start_gen": "Iniciando generación del proyecto Python '{project_name}' vía Ollama...",
                "success_ollama": "¡Código recibido con éxito desde Ollama!",
                "err_ollama": "Error de conexión con Ollama: {e}",
                "fallback_used": "Usando generador de respaldo...",
                "fallback_code": "# Error de generación de Ollama. Verifique si el servicio está en ejecución.\nimport sys\nprint('Argumentos:', sys.argv[1:])"
            },
            "fr": {
                "start_gen": "Démarrage de la génération du projet Python '{project_name}' via Ollama...",
                "success_ollama": "Code reçu avec succès d'Ollama !",
                "err_ollama": "Erreur de connexion Ollama : {e}",
                "fallback_used": "Utilisation du générateur de secours...",
                "fallback_code": "# Erreur de génération Ollama. Vérifiez si le service est en cours d'exécution.\nimport sys\nprint('Arguments :', sys.argv[1:])"
            },
            "it": {
                "start_gen": "Avvio della generazione del progetto Python '{project_name}' tramite Ollama...",
                "success_ollama": "Codice ricevuto con successo da Ollama!",
                "err_ollama": "Errore di connessione a Ollama: {e}",
                "fallback_used": "Utilizzo del generatore di riserva...",
                "fallback_code": "# Errore di generazione Ollama. Controlla se il servizio è in esecuzione.\nimport sys\nprint('Argomenti:', sys.argv[1:])"
            },
            "ja": {
                "start_gen": "Ollama経由でPythonプロジェクト '{project_name}' の生成を開始しています...",
                "success_ollama": "Ollamaから正常にコードを受信しました！",
                "err_ollama": "Ollama接続エラー: {e}",
                "fallback_used": "フォールバックジェネレーターを使用しています...",
                "fallback_code": "# Ollamaの生成エラー。サービスが実行されているか確認してください。\nimport sys\nprint('引数:', sys.argv[1:])"
            },
            "nl": {
                "start_gen": "Start generatie van Python-project '{project_name}' via Ollama...",
                "success_ollama": "Code succesvol ontvangen van Ollama!",
                "err_ollama": "Ollama-verbindingsfout: {e}",
                "fallback_used": "Fallback-generator wordt gebruikt...",
                "fallback_code": "# Ollama-generatiefout. Controleer of de service actief is.\nimport sys\nprint('Argumenten:', sys.argv[1:])"
            },
            "pl": {
                "start_gen": "Rozpoczynanie generowania projektu Python '{project_name}' przez Ollama...",
                "success_ollama": "Pomyślnie odebrano kod z Ollama!",
                "err_ollama": "Błąd połączenia z Ollama: {e}",
                "fallback_used": "Używanie generatora zastępczego...",
                "fallback_code": "# Błąd generowania Ollama. Sprawdź, czy usługa jest uruchomiona.\nimport sys\nprint('Argumenty:', sys.argv[1:])"
            },
            "pt": {
                "start_gen": "Iniciando a geração do projeto Python '{project_name}' via Ollama...",
                "success_ollama": "Código recebido com sucesso do Ollama!",
                "err_ollama": "Erro de conexão com o Ollama: {e}",
                "fallback_used": "Usando gerador de fallback...",
                "fallback_code": "# Erro de geração do Ollama. Verifique se o serviço está em execução.\nimport sys\nprint('Argumentos:', sys.argv[1:])"
            },
            "zh": {
                "start_gen": "开始通过 Ollama 生成 Python 项目 '{project_name}'...",
                "success_ollama": "成功从 Ollama 接收到代码！",
                "err_ollama": "Ollama 连接错误：{e}",
                "fallback_used": "正在使用备用生成器...",
                "fallback_code": "# Ollama 生成错误。请检查服务是否正在运行。\nimport sys\nprint('参数：', sys.argv[1:])"
            }
        }

    def _get_text(self, key, lang=None, **kwargs):
        """Отримує локалізований рядок через LanguageManager або внутрішні fallback-словники."""
        text = None
        if not lang and lang_manager:
            lang = getattr(lang_manager, "current_lang", "uk")
        elif not lang:
            lang = "uk"

        if lang_manager and hasattr(lang_manager, "get_dict"):
            try:
                trans_dict = lang_manager.get_dict()
                if trans_dict and key in trans_dict:
                    text = trans_dict[key]
            except Exception as e:
                logger.debug(f"LangManager get_dict error: {e}")

        if not text:
            lang_dict = self.fallbacks.get(lang, self.fallbacks["en"])
            text = lang_dict.get(key, self.fallbacks["en"].get(key, key))

        return text.format(**kwargs)

    @staticmethod
    def _clean_code(raw_code: str) -> str:
        """Витягує чистий Python-код, видаляючи лише markdown-обгортки (```python ... ```)."""
        code = raw_code.strip()

        if "```" in code:
            parts = code.split("```")
            for i in range(1, len(parts), 2):
                block = parts[i].strip()
                if block.startswith("python"):
                    block = block[6:].strip()
                if block:
                    code = block
                    break

        lines = code.splitlines()
        cleaned_lines = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("```"):
                continue
            cleaned_lines.append(line)

        return "\n".join(cleaned_lines).strip()

    def generate_python_project(
            self,
            prompt_or_dict: Union[str, Dict[str, Any]],
            context: str = "",
            project_name: str = "AI_Generated_App",
    ) -> Dict[str, Any]:
        """Основний метод генерації Python-проєкту з повною локалізацією логів."""
        if isinstance(prompt_or_dict, dict):
            data = prompt_or_dict
            project_name = data.get("project_name", project_name)
            prompt = data.get("prompt", "")
        else:
            prompt = prompt_or_dict

        # Отримуємо поточну активну мову з інтерфейсу
        lang = "uk"
        if isinstance(prompt_or_dict, dict) and "language" in prompt_or_dict:
            lang = prompt_or_dict.get("language")
        elif lang_manager:
            lang = getattr(lang_manager, "current_lang", "uk")

        logger.info(self._get_text("start_gen", lang, project_name=project_name))

        system_prompt = (
            "You are an expert Python developer and code generator. "
            "Your task is to write clean, executable Python code. "
            "CRITICAL: Return ONLY valid Python code. Do not include markdown if possible, "
            "or use standard ```python ... ``` blocks. Do not include long conversational introductions."
        )

        full_prompt = (
            f"Назва проєкту: {project_name}\nКонтекст: {context}\nЗавдання:"
            f" {prompt}"
        )

        code = ""
        source = "Local Ollama (phi3)"

        try:
            generated_code = local_model.generate_response(full_prompt, system_prompt)
            if generated_code and len(generated_code.strip()) > 0:
                code = self._clean_code(generated_code)
                logger.info(self._get_text("success_ollama", lang))
        except Exception as e:
            logger.warning(self._get_text("err_ollama", lang, e=e))

        if not code:
            logger.info(self._get_text("fallback_used", lang))
            code = generate_python_fallback(prompt, context)
            source = "Offline Fallback Generator"

        return {
            "status": "success",
            "project_name": project_name,
            "code": code,
            "code_content": code,
            "source": source,
        }

    def generate_code(self, prompt: str, context: str = "") -> str:
        res = self.generate_python_project(prompt, context)
        return res.get("code_content", "")

    @staticmethod
    def _fallback_generation(prompt: str, project_name: str) -> str:
        return f'''# -*- coding: utf-8 -*-
"""
Автоматично згенеровано AI Architector Workspace (Fallback Mode)
Проєкт: {project_name}
Запит: {prompt}
"""

import sys
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("{project_name}")

def main():
    logger.info("Запуск модуля {project_name}...")
    print("=== AI Architector Workspace ===")
    print("Модуль згенеровано через резервний генератор.")

if __name__ == "__main__":
    main()
'''


python_generator = PythonGenerator()