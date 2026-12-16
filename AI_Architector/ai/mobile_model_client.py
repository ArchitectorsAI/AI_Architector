# -*- coding: utf-8 -*-
import os
import re
import time
import requests

try:
    from language.lang_manager import lang_manager
except ImportError:
    lang_manager = None

from ai.app_design import apply_palette, luminance, pick_palette
from core.paths import ANDROID_WORKSPACE

# Власний сервер Ollama, яким керує програма (без вікон, без ручних кроків)
try:
    from ai.ollama_manager import ollama_manager
except ImportError:
    ollama_manager = None

FALLBACK_OLLAMA_PORT = 11434


def _msg(key, default, **kwargs):
    """Локалізоване повідомлення журналу: зі словника мов, а якщо там ключа немає — українське за замовчуванням."""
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


def _ollama_url(path):
    """Адреса API: власного сервера програми (а якщо менеджера немає — стандартна Ollama)."""
    if ollama_manager is not None:
        return ollama_manager.url(path)
    return f"http://127.0.0.1:{FALLBACK_OLLAMA_PORT}{path}"


MOBILE_WORKSPACE = str(ANDROID_WORKSPACE)
os.makedirs(MOBILE_WORKSPACE, exist_ok=True)

# Скільки чекати відповідь моделі (секунд). Маленька модель на CPU пише код повільно.
GENERATION_TIMEOUT = 600

# Загальний ліміт часу (секунд) на всю роботу Qwen над одним додатком (усі спроби разом).
# Після нього генератор бере резервний шаблон, а не чекає без кінця.
# Можна змінити змінною середовища NOVA_QWEN_BUDGET.
TOTAL_TIME_BUDGET = int(os.environ.get("NOVA_QWEN_BUDGET", "300"))

CYRILLIC = r"[а-яА-ЯіїєґІЇЄҐёЁ]"

# Прості імена класів -> повні (для автоматичного додавання пропущених import).
# Мала модель часто забуває import, хоча сам код правильний.
KNOWN_IMPORTS = {
    "Activity": "android.app.Activity", "AlertDialog": "android.app.AlertDialog",
    "Bundle": "android.os.Bundle", "Handler": "android.os.Handler", "Looper": "android.os.Looper",
    "CountDownTimer": "android.os.CountDownTimer", "SystemClock": "android.os.SystemClock",
    "Color": "android.graphics.Color", "Typeface": "android.graphics.Typeface",
    "Paint": "android.graphics.Paint", "Canvas": "android.graphics.Canvas", "RectF": "android.graphics.RectF",
    "GradientDrawable": "android.graphics.drawable.GradientDrawable",
    "InputType": "android.text.InputType", "TextWatcher": "android.text.TextWatcher",
    "Editable": "android.text.Editable",
    "Gravity": "android.view.Gravity", "View": "android.view.View", "ViewGroup": "android.view.ViewGroup",
    "KeyEvent": "android.view.KeyEvent", "MotionEvent": "android.view.MotionEvent",
    "InputMethodManager": "android.view.inputmethod.InputMethodManager",
    "Context": "android.content.Context", "Intent": "android.content.Intent",
    "SharedPreferences": "android.content.SharedPreferences", "TypedValue": "android.util.TypedValue",
    "Button": "android.widget.Button", "EditText": "android.widget.EditText", "TextView": "android.widget.TextView",
    "LinearLayout": "android.widget.LinearLayout", "ScrollView": "android.widget.ScrollView",
    "HorizontalScrollView": "android.widget.HorizontalScrollView", "FrameLayout": "android.widget.FrameLayout",
    "RelativeLayout": "android.widget.RelativeLayout", "GridLayout": "android.widget.GridLayout",
    "TableLayout": "android.widget.TableLayout", "TableRow": "android.widget.TableRow",
    "Spinner": "android.widget.Spinner", "ArrayAdapter": "android.widget.ArrayAdapter",
    "AdapterView": "android.widget.AdapterView", "CheckBox": "android.widget.CheckBox",
    "RadioButton": "android.widget.RadioButton", "RadioGroup": "android.widget.RadioGroup",
    "Switch": "android.widget.Switch", "ToggleButton": "android.widget.ToggleButton",
    "CompoundButton": "android.widget.CompoundButton", "ImageView": "android.widget.ImageView",
    "ProgressBar": "android.widget.ProgressBar", "SeekBar": "android.widget.SeekBar",
    "Toast": "android.widget.Toast", "ListView": "android.widget.ListView",
    "TimePicker": "android.widget.TimePicker", "DatePicker": "android.widget.DatePicker",
    "Locale": "java.util.Locale", "ArrayList": "java.util.ArrayList", "List": "java.util.List",
    "Map": "java.util.Map", "HashMap": "java.util.HashMap", "Random": "java.util.Random",
    "Date": "java.util.Date", "Calendar": "java.util.Calendar", "Arrays": "java.util.Arrays",
    "Collections": "java.util.Collections", "DecimalFormat": "java.text.DecimalFormat",
    "SimpleDateFormat": "java.text.SimpleDateFormat", "BigDecimal": "java.math.BigDecimal",
    "RoundingMode": "java.math.RoundingMode",
}

