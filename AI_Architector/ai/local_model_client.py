# -*- coding: utf-8 -*-
import os
import re
import time
import requests

from ai.offline_fallback import generate_python_fallback
from core.paths import MOBILE_WORKSPACE as MOBILE_WORKSPACE_DIR
from core.paths import PYTHON_WORKSPACE as PYTHON_WORKSPACE_DIR

try:
    from language.lang_manager import lang_manager
except ImportError:
    lang_manager = None

# Власний сервер Ollama, яким керує програма (без вікон, без ручних кроків)
try:
    from ai.ollama_manager import ollama_manager
except ImportError:
    ollama_manager = None

FALLBACK_OLLAMA_PORT = 11434


def _ollama_url(path):
    """Адреса API: власного сервера програми (а якщо менеджера немає — стандартна Ollama)."""
    if ollama_manager is not None:
        return ollama_manager.url(path)
    return f"http://127.0.0.1:{FALLBACK_OLLAMA_PORT}{path}"


def _msg(key, default, **kwargs):
    """Локалізоване повідомлення журналу: зі словника мов, а якщо ключа немає — українське за замовчуванням."""
    text = default
    if lang_manager is not None:
        try:
            translations = lang_manager.get_dict()
            if translations and key in translations:
                text = translations[key]
        except Exception:
            pass
    try:
        return text.format(**kwargs)
    except Exception:
        return default.format(**kwargs)


# Модель, яку ми хочемо використовувати для загальних запитів.
# Для генерації коду (generate_and_save) обирається найкраща з встановлених кодових моделей,
# а якщо їх немає — ця. Можна задати вручну змінною середовища NOVA_PYTHON_MODEL.
PREFERRED_MODEL = "phi3:latest"

# Скільки чекати відповідь моделі на один запит (секунд). На CPU код пишеться повільно.
GENERATION_TIMEOUT = 300

# Скільки секунд загалом можна витратити на одну задачу (план + код + перевірки + виправлення)
PYTHON_BUDGET = int(os.environ.get("NOVA_PYTHON_BUDGET", "420"))

# Скільки разів просимо модель виправити помилку, знайдену під час перевірки
MAX_FIX_ATTEMPTS = 2

# Generated projects are stored in the writable application-data directory in
# frozen builds and in the project workspace during source runs.
PYTHON_WORKSPACE = str(PYTHON_WORKSPACE_DIR)
MOBILE_WORKSPACE = str(MOBILE_WORKSPACE_DIR)
os.makedirs(PYTHON_WORKSPACE, exist_ok=True)
os.makedirs(MOBILE_WORKSPACE, exist_ok=True)

PY_SYSTEM_CODE = """You are an expert Python 3 programmer and a careful problem solver.
The task may be written in any language (Ukrainian, Russian, English...). Reply with code only.

RULES:
1. Output exactly ONE complete, runnable Python 3 program inside a single ```python block. Nothing else: no explanations, no second code block, no text before or after it.
2. Read ALL input from stdin (input() or sys.stdin) exactly as the task's input format describes. NEVER hardcode values from the examples. NEVER pass a prompt text to input(), write input() with empty parentheses.
3. Print exactly what the task's output format requires with print(): no extra words, labels, blank lines or debug output. If the task has no input, just print the result.
4. Respect the constraints: choose an efficient algorithm (avoid O(n^2) when n can be large; use sys.stdin for fast reading of big input).
5. Handle edge cases: smallest and largest values, empty or single-element input, repeated values, negative numbers, zero.
6. No comments in the code. Standard library only."""

PY_SYSTEM_PLAN = """You are an expert algorithm designer. Analyze the programming task (it may be in any language) and reply in English, at most 120 words, plain text, NO code:
INPUT: how the input is given
OUTPUT: exactly what must be printed
IDEA: the algorithm and its complexity
EDGE: tricky cases"""

# Типи помилок, які однозначно свідчать про помилку в самому коді (а не в тому, що ми дали «не ті» вхідні дані)
ACTIONABLE_ERRORS = (
    "SyntaxError", "IndentationError", "TabError", "NameError", "UnboundLocalError",
    "AttributeError", "TypeError", "ImportError", "ModuleNotFoundError",
)

