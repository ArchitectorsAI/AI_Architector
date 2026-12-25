# AI Architector

**Автори: Обертас Артем і Хомук Микола**

Екосистема **AI Architector** поєднує три способи працювати з генератором Android/Java, Python та Web/JavaScript застосунків:

- **Windows desktop** — нативний застосунок на Python + CustomTkinter;
- **Browser Workspace** — повноцінний сайт без ключів, з OpenAI-сумісним API, Ollama або детермінованим офлайн-шаблоном;
- **Android APK** — легкий нативний Java/WebView застосунок із тією самою web-логікою.

Корінь репозиторію є GitHub Pages-сайтом. Desktop-реалізація розташована в [`AI_Architector/`](AI_Architector), Android-проєкт — у [`android_app/`](android_app), а готові завантаження — у [`downloads/`](downloads).

## Можливості

- генерація Android/Java, Python та самодостатнього Web/JavaScript-коду;
- 5 Quick Presets на Desktop, Browser і Android: SaaS-лендінг, Python-калькулятор, 2048, Telegram-бот і Android Finance;
- у Browser/Android сценарій Quick Preset лише заповнює поля — код генерується тільки після прямого натискання «Згенерувати код»;
- Live Preview згенерованого HTML у sandboxed iframe на Browser/Android та у окремому ізольованому вікні браузера на Desktop;
- підключення OpenAI-сумісного `/chat/completions` endpoint;
- підключення Ollama через `http://localhost:11434/v1`;
- детермінований резервний режим без зовнішніх CDN, ключів та мережі;
- локальна історія останніх 10 запитів/результатів: `localStorage` у Browser/Android та atomic JSON у Desktop;
- лічильники рядків і символів, візуальний стан «Скопійовано!» та відновлення попереднього результату;
- експорт згенерованого коду у браузері та Android Downloads;
- адаптивний інтерфейс, світла/темна теми, touch-інтерфейс і доступність;
- desktop-проєкти SQLite, резервні копії, безпечне виконання Python у subprocess із тайм-аутом.

## Швидкий старт сайту

Сайт не потребує збірки. Для локальної перевірки:

```bat
cd /d "C:\Users\User\Desktop\Site AI_Architector"
python -m http.server 8765
```

Відкрийте `http://127.0.0.1:8765/`.

## Системні вимоги

| Платформа | Мінімум | Важливі застереження |
|---|---|---|
| Browser | Chrome/Edge/Firefox із JavaScript, близько 300 МБ вільного місця | Для AI endpoint потрібен інтернет; template fallback працює офлайн |
| Windows desktop | Windows 10/11 x64, 4 ГБ RAM, близько 300 МБ для програми й workspace | Python не потрібен для frozen ZIP; Web/Python fallback доступні одразу |
| Android | Android 5.0+ (API 21), сучасний System WebView, близько 150 МБ | APK у публічному репозиторії debug-підписаний і не призначений для Google Play |
| Генерація Android APK усередині Desktop | JDK 17+, `java`/`javac`/`keytool`, Android SDK Platform і Build Tools (`aapt2`, `d8`, `zipalign`, `apksigner`) | SDK/JDK не входять у lean ZIP; встановіть їх окремо або використовуйте Browser/Android workspace |

Desktop автоматично знаходить SDK у `AI_Architector/build_system/sdk`, `ANDROID_SDK_ROOT` або `ANDROID_HOME`. Поточна публічна версія Android — **debug-signed**; для Google Play потрібний приватний release keystore.

## API та CORS

У Browser Workspace відкрийте **«Налаштування API»** та виберіть OpenAI-сумісний провайдер або Ollama. Для OpenAI-сумісного сервера вкажіть базову адресу з `/v1` і назву моделі; запит виконується до `<baseUrl>/chat/completions`.

API-ключ зберігається **лише в `sessionStorage` поточної вкладки**. Він не записується в `localStorage`, історію проєктів або ZIP/APK.

Браузер надсилає запит безпосередньо до налаштованого endpoint. Тому сервер має:

1. дозволити CORS для поточного домену GitHub Pages (`https://<owner>.github.io`);
2. обробляти `OPTIONS` preflight;
3. дозволити заголовок `Authorization` і `Content-Type: application/json`.

Для локального сервера зазвичай достатньо дозволити `http://localhost:8765`. Android WebView має origin `file://android_asset`, тому сервер може бачити `Origin: null`; для довірених локальних endpointів дозвольте `Origin: null` або не обмежуйте origin. HTTPS API працює без цього нюансу. На Android plain HTTP дозволено лише для `localhost`, `127.0.0.1` та `10.0.2.2`; фізичному пристрою через Wi-Fi краще використовувати HTTPS.