JAVA_SYSTEM_PROMPT = """You are an expert Android developer. Write ONE complete Java file: MainActivity.java.

HARD RULES (the code is compiled with plain javac against android.jar: no Gradle, no libraries):
1. The first line must be exactly: package __PKG__;
2. The class is: public class MainActivity extends Activity (android.app.Activity). No AndroidX, no AppCompat, no Kotlin.
3. Build the whole UI in Java code (LinearLayout, ScrollView, TextView, EditText, Button, CheckBox, Spinner, etc.).
   NEVER use XML layouts and NEVER use your own R class: no setContentView(R.layout...), no R.id, no R.string.
   Exception: for Spinner/ArrayAdapter you MAY use the framework constants android.R.layout.simple_spinner_item
   and android.R.layout.simple_spinner_dropdown_item (always with the android. prefix).
4. Do NOT use lambdas, anonymous classes or inner classes. Make MainActivity implement View.OnClickListener
   (and other listener interfaces if needed) and handle events in onClick(View v) with: if (v == someButton).
5. Use only android.* and java.* imports. No network, no files, no permissions.
6. Wrap parsing of user input in try/catch (NumberFormatException) and check for empty fields, so the app never crashes.
7. For numeric EditText fields call setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL),
   accept a comma as the decimal separator (.trim().replace(',', '.')) and show numbers nicely,
   for example String.format(Locale.US, "%.2f", value).
8. Use a dp(int) helper for sizes and put screens with several fields inside a ScrollView.
9. ALL visible texts (title, labels, hints, button captions, messages) must be in the language named in the user's message.
10. The app must really work: buttons must do what the request describes.
11. DESIGN: never use a flat single-color page. Copy the helper methods from the example EXACTLY (same names, same
    arguments: params(width, height, topDp) always takes exactly 3 arguments):
    pageBackground() (diagonal GradientDrawable from __TOP__ to __BOTTOM__) as the screen background,
    makeCard() (white rounded card with elevation) for the content, and makeButton(text, fillColor, textColor)
    (rounded button; main buttons use the color __ACCENT__ with white text). Titles placed on the gradient are
    white; text inside cards is dark (#0F172A or #64748B).
12. Output ONLY the Java code inside one ```java block. No explanations."""

# Однакові допоміжні методи в КОЖНОМУ прикладі: мала модель копіює їх дослівно, тому підписи не можуть відрізнятись
EXAMPLE_HELPERS = r"""    private static final int MATCH = LinearLayout.LayoutParams.MATCH_PARENT;
    private static final int WRAP = LinearLayout.LayoutParams.WRAP_CONTENT;

    private int dp(int v) {
        return (int) (v * getResources().getDisplayMetrics().density + 0.5f);
    }

    private GradientDrawable rounded(int color, int radiusDp) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(radiusDp));
        return g;
    }

    private GradientDrawable pageBackground() {
        return new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{Color.parseColor("__TOP__"), Color.parseColor("__BOTTOM__")});
    }

    private LinearLayout makeCard() {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setBackground(rounded(Color.WHITE, 24));
        card.setPadding(dp(20), dp(20), dp(20), dp(20));
        card.setElevation(dp(8));
        return card;
    }

    private Button makeButton(String text, int fillColor, int textColor) {
        Button b = new Button(this);
        b.setText(text);
        b.setTextColor(textColor);
        b.setAllCaps(false);
        b.setBackground(rounded(fillColor, 14));
        b.setOnClickListener(this);
        return b;
    }

    private LinearLayout.LayoutParams params(int width, int height, int topDp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(width, height);
        lp.topMargin = dp(topDp);
        return lp;
    }

    private TextView makeLabel(String text) {
        TextView tv = new TextView(this);
        tv.setText(text);
        tv.setTextSize(13);
        tv.setTextColor(Color.parseColor("#64748B"));
        return tv;
    }

    private EditText makeNumberInput(String hint) {
        EditText et = new EditText(this);
        et.setHint(hint);
        et.setSingleLine(true);
        et.setBackground(rounded(Color.parseColor("#F1F5F9"), 12));
        et.setPadding(dp(14), dp(12), dp(14), dp(12));
        et.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        return et;
    }
"""

TIP_EXAMPLE = r"""package __PKG__;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.Locale;

public class MainActivity extends Activity implements View.OnClickListener {
    private EditText etBill;
    private EditText etPercent;
    private Button btnCalc;
    private TextView tvResult;

__HELPERS__
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        ScrollView scroll = new ScrollView(this);
        scroll.setBackground(pageBackground());
        scroll.setFillViewport(true);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(24), dp(16), dp(24));

        TextView title = new TextView(this);
        title.setText("Калькулятор чайових");
        title.setTextSize(24);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.WHITE);
        title.setGravity(Gravity.CENTER);
        root.addView(title, params(MATCH, WRAP, 0));

        LinearLayout card = makeCard();
        card.addView(makeLabel("Сума рахунку"), params(MATCH, WRAP, 0));
        etBill = makeNumberInput("Наприклад, 500");
        card.addView(etBill, params(MATCH, WRAP, 4));

        card.addView(makeLabel("Чайові, %"), params(MATCH, WRAP, 12));
        etPercent = makeNumberInput("Наприклад, 10");
        card.addView(etPercent, params(MATCH, WRAP, 4));

        btnCalc = makeButton("Порахувати", Color.parseColor("__ACCENT__"), Color.WHITE);
        btnCalc.setTextSize(16);
        card.addView(btnCalc, params(MATCH, dp(52), 20));

        tvResult = new TextView(this);
        tvResult.setTextSize(18);
        tvResult.setTextColor(Color.parseColor("#0F172A"));
        tvResult.setText("Введіть дані та натисніть кнопку");
        card.addView(tvResult, params(MATCH, WRAP, 16));

        root.addView(card, params(MATCH, WRAP, 16));
        scroll.addView(root, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.WRAP_CONTENT));
        setContentView(scroll);
    }

    private double readNumber(EditText et) {
        return Double.parseDouble(et.getText().toString().trim().replace(',', '.'));
    }

    private String fmt(double v) {
        return String.format(Locale.US, "%.2f", v);
    }

    @Override
    public void onClick(View v) {
        if (v == btnCalc) {
            try {
                double bill = readNumber(etBill);
                double percent = readNumber(etPercent);
                double tip = bill * percent / 100.0;
                tvResult.setText("Чайові: " + fmt(tip) + "\nРазом: " + fmt(bill + tip));
            } catch (NumberFormatException e) {
                tvResult.setText("Введіть числа в обидва поля");
            }
        }
    }
}""".replace("__HELPERS__", EXAMPLE_HELPERS)

