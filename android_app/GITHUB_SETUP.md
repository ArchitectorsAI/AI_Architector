# GitHub Setup для AI Architector

## 1. Структура репозиторію (GitHub Pages)

```
your-repo/
├── index.html          ← Головна сторінка (GitHub Pages entry point)
├── style.css           ← Стилі
├── script.js           ← JS логіка
├── favicon.svg         ← Іконка
├── site.webmanifest    ← PWA manifest
├── downloads/          ← Папка з артефактами
│   ├── AI_Architector_Windows.zip
│   ├── AI_Architector.apk
│   └── SHA256SUMS.txt
├── android_app/        ← Android проєкт (для збірки APK)
├── AI_Architector/     ← Desktop Python проєкт
└── GITHUB_SETUP.md     ← Цей файл
```

**Обов'язкові файли в корені:** `index.html`, `style.css`, `script.js`, `favicon.svg`, `site.webmanifest`

---

## 2. Увімкнення GitHub Pages

1. Зайдіть у **Settings → Pages**
2. **Source**: `Deploy from a branch`
3. **Branch**: `main` (або `master`) / `/ (root)`
4. Save → через 1-2 хвилини сайт буде за: `https://yourname.github.io/your-repo/`

---

## 3. APK файл — як працює

**Важливо:** APK **НЕ збирається на GitHub**. Він збирається **локально** на вашому комп'ютері.

### Як отримати робочий APK:

```bash
# 1. Клонуйте репозиторій
git clone https://github.com/yourname/your-repo.git
cd your-repo

# 2. Зберіть APK локально (потрібен Windows, JDK 17+, Android SDK)
cd android_app
build_apk.bat

# Результат: downloads/AI_Architector.apk
```

### Потім завантажте APK в репозиторій:

**Варіант А — через Git (якщо файл < 100 MB):**
```bash
git add downloads/AI_Architector.apk
git commit -m "Add APK release"
git push
```

**Варіант Б — через GitHub Releases (краще для великих файлів):**
1. GitHub → Releases → Create a new release
2. Tag: `v1.0.0` → Title: `AI Architector v1.0.0`
3. **Attach binaries** → перетягніть `AI_Architector.apk`
4. Publish release

Посилання на завантаження: `https://github.com/yourname/your-repo/releases/download/v1.0.0/AI_Architector.apk`

---

## 4. Перевірка сайту

Після увімкнення Pages:
- Сайт: `https://yourname.github.io/your-repo/`
- APK завантаження: `https://yourname.github.io/your-repo/downloads/AI_Architector.apk`
- Або через Release: `https://github.com/yourname/your-repo/releases/download/v1.0.0/AI_Architector.apk`

---

## 5. Чому APK може не працювати на телефоні

**GitHub тут не при чому.** Проблема в WebView на телефоні:

1. **Оновіть Android System WebView** в Play Market
2. Перевірте логи: `adb logcat -s "chromium" "WebView"`
2. Найчастіші причини:
   - Застарівший WebView → оновити в Play Market
   - JS вимкнено → перевірте `settings.setJavaScriptEnabled(true)` в MainActivity.java
   - CSP блокує скрипти → перевірте `<meta http-equiv="Content-Security-Policy">` в index.html

---

## 5. Швидкий чек-лист перед пушем

- [ ] `index.html`, `style.css`, `script.js` в корені
- [ ] `favicon.svg`, `site.webmanifest` в корені
- [ ] `downloads/AI_Architector.apk` додано (або в Releases)
- [ ] `downloads/AI_Architector_Windows.zip` додано
- [ ] `downloads/SHA256SUMS.txt` актуальний
- [ ] GitHub Pages увімкнено (Settings → Pages)
- [ ] Сайт відкривається за `https://yourname.github.io/your-repo/`