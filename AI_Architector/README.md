# AI Architector — desktop

Локальна Python/CustomTkinter-реалізація **AI Architector**: генерація Android/Java, Python та Web/JavaScript проєктів, Quick Presets, Live Preview, локальна JSON-історія, SQLite-архів, резервне копіювання, Ollama, безпечне виконання Python і експорт результатів.

Повний опис сайту, браузерного workspace, Android APK і GitHub Pages розміщено в [`../README.md`](../README.md).

## Запуск із вихідного коду

Потрібний Python 3.11+ (проєкт перевірено з Python 3.14).

```bat
cd /d "C:\Users\User\Desktop\Site AI_Architector\AI_Architector"
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe desktop_main.py
```

## Можливості workspace

- **Quick Presets:** п’ять сценаріїв (SaaS landing, Python-калькулятор, 2048, Telegram-бот, Android Finance), кожен перемикає режим і запускає демонстраційну генерацію.
- **Web / JavaScript:** самодостатній `index.html` з inline CSS/JS, валідація структури й детермінований офлайн-шаблон.
- **Live Preview:** результат відкривається в окремому вікні браузера з restrictive CSP; preview не має доступу до API-ключів чи локального storage програми.
- **Session History:** останні 10 запитів і результатів зберігаються в atomic JSON; Python/Web можна відновити разом із кодом, Android — разом із наявним APK-шляхом.
- **Copy feedback і metrics:** видимий стан «Скопійовано!» та лічильники рядків/символів оновлюються під час редагування.

## Системні вимоги

- Frozen desktop: **Windows 10/11 x64**, 4 ГБ RAM, близько 300 МБ вільного місця. Python end user не потрібен.
- Source run: **Python 3.11+** (перевірено з Python 3.14).
- Python/Web generation: працює офлайн через deterministic fallback.
- AI generation: бажано локальна Ollama з моделлю; завантаження multi-GB GGUF не входить до публічного ZIP.
- Android APK generation усередині Desktop: **JDK 17+** та Android SDK Platform/Build Tools (`aapt2`, `d8`, `zipalign`, `apksigner`). Поточна підпис — debug-only, не для Google Play.
- Live Preview: встановлений сучасний браузер; окремий browser engine не вбудовується в lean ZIP.

Або одним кроком для Windows-збірки:

```bat
build_windows.bat
```

Скрипт встановлює залежності, запускає PyInstaller за `AI_Architector.spec` і створює:

```text
..\downloads\AI_Architector_Windows.zip
```

## Тести

```bat
.venv\Scripts\python.exe -m compileall -q .
.venv\Scripts\python.exe -m pytest -q tests
```

Тести не повинні запускати локальну модель. Для детермінованого режиму встановлено:

```text
NOVA_NO_AUTOSTART=1
```

## Локальне сховище

Під час source-run writable-дані залишаються в каталозі проєкту. У PyInstaller/frozen-збірці read-only ресурси лежать у bundle, а дані — у:

```text
%LOCALAPPDATA%\AI Architector
```

Структура writable-каталогу:

```text
cache/          # тема та кеш застосунку
logs/           # журнал architector.log
database/       # SQLite-архів проєктів
workspace/      # згенеровані Python, Web та mobile проєкти
android_workspace/
session_history.json # останні 10 desktop-сесій
backups/
```

Міграції SQLite не destructive: додавання нових колонок не видаляє наявні проєкти, а старі `prompt`/`status` переносяться в нові поля. JSON-кеш, конфігурація та `session_history.json` читаються через atomic store; пошкоджений JSON зберігається як `*.corrupt`, після чого створюється валідний default-файл. Резервна копія включає workspace, Android workspace, SQLite, session history і конфігурацію.

## Локальна модель і офлайн-режим

Desktop використовує Ollama, якщо вона доступна. Якщо локальний runtime або модель недоступні, генератори переходять на детерміновані шаблони з `ai/offline_fallback.py`; програма залишається працездатною без інтернету.

Публічний lean ZIP не містить `ollama_engine/` (~5.9 GB) або GGUF (~940 MB), оскільки ці файли перевищують практичний ліміт GitHub. Системну Ollama можна встановити окремо, а вбудований fallback працює одразу.

## Безпека виконання Python

`security/code_executor.py` і `security/python_sandbox.py`:

- перевіряють код через AST до запуску;
- відкидають небезпечні імпорти й вирази;
- запускають Python у окремому subprocess;
- застосовують тайм-аут;
- завершують дерево процесів після timeout;
- не залишають фінальний `\r\n` у результаті.

## Основні точки входу

```text
desktop_main.py              # entry point для source та PyInstaller
ui/app_ui.py                 # desktop UI, workers, shortcuts, shutdown
ai/local_model_client.py     # Python generation + Ollama/fallback
ai/mobile_model_client.py    # Android generation + Ollama/fallback
ai/web_generator.py          # Web/HTML generation + validation
ai/web_fallback.py           # deterministic Web templates
generators/apk_generator.py  # Android project/APK generation
database/db_manager.py       # SQLite schema та недеструктивні migrations
core/paths.py                # source/frozen та writable paths
core/json_store.py           # atomic JSON persistence
core/session_history.py      # bounded recent-session history
core/presets.py              # five shared quick presets
security/                    # sandbox та isolated executor
tests/                       # regression suite
```