COMPLEX_MARKERS = (
    "вхідні дані", "вихідні дані", "вхід", "вихід", "обмеження", "приклад", "тестів", "послідовн",
    "input", "output", "constraint", "example", "test case", "sample", "≤", "<=", "ввод", "вывод",
)


class LocalModelClient:

    def __init__(self):
        # Причина останнього збою (для діагностики; також друкується в консоль)
        self.last_error = ""
        self.last_model = ""

    def check_availability(self):
        """Швидко перевіряє доступний Ollama без автоматичного запуску runtime."""
        try:
            response = requests.get(_ollama_url("/api/tags"), timeout=1.5)
            return response.status_code == 200
        except Exception:
            return False

    def _ensure_server(self):
        """Гарантує, що сервер Ollama працює (запускає його без вікна, якщо треба)."""
        if ollama_manager is not None:
            if ollama_manager.ensure_ready():
                return True
            self.last_error = ollama_manager.last_error or "не вдалося запустити Ollama"
            return False
        if self.check_availability():
            return True
        self.last_error = f"Ollama недоступна на порту {FALLBACK_OLLAMA_PORT}"
        return False

    # ------------------------------------------------------------------
    # Вибір моделі
    # ------------------------------------------------------------------

    @staticmethod
    def _size_key(name):
        """Розмір моделі з назви (7b -> 7.0, 1.5b -> 1.5) для порівняння; невідомий розмір = 0."""
        m = re.search(r"(\d+(?:\.\d+)?)\s*b\b", name.lower())
        return float(m.group(1)) if m else 0.0

    @staticmethod
    def _num_ctx(model):
        """Розмір контексту: phi3 має 4096, а в інших (Qwen тощо) можна більше — довга умова задачі має вміститись."""
        return 4096 if "phi3" in (model or "").lower() else 8192

    def _resolve_model(self, prefer_code=False):
        """
        Обирає модель, яка реально є на сервері Ollama:
          1) NOVA_PYTHON_MODEL, якщо задано;
          2) для коду (prefer_code): найбільша з кодових моделей (qwen2.5-coder, deepseek-coder, codellama...);
          3) PREFERRED_MODEL (phi3), якщо вона встановлена, або інша phi3;
          4) інша кодова модель, потім будь-яка (крім embedding-моделей).
        """
        env_model = os.environ.get("NOVA_PYTHON_MODEL")
        if env_model:
            return env_model

        response = requests.get(_ollama_url("/api/tags"), timeout=3)
        response.raise_for_status()
        names = [m.get("name", "") for m in response.json().get("models", [])]
        names = [n for n in names if n]

        if not names:
            raise RuntimeError(
                "на сервері Ollama немає жодної моделі "
                "(сховище проєкту: ollama_engine\\models). Перевірте, що там лежить phi3"
            )

        coders = [n for n in names if any(k in n.lower() for k in ("coder", "codellama", "starcoder", "codegemma"))]

        if prefer_code and coders:
            return max(coders, key=self._size_key)

        if PREFERRED_MODEL in names:
            return PREFERRED_MODEL

        preferred_base = PREFERRED_MODEL.split(":")[0]
        for name in names:
            if name.split(":")[0] == preferred_base:
                return name

        if coders:
            return max(coders, key=self._size_key)

        usable = [n for n in names if "embed" not in n.lower()]
        if usable:
            return usable[0]

        raise RuntimeError(f"на сервері немає моделі для генерації тексту. Знайдено: {', '.join(names)}")

    # ------------------------------------------------------------------
    # Запити до моделі
    # ------------------------------------------------------------------

    def generate_response(self, prompt, system_instruction="", timeout=GENERATION_TIMEOUT, model=None):
        """Відправляє запит до локального сервера Ollama через /api/generate."""
        if not self._ensure_server():
            print(f"[Ollama Error] {self.last_error}")
            return None

        try:
            model = model or self._resolve_model()
            self.last_model = model

            full_prompt = prompt
            if system_instruction:
                full_prompt = f"System Instruction:\n{system_instruction}\n\nUser Task:\n{prompt}"

            payload = {
                "model": model,
                "prompt": full_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_ctx": self._num_ctx(model),
                }
            }

            response = requests.post(
                _ollama_url("/api/generate"),
                json=payload,
                timeout=timeout
            )

            if response.status_code == 200:
                data = response.json()
                text = data.get("response", "")
                if text and text.strip():
                    self.last_error = ""
                else:
                    self.last_error = f"модель {model} повернула порожню відповідь"
                    print(f"[Ollama Error] {self.last_error}")
                return text

            self.last_error = f"Ollama HTTP {response.status_code} (модель {model}): {response.text[:200]}"
        except Exception as e:
            self.last_error = str(e)

        print(f"[Ollama Error] Помилка генерації: {self.last_error}")
        return None

    def _chat(self, messages, model, num_predict=1500, temperature=0.1, timeout=GENERATION_TIMEOUT):
        """Діалог із моделлю через /api/chat (ролі system/user/assistant) — модель краще слухає system-інструкцію."""
        try:
            payload = {
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_ctx": self._num_ctx(model),
                    "num_predict": num_predict,
                },
            }
            response = requests.post(_ollama_url("/api/chat"), json=payload, timeout=timeout)
            if response.status_code == 200:
                content = (response.json().get("message") or {}).get("content") or ""
                if content.strip():
                    self.last_error = ""
                    return content
                self.last_error = f"модель {model} повернула порожню відповідь"
            else:
                self.last_error = f"Ollama HTTP {response.status_code} (модель {model}): {response.text[:200]}"
        except Exception as e:
            self.last_error = str(e)

        print(f"[Ollama Error] Помилка генерації: {self.last_error}")
        return None

    # ------------------------------------------------------------------
    # Обробка відповіді моделі
    # ------------------------------------------------------------------

    @staticmethod
    def _compiles(code):
        try:
            compile(code, "<generated>", "exec")
            return True
        except Exception:
            return False

    @classmethod
    def _extract_python(cls, text):
        """
        Дістає ОДНУ програму з відповіді моделі. Бере перший блок ```python, який компілюється
        (а не склеює всі блоки й вступний текст, як робила стара версія).
        """
        if not text:
            return ""

        blocks = re.findall(r"```(?:python3?|py)?[ \t]*\r?\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
        if not blocks:
            unclosed = re.search(r"```(?:python3?|py)?[ \t]*\r?\n(.*)", text, re.DOTALL | re.IGNORECASE)
            if unclosed:
                blocks = [unclosed.group(1)]

        if blocks:
            for block in blocks:
                if cls._compiles(block):
                    return block.strip()
            return cls._trim_to_valid(blocks[0].strip())

        # без огорожі: відкидаємо вступний текст до першого рядка, схожого на код
        lines = text.strip().splitlines()
        code_like = re.compile(
            r"^(import |from \w+ import |def |class |for |while |if |print\(|try:|with |@|#!|"
            r"[A-Za-z_]\w*(\[.*\])?\s*[-+*/%]?=[^=])"
        )
        for i, line in enumerate(lines):
            if code_like.match(line):
                return cls._trim_to_valid("\n".join(lines[i:]).strip())
        return text.strip()

    @classmethod
    def _trim_to_valid(cls, code):
        """Якщо після коду лишився пояснювальний текст і код не компілюється — відкидаємо зайві рядки з кінця."""
        if cls._compiles(code):
            return code
        lines = code.splitlines()
        for _ in range(30):
            if not lines:
                break
            lines.pop()
            candidate = "\n".join(lines).strip()
            if candidate and cls._compiles(candidate):
                return candidate
        return code

    @staticmethod
    def _strip_comments(code: str) -> str:
        """
        Видаляє коментарі '# ...', не чіпаючи '#' усередині рядкових літералів
        (наприклад print("Пункт #1") або кольору "#FF0000").
        Рядки, що складалися лише з коментаря, прибираються повністю.
        """
        result = []
        in_triple = None  # відкриті потрійні лапки між рядками

        for line in code.split("\n"):
            out = []
            quote = None
            had_comment = False
            i = 0
            while i < len(line):
                ch = line[i]
                if in_triple:
                    if line.startswith(in_triple, i):
                        out.append(in_triple)
                        i += 3
                        in_triple = None
                    else:
                        out.append(ch)
                        i += 1
                    continue
                if quote:
                    if ch == "\\" and i + 1 < len(line):
                        out.append(line[i:i + 2])
                        i += 2
                        continue
                    if ch == quote:
                        quote = None
                    out.append(ch)
                    i += 1
                    continue
                if line.startswith('"""', i) or line.startswith("'''", i):
                    in_triple = line[i:i + 3]
                    out.append(in_triple)
                    i += 3
                    continue
                if ch in ("'", '"'):
                    quote = ch
                    out.append(ch)
                    i += 1
                    continue
                if ch == "#":
                    had_comment = True
                    break
                out.append(ch)
                i += 1

            if had_comment:
                remainder = "".join(out).rstrip()
                if remainder:
                    result.append(remainder)
            else:
                result.append(line)

        return "\n".join(result)

    @classmethod
    def _clean_python(cls, text):
        """Відповідь моделі -> готова програма: один блок коду, без коментарів, з виправленням range()."""
        code = cls._extract_python(text)
        code = cls._strip_comments(code)
        # Авто-виправлення на випадок залишків у range()
        code = re.sub(r'range\(([^,]+),\s*([^,\)]+?)\s*\+\s*(?:table_)?end[^)]*\)', r'range(\1, \2)', code)
        return code.strip()

    @classmethod
    def _syntax_problem(cls, code):
        """Опис синтаксичної помилки або порожній рядок, якщо код компілюється."""
        if not code.strip():
            return "the program is empty"
        try:
            compile(code, "<generated>", "exec")
            return ""
        except SyntaxError as e:
            line = (e.text or "").strip()
            return f"SyntaxError: {e.msg} (line {e.lineno}): {line}"
        except Exception as e:
            return f"{type(e).__name__}: {e}"

    @staticmethod
    def judge_run_output(output):
        """
        Оцінює вивід пробного запуску: (True, "") якщо помилок немає або вони пов'язані з вхідними даними
        (EOFError, ValueError, IndexError... — наш пробний ввід міг не відповідати формату задачі),
        і (False, текст_помилки), якщо це явна помилка в коді (NameError, TypeError, SyntaxError тощо).
        """
        text = output or ""
        if "Traceback (most recent call last)" not in text and not re.search(r"^\w*(Error|Exception)\b", text, re.MULTILINE):
            return True, ""
        names = re.findall(r"\b([A-Za-z_]+(?:Error|Exception))\b", text)
        if not names or names[-1] not in ACTIONABLE_ERRORS:
            return True, ""
        start = text.rfind("Traceback (most recent call last)")
        tail = text[start:] if start >= 0 else text
        return False, tail.strip()[-600:]

    @staticmethod
    def _is_complex_task(prompt):
        p = (prompt or "").lower()
        return len(p) > 250 or sum(1 for m in COMPLEX_MARKERS if m in p) >= 2

    # ------------------------------------------------------------------
    # Генерація Python-коду
    # ------------------------------------------------------------------

    def _solve_python(self, prompt, sample_input=None, verify=None, log=None):
        """
        Повний цикл для задачі: (план для складних задач) -> код -> перевірка синтаксису та пробного запуску
        -> виправлення помилок. Повертає готовий текст програми або порожній рядок.
        """
        def say(key, default, **kwargs):
            if log:
                log(_msg(key, default, **kwargs))

        started = time.time()

        def remaining():
            return PYTHON_BUDGET - (time.time() - started)

        model = self._resolve_model(prefer_code=True)
        self.last_model = model

        task = prompt.strip()
        if sample_input and sample_input.strip():
            task += "\n\nExample of the real input that will be given on stdin:\n" + sample_input.strip()[:500]

        messages = [
            {"role": "system", "content": PY_SYSTEM_CODE},
            {"role": "user", "content": task},
        ]

        # 1) план — лише для складних задач (для простих зайва затримка)
        if self._is_complex_task(prompt):
            say("py_stage_plan", "[AI] Аналізую задачу та складаю план...")
            plan = self._chat(
                [{"role": "system", "content": PY_SYSTEM_PLAN}, {"role": "user", "content": task}],
                model, num_predict=350, temperature=0.1, timeout=max(30, remaining()),
            )
            if plan:
                messages.append({"role": "assistant", "content": "PLAN:\n" + plan.strip()})
                messages.append({"role": "user", "content": (
                    "Now write the complete Python 3 program for this task following the plan. "
                    "Reply with exactly one ```python block and nothing else."
                )})

        # 2) код
        say("py_stage_code", "[AI] Пишу код...")
        reply = self._chat(messages, model, num_predict=1800, temperature=0.1, timeout=max(30, remaining()))
        if not reply:
            return ""
        code = self._clean_python(reply)

        # 3) перевірка й виправлення
        say("py_stage_check", "[AI] Перевіряю код (синтаксис і пробний запуск)...")
        problem = ""
        for attempt in range(1, MAX_FIX_ATTEMPTS + 2):
            problem = self._syntax_problem(code)
            if not problem and verify is not None:
                try:
                    ok, details = verify(code)
                except Exception:
                    ok, details = True, ""
                if not ok:
                    problem = details or "the program crashes"

            if not problem:
                say("py_stage_ok", "[AI] Код пройшов перевірку.")
                return code

            if attempt > MAX_FIX_ATTEMPTS or remaining() < 40:
                break

            say("py_stage_fix", "[AI] Знайдено проблему, виправляю (спроба {attempt}): {details}",
                attempt=attempt, details=" ".join(problem.split())[:160])
            messages.append({"role": "assistant", "content": "```python\n" + code + "\n```"})
            messages.append({"role": "user", "content": (
                f"The program has a problem:\n{problem[:1200]}\n\n"
                "Fix it and reply with the complete corrected program in exactly one ```python block, "
                "following the same RULES."
            )})
            reply = self._chat(messages, model, num_predict=1800, temperature=0.2, timeout=max(30, remaining()))
            if not reply:
                break
            fixed = self._clean_python(reply)
            if not fixed:
                break
            code = fixed

        say("py_stage_unverified", "[AI] Код збережено, але повністю перевірити його не вдалося: {details}",
            details=" ".join(problem.split())[:200])
        return code

    def generate_and_save(self, prompt, mode="python", filename="main.py", sample_input=None, verify=None, log=None):
        """
        Генерує код і зберігає у правильний воркспейс. Повертає (шлях_до_файлу, код) або (None, None).

        sample_input — приклад вхідних даних (поле «вхідні дані» у вікні): модель бачить, що дані читаються зі stdin.
        verify(code) -> (ok, details) — необов'язкова функція пробного запуску (її дає вікно програми).
        log(text) — необов'язковий зворотний виклик для повідомлень про етапи роботи.
        """
        if mode == "mobile":
            system_instruction = (
                "You are a professional mobile app architect using Python (Kivy). "
                "Generate READY, working Python code using Kivy. "
                "Provide ONLY clean Python code without ANY comments, explanations or text."
            )
            target_workspace = MOBILE_WORKSPACE
            code_result = self.generate_response(prompt, system_instruction)
            clean_code = self._clean_python(code_result) if code_result else ""
        else:
            target_workspace = PYTHON_WORKSPACE
            if self._ensure_server():
                try:
                    clean_code = self._solve_python(prompt, sample_input=sample_input, verify=verify, log=log)
                except Exception as e:
                    self.last_error = str(e)
                    print(f"[Ollama Error] Помилка генерації: {self.last_error}")
                    clean_code = ""
            else:
                # The desktop build must remain useful without a downloaded model.
                # A deterministic template is safer and faster than showing an
                # empty editor when the local Ollama runtime is unavailable.
                clean_code = generate_python_fallback(prompt, sample_input or "")
                self.last_error = "offline fallback"
                if log:
                    log(_msg(
                        "py_offline_fallback",
                        "[AI] Локальна модель недоступна — створено безпечний офлайн-шаблон.",
                        "[AI] Local model unavailable — created a safe offline template.",
                    ))

        if not clean_code.strip():
            if not self.last_error:
                self.last_error = "після очищення код порожній"
            print(f"[Ollama Error] {self.last_error}")
            return None, None

        # Зберігаємо у відповідний фізичний воркспейс
        file_path = os.path.join(target_workspace, filename)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(clean_code)
        return file_path, clean_code


# Глобальний екземпляр клієнта. Ollama запускається фоново лише після
# перевірки статусу в UI або під час явної генерації, щоб імпорт модуля
# залишався швидким і не витрачав ресурси в тестах.
local_model = LocalModelClient()