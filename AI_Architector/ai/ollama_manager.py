# -*- coding: utf-8 -*-
"""
Автономний менеджер Ollama для AI Architector.

Покласти в папку ai/ (поруч із mobile_model_client.py і local_model_client.py).

Що робить сам, без участі користувача:
  1. знаходить ollama.exe (спершу в проєкті: ollama_engine/, потім системну інсталяцію);
  2. запускає ВЛАСНИЙ сервер Ollama без чорного вікна на окремому порту (за замовчуванням 11500),
     тож не конфліктує із системною Ollama на 11434;
  3. використовує сховище моделей проєкту (ollama_engine/models);
  4. якщо моделі Qwen там немає — імпортує її з файлу .gguf, що лежить у проєкті;
  5. копіює движок Ollama в ollama_engine/bin, щоб проєкт став переносним;
  6. зупиняє свій сервер при виході з програми.

Налаштування (необов'язкові змінні середовища):
  NOVA_OLLAMA_PORT   — бажаний порт (11500);
  NOVA_OLLAMA_EXE    — явний шлях до ollama.exe;
  NOVA_QWEN_GGUF     — явний шлях до файлу Qwen .gguf;
  NOVA_NO_COPY=1     — не копіювати движок у проєкт;
  NOVA_OLLAMA_KEEP_ALIVE — скільки тримати модель у пам'яті (10m).
"""
import atexit
import logging
import os
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import requests

from core.paths import APP_DATA_DIR, RESOURCE_ROOT, is_frozen

logger = logging.getLogger("OllamaManager")

PROJECT_ROOT = RESOURCE_ROOT
ENGINE_DIR = PROJECT_ROOT / "ollama_engine"
if not ENGINE_DIR.exists():
    ENGINE_DIR = APP_DATA_DIR / "ollama_engine"
MODELS_DIR = ENGINE_DIR / "models"
if not MODELS_DIR.exists():
    MODELS_DIR = APP_DATA_DIR / "ollama_engine" / "models"
BIN_DIR = APP_DATA_DIR / "ollama_engine" / "bin"
LOGS_DIR = APP_DATA_DIR / "logs" / "ollama"

HOST = "127.0.0.1"
DEFAULT_PORT = int(os.environ.get("NOVA_OLLAMA_PORT", "11500"))
QWEN_NAME = "qwen2.5-coder:1.5b"
KEEP_ALIVE = os.environ.get("NOVA_OLLAMA_KEEP_ALIVE", "10m")

SKIP_DIRS = {".venv", "venv", "env", ".git", ".idea", "__pycache__", "node_modules",
             "android_workspace", "sdk", "platforms", "build-tools", "platform-tools"}

# Шаблон чату ChatML — формат, якого очікує Qwen2.5
MODELFILE_TEMPLATE = '''FROM __GGUF__
TEMPLATE """{{ if .System }}<|im_start|>system
{{ .System }}<|im_end|>
{{ end }}{{ if .Prompt }}<|im_start|>user
{{ .Prompt }}<|im_end|>
{{ end }}<|im_start|>assistant
{{ .Response }}<|im_end|>
"""
PARAMETER stop "<|im_start|>"
PARAMETER stop "<|im_end|>"
PARAMETER num_ctx 8192
PARAMETER temperature 0.2
'''