COUNTER_EXAMPLE = r"""package __PKG__;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity implements View.OnClickListener {
    private TextView tvCount;
    private Button btnPlus;
    private Button btnMinus;
    private Button btnReset;
    private int count = 0;

__HELPERS__
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER);
        root.setPadding(dp(20), dp(20), dp(20), dp(20));
        root.setBackground(pageBackground());

        LinearLayout card = makeCard();
        card.setGravity(Gravity.CENTER_HORIZONTAL);
        card.setPadding(dp(24), dp(28), dp(24), dp(28));

        TextView title = new TextView(this);
        title.setText("Лічильник кліків");
        title.setTextSize(22);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.parseColor("__ACCENT_DARK__"));
        title.setGravity(Gravity.CENTER);
        card.addView(title, params(MATCH, WRAP, 0));

        tvCount = new TextView(this);
        tvCount.setText("0");
        tvCount.setTextSize(80);
        tvCount.setTypeface(Typeface.DEFAULT_BOLD);
        tvCount.setTextColor(Color.parseColor("#0F172A"));
        tvCount.setGravity(Gravity.CENTER);
        card.addView(tvCount, params(MATCH, WRAP, 8));

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);

        btnMinus = makeButton("-1", Color.parseColor("__ACCENT_SOFT__"), Color.parseColor("__ACCENT_DARK__"));
        btnMinus.setTextSize(24);
        LinearLayout.LayoutParams leftHalf = new LinearLayout.LayoutParams(0, dp(64), 1f);
        leftHalf.setMargins(0, 0, dp(6), 0);
        row.addView(btnMinus, leftHalf);

        btnPlus = makeButton("+1", Color.parseColor("__ACCENT__"), Color.WHITE);
        btnPlus.setTextSize(24);
        LinearLayout.LayoutParams rightHalf = new LinearLayout.LayoutParams(0, dp(64), 1f);
        rightHalf.setMargins(dp(6), 0, 0, 0);
        row.addView(btnPlus, rightHalf);

        card.addView(row, params(MATCH, WRAP, 12));

        btnReset = makeButton("Скинути", Color.parseColor("#F1F5F9"), Color.parseColor("#475569"));
        card.addView(btnReset, params(MATCH, dp(48), 12));

        root.addView(card, params(MATCH, WRAP, 0));
        setContentView(root);
    }

    @Override
    public void onClick(View v) {
        if (v == btnPlus) {
            count++;
        } else if (v == btnMinus) {
            count--;
        } else if (v == btnReset) {
            count = 0;
        }
        tvCount.setText(String.valueOf(count));
    }
}""".replace("__HELPERS__", EXAMPLE_HELPERS)

# (запит, назва, код) — приклади показують моделі бажаний стиль: українські тексти,
# цифрова клавіатура, кома, форматування чисел, ScrollView, обробка помилок
JAVA_EXAMPLES = [
    ("Калькулятор чайових: сума рахунку і відсоток чайових", "TipCalc", TIP_EXAMPLE),
    ("Лічильник кліків з кнопками плюс, мінус і скидання", "ClickCounter", COUNTER_EXAMPLE),
]