## Збірка Windows

```bat
cd /d "C:\Users\User\Desktop\Site AI_Architector\AI_Architector"
build_windows.bat
```

Скрипт створює PyInstaller-збірку та публікує:

```text
downloads\AI_Architector_Windows.zip
```

Після розпакування запускайте `AI_Architector\AI_Architector.exe`.

### Обмеження lean-пакета

Публічний ZIP навмисно **не містить**:

- `AI_Architector/ollama_engine/` (~5.9 GB);
- GGUF-модель у `AI_Architector/downloads/` (~940 MB);
- Android SDK, virtualenv та локальні кеші.

Це необхідно для стабільного розміщення на GitHub Pages/Releases. Без завантаженої моделі програма працює офлайн завдяки вбудованим шаблонам; системна Ollama або OpenAI-сумісний endpoint можуть бути підключені окремо.

У frozen Windows-збірці read-only ресурси лежать у bundle, а writable-дані — у:

```text
%LOCALAPPDATA%\AI Architector
```

Там зберігаються база SQLite, кеш, журнали, workspace, `session_history.json`, backups та згенеровані проєкти. Наявні локальні налаштування не перезаписуються під час оновлення програми.

## Збірка Android APK

Потрібні JDK 17+ та Android SDK (`aapt2`, `d8`, `zipalign`, `apksigner`). Скрипт сам знаходить SDK у `AI_Architector/build_system/sdk`, `ANDROID_SDK_ROOT` або `ANDROID_HOME`:

```bat
cd /d "C:\Users\User\Desktop\Site AI_Architector"
cmd /c "android_app\build_apk.bat"
```

Результат:

```text
downloads\AI_Architector.apk
```

Для ручного встановлення на Android відкрийте завантажений APK і, якщо система попросить, увімкніть **«Встановлення з невідомих джерел»** для програми, з якої ви відкриваєте файл (Chrome або Файли). Цей дозвіл діє лише для конкретного джерела; після встановлення його можна вимкнути.

`build_apk.bat` синхронізує `index.html`, `style.css`, `script.js`, `favicon.svg` і `site.webmanifest`, компілює Java, підписує debug-ключем, перевіряє ZIP alignment та підпис і публікує APK. Для Google Play потрібно замінити debug-підпис на приватний release keystore.

Детальніше: [`android_app/README.md`](android_app/README.md).

## Тести та перевірка

```bat
cd /d "C:\Users\User\Desktop\Site AI_Architector\AI_Architector"
.venv\Scripts\python.exe -m compileall -q .
.venv\Scripts\python.exe -m pytest -q tests
```

Regression suite перевіряє збереження проєктів SQLite, відновлення пошодженого JSON/session history, atomic cache, sandbox, timeout виконання, offline fallback, Quick Presets, Web-генерацію/валідацію, preview CSP, copy-feedback, лічильники та запуск desktop-вікна.

Перевірка публічних файлів:

```bat
cd /d "C:\Users\User\Desktop\Site AI_Architector"
certutil -hashfile downloads\AI_Architector_Windows.zip SHA256
certutil -hashfile downloads\AI_Architector.apk SHA256
```

Актуальні хеші також записуються в `downloads/SHA256SUMS.txt`.

## GitHub Pages

1. Створіть репозиторій і додайте цю директорію як корінь.
2. Не додавайте `.venv`, `ollama_engine`, GGUF, SDK, логи, бази або кеші — `.gitignore` уже виключає їх.
3. У **Settings → Pages** виберіть **Deploy from a branch** і гілку з каталогом `/ (root)`.
4. Перевірте, що `index.html`, `downloads/AI_Architector_Windows.zip` і `downloads/AI_Architector.apk` доступні за відносними посиланнями сайту.

Окремі файли GitHub Pages не повинні перевищувати ліміт **100 MB**. Поточний Windows ZIP значно менший за цей ліміт.

## Структура

```text
.
├─ index.html                 # GitHub Pages landing + browser workspace
├─ style.css                  # адаптивна UI та теми
├─ script.js                  # генерація, API, fallback, історія, експорт
├─ site.webmanifest
├─ favicon.svg
├─ downloads/                 # публічні ZIP/APK та SHA256SUMS
├─ android_app/               # нативний Java WebView проєкт
└─ AI_Architector/            # Python desktop-реалізація
   ├─ desktop_main.py
   ├─ ui/app_ui.py
   ├─ ai/ generators/ security/ database/ core/
   ├─ tests/
   ├─ build_windows.bat
   └─ AI_Architector.spec
```