class OllamaManager:

    def __init__(self):
        self.port = None
        self.exe = None
        self.last_error = ""
        self.models_error = ""
        self._proc = None
        self._lock = threading.RLock()
        self._models_ready = False
        self._bg_started = False
        self._atexit_registered = False

    # ------------------------------------------------------------------
    # Адреси
    # ------------------------------------------------------------------

    @property
    def base_url(self):
        return f"http://{HOST}:{self.port or DEFAULT_PORT}"

    def url(self, path):
        return f"{self.base_url}{path}"

    # ------------------------------------------------------------------
    # Службові функції
    # ------------------------------------------------------------------

    @staticmethod
    def _windowless():
        """Параметри запуску без чорного вікна (лише Windows)."""
        if os.name != "nt":
            return 0, None
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = 0  # SW_HIDE
        return flags, info

    @staticmethod
    def _is_ollama(port):
        try:
            return requests.get(f"http://{HOST}:{port}/api/version", timeout=1).status_code == 200
        except Exception:
            return False

    @staticmethod
    def _port_free(port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if os.name != "nt":
                # Щойно зупинений сервер лишає порт у TIME_WAIT; на Linux/macOS це не перешкода.
                # На Windows SO_REUSEADDR НЕ ставимо: там він дозволив би "захопити" зайнятий порт.
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((HOST, port))
                return True
            except OSError:
                return False

    def _choose_port(self):
        """Повертає (порт, чи_там_уже_працює_Ollama)."""
        for port in range(DEFAULT_PORT, DEFAULT_PORT + 20):
            if self._is_ollama(port):
                return port, True
            if self._port_free(port):
                return port, False
        raise RuntimeError(f"немає вільного порту в діапазоні {DEFAULT_PORT}-{DEFAULT_PORT + 19}")

    def _env(self, port):
        env = os.environ.copy()
        env["OLLAMA_MODELS"] = str(MODELS_DIR)
        env["OLLAMA_HOST"] = f"{HOST}:{port}"
        env["OLLAMA_KEEP_ALIVE"] = KEEP_ALIVE
        # Allow CORS for browser direct access (needed for web UI fallback)
        env["OLLAMA_ORIGINS"] = "*"
        return env

    def _tags(self):
        response = requests.get(self.url("/api/tags"), timeout=5)
        response.raise_for_status()
        return [m.get("name", "") for m in response.json().get("models", []) if m.get("name")]

    # ------------------------------------------------------------------
    # Пошук движка та моделі
    # ------------------------------------------------------------------

    @staticmethod
    def _exe_names():
        return {"ollama.exe"} if os.name == "nt" else {"ollama"}

    def _find_in_engine_dir(self):
        if not ENGINE_DIR.exists():
            return None
        names = self._exe_names()
        for dirpath, dirnames, filenames in os.walk(ENGINE_DIR):
            depth = len(Path(dirpath).relative_to(ENGINE_DIR).parts)
            dirnames[:] = [d for d in dirnames if d not in ("models", "logs", "blobs") and depth < 3]
            for f in filenames:
                if f.lower() in names:
                    return str(Path(dirpath) / f)
        return None

    @staticmethod
    def _find_system_engine():
        which = shutil.which("ollama")
        if which:
            return which
        candidates = [
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Ollama" / "ollama.exe",
        ]
        for c in candidates:
            if c.is_file():
                return str(c)
        return None

    def _engine_candidates(self):
        """Усі знайдені ollama.exe за пріоритетом: явний шлях, проєкт, система."""
        result = []
        for candidate in (os.environ.get("NOVA_OLLAMA_EXE"), self._find_in_engine_dir(), self._find_system_engine()):
            if candidate and Path(candidate).is_file() and candidate not in result:
                result.append(candidate)
        return result

    def find_engine(self):
        candidates = self._engine_candidates()
        return candidates[0] if candidates else None

    @staticmethod
    def _find_gguf():
        env_path = os.environ.get("NOVA_QWEN_GGUF")
        if env_path and Path(env_path).is_file():
            return Path(env_path)
        found = []
        roots = []
        for root in (PROJECT_ROOT, APP_DATA_DIR):
            resolved = Path(root).resolve()
            if resolved not in roots:
                roots.append(resolved)
        for root in roots:
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [
                    d for d in dirnames
                    if d not in SKIP_DIRS and d != "ollama_engine" and d != "backups"
                ]
                for f in filenames:
                    low = f.lower()
                    if low.endswith(".gguf") and "qwen" in low:
                        found.append(Path(dirpath) / f)
        found.sort(key=lambda p: (".cache" in p.parts, len(str(p))))
        return found[0] if found else None

    # ------------------------------------------------------------------
    # Запуск сервера
    # ------------------------------------------------------------------

    def _launch(self, exe, port, timeout):
        """Запускає `ollama serve` без вікна і чекає, поки сервер відповість."""
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        LOGS_DIR.mkdir(parents=True, exist_ok=True)

        flags, startup = self._windowless()
        log_file = open(LOGS_DIR / "ollama_server.log", "ab")
        try:
            self._proc = subprocess.Popen(
                [exe, "serve"],
                env=self._env(port),
                stdin=subprocess.DEVNULL,
                stdout=log_file,
                stderr=log_file,
                creationflags=flags,
                startupinfo=startup,
                cwd=str(Path(exe).parent),
            )
        finally:
            log_file.close()
        if not self._atexit_registered:
            atexit.register(self.stop)
            self._atexit_registered = True

        deadline = time.time() + timeout
        while time.time() < deadline:
            code = self._proc.poll()
            if code is not None:
                raise RuntimeError(
                    f"ollama serve завершився з кодом {code}; деталі в {LOGS_DIR / 'ollama_server.log'}"
                )
            if self._is_ollama(port):
                return
            time.sleep(0.3)
        raise RuntimeError(f"сервер Ollama не відповів за {timeout} с")

    def _start_server(self, timeout):
        candidates = self._engine_candidates()
        if not candidates:
            raise RuntimeError(
                "не знайдено ollama.exe. Встановіть Ollama або покладіть її файли в папку ollama_engine\\bin"
            )

        port, already_running = self._choose_port()
        self.port = port
        if already_running:
            self.exe = candidates[0]
            logger.info("Сервер Ollama уже працює на порту %s", port)
            return

        # Пробуємо движки по черзі: якщо скопійований у проєкт виявиться несправним — візьмемо системний
        errors = []
        for exe in candidates:
            try:
                self._launch(exe, port, timeout)
                self.exe = exe
                logger.info("Власний сервер Ollama запущено на порту %s (%s)", port, exe)
                self._maybe_copy_engine(exe)
                return
            except Exception as e:
                errors.append(f"{exe}: {e}")
                logger.warning("Движок %s не запустився: %s", exe, e)
                self.stop()
                self._proc = None
        raise RuntimeError("; ".join(errors))

    def stop(self):
        """Зупиняє сервер, який запустили ми (системну Ollama не чіпаємо)."""
        proc = self._proc
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    # ------------------------------------------------------------------
    # Моделі
    # ------------------------------------------------------------------

    def _import_qwen(self, gguf):
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        modelfile = MODELS_DIR / "Modelfile"
        modelfile.write_text(MODELFILE_TEMPLATE.replace("__GGUF__", gguf.as_posix()), encoding="utf-8")

        flags, startup = self._windowless()
        result = subprocess.run(
            [self.exe, "create", QWEN_NAME, "-f", str(modelfile)],
            env=self._env(self.port),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=900, creationflags=flags, startupinfo=startup, cwd=str(gguf.parent),
        )
        if result.returncode != 0:
            tail = " ".join((result.stderr or result.stdout or "").split())[-300:]
            raise RuntimeError(f"ollama create завершилась з кодом {result.returncode}: {tail}")

    def _ensure_models(self):
        """Один раз за запуск: якщо Qwen немає у сховищі — імпортуємо з .gguf."""
        self.models_error = ""
        try:
            names = self._tags()
            if not any("qwen" in n.lower() for n in names):
                gguf = self._find_gguf()
                if gguf:
                    logger.info("Імпорт моделі Qwen з %s...", gguf)
                    self._import_qwen(gguf)
        except Exception as e:
            self.models_error = str(e)
            logger.warning("Не вдалося підготувати моделі: %s", e)
        self._models_ready = True

    # ------------------------------------------------------------------
    # Копіювання движка в проєкт (переносність)
    # ------------------------------------------------------------------

    def _maybe_copy_engine(self, exe):
        # A public/frozen bundle is intentionally lean. Never copy a multi-
        # gigabyte system installation into the user's profile as a side effect
        # of launching the application or generating a fallback project.
        if os.environ.get("NOVA_NO_COPY") or is_frozen():
            return
        try:
            exe_path = Path(exe).resolve()
            if ENGINE_DIR.resolve() in exe_path.parents:
                return                      # движок уже в проєкті
            if exe_path.parent.name.lower() != "ollama":
                return                      # копіюємо лише папку встановлення Ollama
            if (BIN_DIR / ".complete").exists():
                return
        except Exception:
            return
        threading.Thread(target=self._copy_engine, args=(exe_path.parent,),
                         daemon=True, name="OllamaEngineCopy").start()

    @staticmethod
    def _copy_engine(src):
        tmp = ENGINE_DIR / "bin_tmp"
        try:
            logger.info("Копіюю движок Ollama з %s у проєкт (один раз)...", src)
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.copytree(src, tmp, ignore=shutil.ignore_patterns("unins*", "ollama app.exe", "*.log"))
            shutil.rmtree(BIN_DIR, ignore_errors=True)
            tmp.rename(BIN_DIR)
            (BIN_DIR / ".complete").write_text("ok", encoding="utf-8")
            logger.info("Движок Ollama скопійовано в %s", BIN_DIR)
        except Exception as e:
            logger.warning("Не вдалося скопіювати движок: %s", e)
            shutil.rmtree(tmp, ignore_errors=True)

    # ------------------------------------------------------------------
    # Головний інтерфейс
    # ------------------------------------------------------------------

    def ensure_ready(self, timeout=90):
        """
        Гарантує, що власний сервер Ollama працює (запускає за потреби)
        і що моделі підготовлені. Блокує, поки все не готове.
        Повертає True, якщо сервер працює; причина збою — у self.last_error.
        """
        with self._lock:
            try:
                if self.port is None or not self._is_ollama(self.port):
                    self._start_server(timeout)
                self.last_error = ""
            except Exception as e:
                self.last_error = str(e)
                logger.warning("Ollama не готова: %s", e)
                return False

            if not self._models_ready:
                self._ensure_models()
            return True

    def pull_model(self, name):
        """
        Завантажує модель із бібліотеки Ollama у сховище проєкту (потрібен інтернет).
        Прогрес виводиться в консоль. Повертає True, якщо модель з'явилась у списку.
        """
        if not self.ensure_ready():
            print(f"Не вдалося запустити сервер: {self.last_error}")
            return False
        result = subprocess.run(
            [self.exe, "pull", name],
            env=self._env(self.port),
            cwd=str(Path(self.exe).parent),
            timeout=3600,
            check=False,
        )
        if result.returncode != 0:
            print(f"ollama pull завершився з кодом {result.returncode}. Перевірте інтернет-з'єднання та назву моделі.")
            return False
        try:
            target = name if ":" in name else name + ":latest"
            return target in self._tags()
        except Exception:
            return False

    def start_background(self):
        """Запускає підготовку у фоні (не блокує інтерфейс). Безпечно викликати багато разів."""
        if self._bg_started or os.environ.get("NOVA_NO_AUTOSTART"):
            return
        self._bg_started = True
        threading.Thread(target=self.ensure_ready, daemon=True, name="OllamaManager").start()


ollama_manager = OllamaManager()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    print("Запуск власного сервера Ollama (без вікна)...")
    if ollama_manager.ensure_ready():
        print(f"Готово. Порт: {ollama_manager.port}. Двигун: {ollama_manager.exe}")
        try:
            print("Моделі:", ", ".join(ollama_manager._tags()) or "(порожньо)")
        except Exception as e:
            print("Не вдалося отримати список моделей:", e)
        if ollama_manager.models_error:
            print("Увага:", ollama_manager.models_error)
    else:
        print("НЕ ВДАЛОСЯ:", ollama_manager.last_error)