class MobileModelClient:

    def __init__(self):
        self.model = None
        self.last_error = ""
        self.last_code = ""

    # ------------------------------------------------------------------
    # Ollama: доступність, вибір моделі, запити
    # ------------------------------------------------------------------

    def url(self, path):
        return _ollama_url(path)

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

    def _resolve_model(self):
        """
        Знаходить назву моделі Qwen, яка реально є в Ollama
        (замість жорстко зашитого 'qwen2.5-coder', якого може не існувати).
        Можна задати вручну змінною середовища NOVA_OLLAMA_MODEL.
        """
        if self.model:
            return self.model

        env_model = os.environ.get("NOVA_OLLAMA_MODEL")
        if env_model:
            self.model = env_model
            return self.model

        response = requests.get(_ollama_url("/api/tags"), timeout=3)
        response.raise_for_status()
        names = [m.get("name", "") for m in response.json().get("models", [])]
        for key in ("qwen2.5-coder", "qwen", "coder"):
            matches = [n for n in names if key in n.lower()]
            if matches:
                # якщо встановлено кілька розмірів — беремо найбільший (кращий код)
                self.model = max(matches, key=self._size_key)
                return self.model

        found = ", ".join(names) if names else "порожньо"
        raise RuntimeError(f"в Ollama немає моделі Qwen (команда ollama list). Знайдено: {found}")

    @staticmethod
    def _size_key(name):
        """Розмір моделі з назви (7b -> 7.0, 1.5b -> 1.5); невідомий розмір = 0."""
        m = re.search(r"(\d+(?:\.\d+)?)\s*b\b", (name or "").lower())
        return float(m.group(1)) if m else 0.0

    def generate_response(self, prompt, system_instruction="", num_predict=2048, timeout=GENERATION_TIMEOUT):
        """Відправляє запит до локального сервера Ollama через /api/generate."""
        if not self._ensure_server():
            print(f"[Ollama Mobile Error] {self.last_error}")
            return None

        try:
            payload = {
                "model": self._resolve_model(),
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.2,
                    "num_ctx": 8192,
                    "num_predict": num_predict,
                },
            }
            if system_instruction:
                payload["system"] = system_instruction

            response = requests.post(_ollama_url("/api/generate"), json=payload, timeout=timeout)

            if response.status_code == 200:
                self.last_error = ""
                data = response.json()
                return data.get("response", "")
            self.last_error = f"Ollama HTTP {response.status_code}: {response.text[:200]}"
        except Exception as e:
            self.last_error = str(e)

        print(f"[Ollama Mobile Error] Помилка генерації: {self.last_error}")
        return None

    def _chat(self, messages, num_predict=2048, timeout=GENERATION_TIMEOUT, temperature=0.2):
        """Діалог із моделлю через /api/chat (ролі system/user/assistant)."""
        if not self._ensure_server():
            print(f"[Ollama Mobile Error] {self.last_error}")
            return None

        try:
            payload = {
                "model": self._resolve_model(),
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_ctx": 8192,
                    "num_predict": num_predict,
                },
            }
            response = requests.post(_ollama_url("/api/chat"), json=payload, timeout=timeout)

            if response.status_code == 200:
                data = response.json()
                content = (data.get("message") or {}).get("content") or ""
                if content:
                    self.last_error = ""
                    return content
                self.last_error = "порожня відповідь моделі"
            else:
                self.last_error = f"Ollama HTTP {response.status_code}: {response.text[:200]}"
        except Exception as e:
            self.last_error = str(e)

        print(f"[Ollama Mobile Error] Помилка генерації: {self.last_error}")
        return None

    # ------------------------------------------------------------------
    # Назва проєкту
    # ------------------------------------------------------------------

    def generate_project_name(self, prompt: str) -> str:
        """Автоматично генерує коротку латинську назву проєкту на основі запиту."""
        system_instruction = (
            "You are a naming assistant. Read the user prompt and generate a short, "
            "catchy, camelCase or snake_case project name in English (1-3 words max, letters and numbers only). "
            "Return ONLY the name, no explanations, no punctuation."
        )
        name_response = self.generate_response(prompt, system_instruction, num_predict=24, timeout=120)
        if name_response:
            clean_name = re.sub(r'[^a-zA-Z0-9_]', '', name_response.strip())
            if clean_name:
                return clean_name[:20]
        return "SmartApp"

    # ------------------------------------------------------------------
    # Підготовка запитів
    # ------------------------------------------------------------------

    @staticmethod
    def _language_name(prompt):
        """Мова інтерфейсу за мовою запиту: Ukrainian / Russian / English."""
        if re.search(r"[іїєґІЇЄҐ]", prompt or ""):
            return "Ukrainian"
        if re.search(r"[а-яА-ЯёЁ]", prompt or ""):
            return "Russian"
        return "English"

    def _request_text(self, prompt, project_name):
        lang = self._language_name(prompt)
        return (
            f"Create an Android app: {prompt}\n"
            f"App name: {project_name}\n"
            f"Write ALL visible texts (title, labels, hints, button captions, messages) in {lang}."
        )

    @staticmethod
    def _styled(text, project_name, package_name):
        """Підставляє пакет і кольори палітри проєкту в промпт або приклад коду."""
        return apply_palette(text.replace("__PKG__", package_name), pick_palette(project_name))

    def _initial_messages(self, prompt, project_name, package_name):
        messages = [{"role": "system", "content": self._styled(JAVA_SYSTEM_PROMPT, project_name, package_name)}]
        for ex_prompt, ex_name, ex_code in JAVA_EXAMPLES:
            messages.append({"role": "user", "content": self._request_text(ex_prompt, ex_name)})
            messages.append({"role": "assistant",
                             "content": "```java\n" + self._styled(ex_code, project_name, package_name) + "\n```"})
        messages.append({"role": "user", "content": self._request_text(prompt, project_name)})
        return messages

    def _repair_messages(self, prompt, project_name, package_name, code, errors):
        return [
            {"role": "system", "content": self._styled(JAVA_SYSTEM_PROMPT, project_name, package_name)},
            {"role": "user", "content": self._request_text(prompt, project_name)},
            {"role": "assistant", "content": "```java\n" + code + "\n```"},
            {"role": "user", "content": (
                "This code was rejected (validation or javac). Problems:\n"
                f"{errors[:2000]}\n{self._import_hint(errors)}\n\n"
                "Fix ALL problems and return the COMPLETE corrected MainActivity.java "
                "in one ```java block. Follow the same HARD RULES."
            )},
        ]

    # ------------------------------------------------------------------
    # Обробка відповіді моделі
    # ------------------------------------------------------------------

    @staticmethod
    def extract_code(text):
        """Дістає Java-код із відповіді (із ```java ... ``` або без обгортки)."""
        if not text:
            return ""
        m = re.search(r"```(?:java)?\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1).strip()
        # Відповідь могла обрізатися без закриваючого ```
        m = re.search(r"```(?:java)?\s*\n(.*)", text, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1).strip()
        return text.strip()

    @staticmethod
    def force_package(code, package_name):
        pattern = r"^\s*package\s+[\w.]+\s*;"
        if re.search(pattern, code, re.MULTILINE):
            return re.sub(pattern, f"package {package_name};", code, count=1, flags=re.MULTILINE)
        return f"package {package_name};\n\n{code}"

    @staticmethod
    def _fix_imports(code):
        """
        Додає пропущені import для відомих класів Android/Java. Не чіпає те, що вже імпортовано
        (поштучно чи через import пакет.*), імена всередині рядків/коментарів і повні імена
        на кшталт android.widget.Button.
        """
        # Код без рядків і коментарів — щоб "Color" у тексті не вважалось використанням класу
        stripped = re.sub(r"/\*.*?\*/", " ", code, flags=re.DOTALL)
        stripped = re.sub(r"//[^\n]*", " ", stripped)
        stripped = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', stripped)
        body = "\n".join(l for l in stripped.splitlines() if not l.lstrip().startswith(("import ", "package ")))

        imported, wildcards = set(), set()
        for m in re.finditer(r"^\s*import\s+(?:static\s+)?([\w.]+?)(\.\*)?\s*;", code, re.MULTILINE):
            if m.group(2):
                wildcards.add(m.group(1))
            else:
                imported.add(m.group(1).split(".")[-1])

        missing = []
        for simple, full in KNOWN_IMPORTS.items():
            if simple in imported or full.rsplit(".", 1)[0] in wildcards:
                continue
            if re.search(rf"(?<![\w.]){simple}\b", body):
                missing.append(full)
        if not missing:
            return code

        block = "\n".join(f"import {full};" for full in sorted(missing))
        package_match = re.search(r"^\s*package\s+[\w.]+\s*;[ \t]*", code, re.MULTILINE)
        if package_match:
            end = package_match.end()
            return f"{code[:end]}\n\n{block}{code[end:]}"
        return f"{block}\n\n{code}"

    @staticmethod
    def _import_hint(errors):
        """Точна підказка моделі, які import додати, якщо javac скаржиться на невідомі символи."""
        methods = list(dict.fromkeys(re.findall(r"symbol:\s+method\s+(\w+)\(([^)]*)\)", errors or "")))
        names = list(dict.fromkeys(re.findall(r"symbol:\s+(?:variable|class)\s+(\w+)", errors or "")))
        method_hint = ""
        if methods:
            listing = ", ".join(f"{n}({a})" for n, a in methods)
            method_hint = ("These methods are called but NOT defined in MainActivity: " + listing +
                           ". Define each of them inside the class (copy the helper methods from the example) "
                           "or replace the calls with inline code.")
        if not names:
            return method_hint
        known = [f"import {KNOWN_IMPORTS[n]};" for n in names if n in KNOWN_IMPORTS]
        unknown = [n for n in names if n not in KNOWN_IMPORTS]
        parts = []
        if known:
            parts.append("Add these missing imports:\n" + "\n".join(known))
        if unknown:
            parts.append("Add the missing import statements (or fix the names) for: " + ", ".join(unknown))
        if method_hint:
            parts.append(method_hint)
        return "\n".join(parts)

    @staticmethod
    def _upgrade_background(code, seed):
        """
        Плаский світлий фон екрана -> м'який діагональний градієнт палітри проєкту.
        Чіпає лише фон кореневого контейнера (того, що передано в setContentView) або його прямих дітей
        і лише якщо він світлий; темні теми, картки та кнопки лишаються як є.
        """
        palette = pick_palette(seed)
        gradient = (
            "new android.graphics.drawable.GradientDrawable("
            "android.graphics.drawable.GradientDrawable.Orientation.TL_BR, new int[]{"
            f'android.graphics.Color.parseColor("{palette["pastel_top"]}"), '
            f'android.graphics.Color.parseColor("{palette["pastel_bottom"]}")' + "})"
        )

        m = re.search(r"^([ \t]*)setContentView\(\s*(\w+)\s*\)\s*;", code, re.MULTILINE)
        if not m:
            return code
        indent, root = m.group(1), m.group(2)
        if not re.search(rf"\b(LinearLayout|ScrollView|RelativeLayout|FrameLayout|GridLayout|TableLayout)\s+{root}\s*=", code):
            return code
        candidates = [root]
        if re.search(rf"\bScrollView\s+{root}\s*=", code):
            # у ScrollView єдиний вміст — його фон теж «фон екрана»; у звичайному контейнері діти можуть бути картками
            candidates += re.findall(rf"\b{root}\.addView\(\s*(\w+)\s*[,)]", code)
        if any(re.search(rf"\b{v}\.setBackground\(", code) for v in candidates):
            return code  # градієнт чи інший малюнок уже задано (на корені або на його єдиному вмісті)
        flat = re.compile(
            r'^[ \t]*(\w+)\.setBackgroundColor\(\s*(?:android\.graphics\.)?Color\.parseColor\(\s*"(#[0-9A-Fa-f]{6})"\s*\)\s*\)\s*;[ \t]*\n?',
            re.MULTILINE,
        )
        removed = False
        for fm in flat.finditer(code):
            if fm.group(1) in candidates and luminance(fm.group(2)) >= 0.8:
                code = code[:fm.start()] + code[fm.end():]
                removed = True
                break

        if not removed and re.search(rf"\b{root}\.setBackgroundColor\(", code):
            return code  # у кореня темний або свій колір — не чіпаємо

        m = re.search(r"^([ \t]*)setContentView\(\s*(\w+)\s*\)\s*;", code, re.MULTILINE)
        return code[:m.start()] + f"{indent}{root}.setBackground({gradient});\n" + code[m.start():]

    # Стандартні допоміжні методи оформлення: (назва, кількість аргументів) -> вихідний код методу
    _HELPER_SOURCES = {
        ("dp", 1): """
    private int dp(int v) {
        return (int) (v * getResources().getDisplayMetrics().density + 0.5f);
    }
""",
        ("rounded", 2): """
    private android.graphics.drawable.GradientDrawable rounded(int color, int radiusDp) {
        android.graphics.drawable.GradientDrawable g = new android.graphics.drawable.GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(radiusDp));
        return g;
    }
""",
        ("pageBackground", 0): """
    private android.graphics.drawable.GradientDrawable pageBackground() {
        return new android.graphics.drawable.GradientDrawable(
                android.graphics.drawable.GradientDrawable.Orientation.TL_BR,
                new int[]{android.graphics.Color.parseColor("__PASTEL_TOP__"),
                        android.graphics.Color.parseColor("__PASTEL_BOTTOM__")});
    }
""",
        ("makeCard", 0): """
    private android.widget.LinearLayout makeCard() {
        android.widget.LinearLayout card = new android.widget.LinearLayout(this);
        card.setOrientation(android.widget.LinearLayout.VERTICAL);
        card.setBackground(rounded(android.graphics.Color.WHITE, 24));
        card.setPadding(dp(20), dp(20), dp(20), dp(20));
        card.setElevation(dp(8));
        return card;
    }
""",
        ("makeButton", 3): """
    private android.widget.Button makeButton(String text, int fillColor, int textColor) {
        android.widget.Button b = new android.widget.Button(this);
        b.setText(text);
        b.setTextColor(textColor);
        b.setAllCaps(false);
        b.setBackground(rounded(fillColor, 14));
        if (this instanceof android.view.View.OnClickListener) {
            b.setOnClickListener((android.view.View.OnClickListener) this);
        }
        return b;
    }
""",
        ("makeLabel", 1): """
    private android.widget.TextView makeLabel(String text) {
        android.widget.TextView tv = new android.widget.TextView(this);
        tv.setText(text);
        tv.setTextSize(13);
        tv.setTextColor(android.graphics.Color.parseColor("#64748B"));
        return tv;
    }
""",
        ("makeNumberInput", 1): """
    private android.widget.EditText makeNumberInput(String hint) {
        android.widget.EditText et = new android.widget.EditText(this);
        et.setHint(hint);
        et.setSingleLine(true);
        et.setBackground(rounded(android.graphics.Color.parseColor("#F1F5F9"), 12));
        et.setPadding(dp(14), dp(12), dp(14), dp(12));
        et.setInputType(android.text.InputType.TYPE_CLASS_NUMBER | android.text.InputType.TYPE_NUMBER_FLAG_DECIMAL);
        return et;
    }
""",
        ("params", 3): """
    private android.widget.LinearLayout.LayoutParams params(int width, int height, int topDp) {
        android.widget.LinearLayout.LayoutParams lp = new android.widget.LinearLayout.LayoutParams(width, height);
        lp.topMargin = dp(topDp);
        return lp;
    }
""",
        ("params", 6): """
    private android.widget.LinearLayout.LayoutParams params(int width, int height, float weight, int left, int top, int right) {
        android.widget.LinearLayout.LayoutParams lp = new android.widget.LinearLayout.LayoutParams(width, height, weight);
        lp.setMargins(dp(left), dp(top), dp(right), 0);
        return lp;
    }
""",
        ("params", 7): """
    private android.widget.LinearLayout.LayoutParams params(int width, int height, float weight, int left, int top, int right, int bottom) {
        android.widget.LinearLayout.LayoutParams lp = new android.widget.LinearLayout.LayoutParams(width, height, weight);
        lp.setMargins(dp(left), dp(top), dp(right), dp(bottom));
        return lp;
    }
""",
    }
    # Які допоміжні методи потрібні самим допоміжним методам
    _HELPER_DEPENDS = {
        ("rounded", 2): [("dp", 1)],
        ("makeCard", 0): [("rounded", 2), ("dp", 1)],
        ("makeButton", 3): [("rounded", 2), ("dp", 1)],
        ("makeNumberInput", 1): [("rounded", 2), ("dp", 1)],
        ("params", 3): [("dp", 1)],
        ("params", 6): [("dp", 1)],
        ("params", 7): [("dp", 1)],
    }

    @staticmethod
    def _split_args(text):
        """Кількість аргументів у списку, що йде в дужках (з урахуванням вкладених дужок і рядків)."""
        text = text.strip()
        if not text:
            return 0
        depth, count, in_str, i = 0, 1, None, 0
        while i < len(text):
            ch = text[i]
            if in_str:
                if ch == "\\":
                    i += 1
                elif ch == in_str:
                    in_str = None
            elif ch in "\"'":
                in_str = ch
            elif ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
            elif ch == "," and depth == 0:
                count += 1
            i += 1
        return count

    @staticmethod
    def _find_calls_and_defs(code, name):
        """Повертає (множина_арностей_викликів, множина_арностей_оголошень) методу name."""
        calls, defs = set(), set()
        not_types = {"return", "new", "throw", "else", "case", "assert", "if", "while", "for"}
        for m in re.finditer(rf"(?<![\w.]){name}\s*\(", code):
            # знаходимо закриваючу дужку списку аргументів
            depth, j = 1, m.end()
            while j < len(code) and depth:
                depth += {"(": 1, ")": -1}.get(code[j], 0)
                j += 1
            arity = MobileModelClient._split_args(code[m.end():j - 1])
            before = code[:m.start()].rstrip()
            tail = re.search(r"([\w.<>\[\]]+)$", before)
            after = code[j:j + 40].lstrip()
            is_def = bool(tail) and tail.group(1) not in not_types and after.startswith("{")
            (defs if is_def else calls).add(arity)
        return calls, defs

    @staticmethod
    def _ensure_helpers(code, seed):
        """
        Якщо код користується нашими стандартними допоміжними методами (dp, rounded, pageBackground, makeCard,
        makeButton, params), але не описав їх або описав з іншою кількістю аргументів — додає потрібні версії.
        Це виправляє типову помилку малої моделі «method params cannot be applied to given types».
        """
        names = sorted({n for n, _ in MobileModelClient._HELPER_SOURCES})
        needed = []
        for name in names:
            calls, defs = MobileModelClient._find_calls_and_defs(code, name)
            for arity in calls:
                if arity not in defs and (name, arity) in MobileModelClient._HELPER_SOURCES:
                    needed.append((name, arity))
        if not needed:
            return code

        # додаємо залежності (dp, rounded), якщо їх теж немає
        queue_ = list(needed)
        while queue_:
            key = queue_.pop()
            for dep in MobileModelClient._HELPER_DEPENDS.get(key, []):
                _, defs = MobileModelClient._find_calls_and_defs(code, dep[0])
                if dep[1] not in defs and dep not in needed:
                    needed.append(dep)
                    queue_.append(dep)

        order = [("dp", 1), ("rounded", 2), ("pageBackground", 0), ("makeCard", 0), ("makeButton", 3),
                 ("makeLabel", 1), ("makeNumberInput", 1), ("params", 3), ("params", 6), ("params", 7)]
        block = "".join(MobileModelClient._HELPER_SOURCES[k] for k in order if k in needed)
        block = apply_palette(block, pick_palette(seed))

        end = code.rstrip().rfind("}")
        if end == -1:
            return code
        return code[:end] + block + "\n" + code[end:]

    @staticmethod
    def _polish(code, seed=""):
        """
        Детерміновані покращення коду від моделі (лише за явних ознак, щоб нічого не зламати):
          1) поля вводу, значення яких парсяться як числа, отримують цифрову клавіатуру;
          2) кома приймається як десятковий роздільник (так друкують українською);
          3) екран обгортається в ScrollView, щоб усе вміщалось на малих екранах.
        """
        code = code.replace("\r\n", "\n")

        # 0) пропущені import (найчастіша помилка малої моделі)
        code = MobileModelClient._fix_imports(code)

        # 0б) відсутні допоміжні методи оформлення або їхні версії з іншою кількістю аргументів
        code = MobileModelClient._ensure_helpers(code, seed)

        # 1) числові поля
        numeric = {}
        for m in re.finditer(
            r"\b(Double|Float|Integer|Long)\.parse(?:Double|Float|Int|Long)\(\s*(\w+)\.getText\(\)\.toString\(\)",
            code,
        ):
            numeric[m.group(2)] = numeric.get(m.group(2), False) or m.group(1) in ("Double", "Float")

        for name, decimal in numeric.items():
            if re.search(rf"\b{name}\.setInputType\(", code):
                continue
            flags = "android.text.InputType.TYPE_CLASS_NUMBER | android.text.InputType.TYPE_NUMBER_FLAG_SIGNED"
            if decimal:
                flags += " | android.text.InputType.TYPE_NUMBER_FLAG_DECIMAL"
            pattern = rf"^([ \t]*)(?:EditText[ \t]+)?{name}[ \t]*=[ \t]*new[ \t]+EditText\([^)]*\)[ \t]*;[ \t]*$"
            code = re.sub(
                pattern,
                lambda mm: f"{mm.group(0)}\n{mm.group(1)}{name}.setInputType({flags});",
                code, count=1, flags=re.MULTILINE,
            )

        # 2) кома як десятковий роздільник
        code = re.sub(
            r"\b(Double|Float)\.parse(Double|Float)\(\s*(\w+)\.getText\(\)\.toString\(\)\s*\)",
            lambda mm: f"{mm.group(1)}.parse{mm.group(2)}({mm.group(3)}.getText().toString().trim().replace(',', '.'))",
            code,
        )

        # 2б) плаский світлий фон -> м'який градієнт палітри проєкту
        code = MobileModelClient._upgrade_background(code, seed)

        # 3) ScrollView навколо кореневого LinearLayout
        if "ScrollView" not in code:
            m = re.search(r"^([ \t]*)setContentView\(\s*(\w+)\s*\)\s*;", code, re.MULTILINE)
            if m and re.search(rf"\bLinearLayout\s+{m.group(2)}\s*=", code):
                indent, var = m.group(1), m.group(2)
                wrapper = (
                    f"{indent}android.widget.ScrollView novaScroll = new android.widget.ScrollView(this);\n"
                    f"{indent}novaScroll.setFillViewport(true);\n"
                    f"{indent}novaScroll.addView({var});\n"
                    f"{indent}setContentView(novaScroll);"
                )
                code = code[:m.start()] + wrapper + code[m.end():]

        return code

    @staticmethod
    def _static_issues(code):
        """
        Швидкі перевірки до компіляції. Повертає опис проблем (з номерами рядків —
        так модель точно бачить, що виправляти) або порожній рядок.
        """
        issues = []
        if not re.search(r"class\s+MainActivity\s+extends\s+Activity\b", code):
            issues.append("The file must declare: public class MainActivity extends Activity")
        if "setContentView(" not in code:
            issues.append("onCreate must call setContentView(...) with the root view")

        # Власного класу R у нас немає. А android.R.* — це R фреймворку, і він допустимий.
        if "import android.R;" not in code:
            app_r = re.compile(
                r"(?<![\w.])R\.(layout|id|string|drawable|color|style|array|dimen|mipmap|menu|xml|raw|attr)\b"
            )
            bad_lines = []
            for number, line in enumerate(code.splitlines(), 1):
                if app_r.search(line):
                    bad_lines.append(f"line {number}: {line.strip()[:120]}")
            if bad_lines:
                issues.append(
                    "Uses the non-existent app R class at " + " | ".join(bad_lines[:5]) + ". "
                    "There is no app R class: do not use R.layout / R.id / R.string, build the UI in Java code "
                    "(android.R.layout.simple_spinner_item with the android. prefix is allowed)."
                )
        return "\n".join(issues)

    @staticmethod
    def _language_issues(code, prompt):
        """
        М'яка перевірка: чи тексти інтерфейсу тією ж мовою, що й запит.
        Не блокує результат — лише привід попросити модель виправитись.
        """
        lang = MobileModelClient._language_name(prompt)
        if lang == "English":
            return ""

        bad = []
        for m in re.finditer(r'\.(?:setText|setHint|setTitle|setMessage)\(\s*"((?:\\.|[^"\\])*)"', code):
            text = m.group(1)
            if re.search(CYRILLIC, text):
                continue
            # короткі позначки (+, C, =, USD...) не рахуємо
            if re.search(r"[A-Za-z]{3,}", text) and not text.isupper():
                bad.append(text[:40])
        if not bad:
            return ""

        unique = list(dict.fromkeys(bad))[:6]
        return (
            f"These visible texts are not in {lang}: " + ", ".join(f'"{t}"' for t in unique) + ". "
            f"Translate ALL visible texts (title, labels, hints, button captions, messages) to {lang}."
        )

    # ------------------------------------------------------------------
    # Генерація Java-коду
    # ------------------------------------------------------------------

    def generate_java_code(self, prompt: str, project_name: str, package_name: str = "com.novacode.app") -> str:
        """
        Генерує чистий Java-код для MainActivity.java під Android (одна спроба, без перевірки).
        Для надійного результату краще використовувати generate_verified().
        """
        reply = self._chat(self._initial_messages(prompt, project_name, package_name))
        if not reply:
            return ""
        return self._polish(self.force_package(self.extract_code(reply), package_name), project_name)

    def generate_verified(self, prompt, project_name, package_name, check,
                          max_attempts=3, log=None, time_budget=None):
        """
        Генерує MainActivity.java, перевіряє через check(code) -> (ok, errors)
        і за потреби просить модель виправити помилки (до max_attempts спроб).
        Уся робота обмежена time_budget секунд (за замовчуванням TOTAL_TIME_BUDGET).

        Жорсткі проблеми (код не компілюється) змушують повторювати спробу.
        М'які (інтерфейс не тією мовою) теж дають шанс виправитись, але якщо модель
        не виправила — повертається останній код, що компілюється, а не шаблон.
        Повертає код або None. Повідомлення журналу локалізуються через словники мов.
        """
        def say(msg):
            if log:
                log(msg)

        budget = TOTAL_TIME_BUDGET if time_budget is None else time_budget
        if time_budget is None:
            # Великі моделі (3B і більше) на CPU пишуть повільніше — даємо їм більше часу
            try:
                if self._size_key(self._resolve_model()) >= 3:
                    budget = max(budget, 900)
            except Exception:
                pass
        started = time.time()
        messages = self._initial_messages(prompt, project_name, package_name)
        best_code = None

        for attempt in range(1, max_attempts + 1):
            remaining = budget - (time.time() - started)
            if attempt > 1 and remaining < 60:
                say(_msg("qwen_budget_low",
                         "[ПОПЕРЕДЖЕННЯ] Ліміт часу на Qwen ({budget} с) майже вичерпано — припиняю спроби.",
                         budget=int(budget)))
                break

            wait = max(30, remaining)
            say(_msg("qwen_attempt",
                     "[ІНФО] Qwen: генерація коду, спроба {attempt}/{total} (чекаю до {wait} с)...",
                     attempt=attempt, total=max_attempts, wait=int(wait)))
            # На повторних спробах трохи вищу температуру — щоб модель не видавала той самий текст
            temperature = min(0.2 + 0.2 * (attempt - 1), 0.8)
            reply = self._chat(messages, timeout=wait, temperature=temperature)
            elapsed = int(time.time() - started)
            if not reply:
                if best_code:
                    say(_msg("qwen_no_reply_use_prev",
                             "[ПОПЕРЕДЖЕННЯ] Qwen не відповіла ({err}); беру попередній код, що компілюється.",
                             err=self.last_error))
                    break
                say(_msg("qwen_unavailable",
                         "[ПОПЕРЕДЖЕННЯ] Qwen недоступна: {err} (минуло {sec} с)",
                         err=self.last_error, sec=elapsed))
                return None

            code = self._polish(self.force_package(self.extract_code(reply), package_name), project_name)
            self.last_code = code

            errors = self._static_issues(code)
            if errors:
                ok = False
            else:
                ok, errors = check(code)

            elapsed = int(time.time() - started)
            if not ok:
                short = " ".join((errors or "").split())[:500]
                say(_msg("qwen_not_compiling",
                         "[ПОПЕРЕДЖЕННЯ] Код Qwen не компілюється (спроба {attempt}, {sec} с): {details}",
                         attempt=attempt, sec=elapsed, details=short))
                messages = self._repair_messages(prompt, project_name, package_name, code, errors or "unknown error")
                continue

            soft = self._language_issues(code, prompt)
            if not soft:
                say(_msg("qwen_success",
                         "[УСПІХ] Qwen ({model}) згенерувала код, який компілюється ({sec} с).",
                         model=self.model, sec=elapsed))
                return code

            best_code = code
            say(_msg("qwen_wrong_language",
                     "[ІНФО] Код компілюється, але інтерфейс не тією мовою (спроба {attempt}, {sec} с): {details}",
                     attempt=attempt, sec=elapsed, details=" ".join(soft.split())[:200]))
            messages = self._repair_messages(prompt, project_name, package_name, code, soft)

        if best_code:
            say(_msg("qwen_take_best",
                     "[УСПІХ] Беру код, що компілюється (із зауваженнями до мови інтерфейсу)."))
            return best_code

        say(_msg("qwen_gave_up",
                 "[ПОПЕРЕДЖЕННЯ] Qwen не впоралась за відведений час/спроби — використовую резервний шаблон."))
        return None


# Глобальний екземпляр мобільного клієнта. Модель запускається у фоні
# лише після перевірки статусу або явного запиту генерації.
mobile_model = MobileModelClient()