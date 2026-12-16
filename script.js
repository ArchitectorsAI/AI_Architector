(() => {
  "use strict";

  const STORAGE_KEYS = {
    theme: "aiArchitectorTheme",
    history: "aiArchitectorProjectHistory",
    api: "aiArchitectorApiSession"
  };

  const DEFAULTS = {
    androidPrompt: "Створи мобільний додаток для розрахунку складних відсотків і кредитів.",
    pythonPrompt: "Напиши код, який виводить числа від 1 до n.",
    webPrompt: "Створи сучасний лендінг для SaaS-стартапу з адаптивною версткою та CTA-формою.",
    ollamaBaseUrl: "http://localhost:11434/v1",
    ollamaModel: "phi3:latest",
    maxHistoryItems: 10
  };

  const PRESETS = {
    landing: {
      mode: "web",
      prompt: "Створи професійний односторінковий лендінг для SaaS-стартапу: hero-секція з CTA, три переваги, тарифна картка, форма підписки та адаптивна верстка. Використовуй лише HTML, CSS і JavaScript у одному файлі.",
      appName: "Pulse SaaS"
    },
    calculator: {
      mode: "python",
      prompt: "Напиши Python-калькулятор відсотків і суми двох чисел. Приймай аргументи командного рядка, валідуй числові значення та виводь зрозумілий результат.",
      appName: "Калькулятор відсотків"
    },
    game: {
      mode: "web",
      prompt: "Створи мінігру 2048 на JavaScript у одному HTML-файлі: сітка 4×4, керування стрілками та свайпами, рух плиток, рахунок, перезапуск і адаптивний інтерфейс.",
      appName: "2048 Neon"
    },
    telegram: {
      mode: "python",
      prompt: "Створи Telegram-бот на Python з модулем python-telegram-bot: команди /start і /help, обробка текстового повідомлення, обробка помилок та конфігурація токена через змінну оточення TELEGRAM_BOT_TOKEN.",
      appName: "Telegram Assistant"
    },
    android: {
      mode: "android",
      prompt: "Створи Android-застосунок «Фінансовий калькулятор» для розрахунку суми та відсотка. Побудуй сучасний інтерфейс програмно на Java, перевіряй ввід і показуй результат.",
      appName: "Фінансовий калькулятор"
    }
  };

  const state = {
    mode: "android",
    prompts: {
      android: DEFAULTS.androidPrompt,
      python: DEFAULTS.pythonPrompt,
      web: DEFAULTS.webPrompt
    },
    appName: "",
    currentCode: "",
    currentSource: "",
    currentMode: "android",
    apiConfig: null,
    generating: false,
    requestController: null,
    history: [],
    copyFeedbackTimer: null
  };

  const byId = (id) => document.getElementById(id);

  const elements = {
    header: byId("site-header"),
    menuToggle: byId("menu-toggle"),
    primaryNav: byId("primary-nav"),
    themeToggle: byId("theme-toggle"),
    workspaceThemeToggle: byId("workspace-theme-toggle"),
    apiSettingsButton: byId("api-settings-button"),
    workspaceEngineStatus: byId("workspace-engine-status"),
    engineBadge: byId("engine-badge"),
    modeAndroid: byId("mode-android"),
    modePython: byId("mode-python"),
    modeWeb: byId("mode-web"),
    quickPresetsGrid: byId("quick-presets-grid"),
    promptInput: byId("prompt-input"),
    promptCounter: byId("prompt-counter"),
    appNameField: byId("app-name-field"),
    appNameInput: byId("app-name-input"),
    generateButton: byId("generate-button"),
    generateSpinner: byId("generate-spinner"),
    generateIcon: byId("generate-icon"),
    generateButtonText: byId("generate-button-text"),
    generationProgress: byId("generation-progress"),
    generationProgressLabel: byId("generation-progress-label"),
    generationProgressPercent: byId("generation-progress-percent"),
    generationProgressBar: byId("generation-progress-bar"),
    generationProgressFill: byId("generation-progress-fill"),
    outputFileName: byId("output-file-name"),
    outputLanguage: byId("output-language"),
    codeViewer: byId("code-viewer"),
    codeViewerEmpty: byId("code-viewer-empty"),
    codeEmptyState: byId("code-empty-state"),
    codeOutput: byId("code-output"),
    previewCodeButton: byId("preview-code-button"),
    copyCodeButton: byId("copy-code-button"),
    copyCodeLabel: byId("copy-code-label"),
    downloadCodeButton: byId("download-code-button"),
    codeLineCount: byId("code-line-count"),
    codeCharacterCount: byId("code-character-count"),
    clearConsoleButton: byId("clear-console-button"),
    consoleLog: byId("console-log"),
    historyList: byId("history-list"),
    historyCount: byId("history-count"),
    clearHistoryButton: byId("clear-history-button"),
    apiDialog: byId("api-dialog"),
    apiCloseButton: byId("api-close-button"),
    apiProvider: byId("api-provider"),
    apiBaseUrl: byId("api-base-url"),
    apiModel: byId("api-model"),
    apiKey: byId("api-key"),
    toggleApiKeyButton: byId("toggle-api-key-button"),
    clearApiKeyButton: byId("clear-api-key-button"),
    useOllamaButton: byId("use-ollama-button"),
    apiTestButton: byId("api-test-button"),
    apiClearButton: byId("api-clear-button"),
    apiSaveButton: byId("api-save-button"),
    apiDialogStatus: byId("api-dialog-status"),
    previewDialog: byId("preview-dialog"),
    closePreviewButton: byId("close-preview-button"),
    refreshPreviewButton: byId("refresh-preview-button"),
    previewCopyButton: byId("preview-copy-button"),
    livePreviewFrame: byId("live-preview-frame"),
    previewStatus: byId("preview-status"),
    toastRegion: byId("toast-region"),
    currentYear: byId("current-year")
  };

  const wait = (milliseconds) => new Promise((resolve) => window.setTimeout(resolve, milliseconds));

  function init() {
    if (!elements.apiDialog || !elements.generateButton) {
      console.error("AI Architector: не вдалося ініціалізувати основні елементи сторінки.");
      return;
    }

    setupTheme();
    setupNavigation();
    setupWorkspace();
    setupQuickPresets();
    setupLivePreview();
    setupApiDialog();
    setupHistory();
    setupConsole();
    setupNativeApp();
    setupScrollSpy();
    elements.currentYear.textContent = String(new Date().getFullYear());

    state.prompts.android = elements.promptInput.value.trim() || DEFAULTS.androidPrompt;
    updatePromptCounter();
    updateApiIndicator();
    log("Workspace ініціалізовано. Система готова до роботи.", "success");
  }

  function setupTheme() {
    let savedTheme = null;
    try {
      savedTheme = localStorage.getItem(STORAGE_KEYS.theme);
    } catch (error) {
      console.warn("Не вдалося прочитати збережену тему:", error);
    }

    const preferredTheme = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    applyTheme(savedTheme === "dark" || savedTheme === "light" ? savedTheme : preferredTheme, false);

    const toggleTheme = () => {
      const nextTheme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      applyTheme(nextTheme, true);
      showToast(nextTheme === "dark" ? "Увімкнено темну тему" : "Увімкнено світлу тему", "success");
    };

    elements.themeToggle.addEventListener("click", toggleTheme);
    elements.workspaceThemeToggle.addEventListener("click", toggleTheme);
  }

  function applyTheme(theme, persist) {
    const root = document.documentElement;
    const changingTheme = Boolean(root.dataset.theme && root.dataset.theme !== theme);
    if (changingTheme) {
      root.classList.add("theme-switching");
      // Flush the class before changing the theme so the atomic color switch
      // is applied in the same rendering cycle.
      void root.offsetWidth;
    }

    root.dataset.theme = theme;
    const themeColor = document.querySelector('meta[name="theme-color"]');
    if (themeColor) {
      themeColor.setAttribute("content", theme === "dark" ? "#0B0F19" : "#F4F7FC");
    }

    [elements.themeToggle, elements.workspaceThemeToggle].forEach((button) => {
      if (!button) return;
      const dark = theme === "dark";
      button.setAttribute("aria-pressed", String(dark));
      button.setAttribute("aria-label", dark ? "Увімкнути світлу тему" : "Увімкнути темну тему");
    });

    if (persist) {
      try {
        localStorage.setItem(STORAGE_KEYS.theme, theme);
      } catch (error) {
        console.warn("Не вдалося зберегти тему:", error);
      }
    }

    if (changingTheme) {
      window.setTimeout(() => root.classList.remove("theme-switching"), 240);
    }
  }

  function setupNavigation() {
    const closeMenu = () => {
      elements.primaryNav.classList.remove("open");
      elements.menuToggle.setAttribute("aria-expanded", "false");
      elements.menuToggle.setAttribute("aria-label", "Відкрити меню");
      document.body.classList.remove("menu-open");
    };

    elements.menuToggle.addEventListener("click", () => {
      const willOpen = !elements.primaryNav.classList.contains("open");
      elements.primaryNav.classList.toggle("open", willOpen);
      elements.menuToggle.setAttribute("aria-expanded", String(willOpen));
      elements.menuToggle.setAttribute("aria-label", willOpen ? "Закрити меню" : "Відкрити меню");
      document.body.classList.toggle("menu-open", willOpen);
    });

    elements.primaryNav.querySelectorAll("a").forEach((link) => link.addEventListener("click", closeMenu));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && elements.primaryNav.classList.contains("open")) {
        closeMenu();
        elements.menuToggle.focus();
      }
    });
    document.addEventListener("click", (event) => {
      if (!elements.primaryNav.classList.contains("open")) return;
      if (!elements.primaryNav.contains(event.target) && !elements.menuToggle.contains(event.target)) {
        closeMenu();
      }
    });

    const updateHeader = () => {
      elements.header.classList.toggle("scrolled", window.scrollY > 12);
    };
    updateHeader();
    window.addEventListener("scroll", updateHeader, { passive: true });
  }

  function setupScrollSpy() {
    if (!("IntersectionObserver" in window)) return;
    const sections = ["features", "workspace", "requirements", "downloads", "instructions", "faq"]
      .map(byId)
      .filter(Boolean);
    const links = Array.from(elements.primaryNav.querySelectorAll("a"));

    const observer = new IntersectionObserver((entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
      if (!visible) return;
      links.forEach((link) => {
        link.classList.toggle("active", link.getAttribute("href") === `#${visible.target.id}`);
      });
    }, { rootMargin: "-25% 0px -60% 0px", threshold: [0, 0.15, 0.4] });

    sections.forEach((section) => observer.observe(section));
  }

  function setupWorkspace() {
    elements.modeAndroid.addEventListener("click", () => setMode("android"));
    elements.modePython.addEventListener("click", () => setMode("python"));
    elements.modeWeb.addEventListener("click", () => setMode("web"));

    elements.promptInput.addEventListener("input", () => {
      state.prompts[state.mode] = elements.promptInput.value;
      updatePromptCounter();
    });

    elements.appNameInput.addEventListener("input", () => {
      state.appName = elements.appNameInput.value;
    });

    elements.generateButton.addEventListener("click", (event) => {
      if (event.currentTarget !== elements.generateButton) return;
      void generateProject();
    });
    elements.copyCodeButton.addEventListener("click", copyCurrentCode);
    elements.downloadCodeButton.addEventListener("click", downloadCurrentCode);
    elements.clearConsoleButton.addEventListener("click", () => {
      elements.consoleLog.textContent = "";
      log("Консоль очищено.");
    });

    setMode("android", false);
  }

  function setMode(mode, shouldLog = true) {
    if (!['android', 'python', 'web'].includes(mode)) return;
    state.mode = mode;

    const isAndroid = mode === "android";
    const isPython = mode === "python";
    const isWeb = mode === "web";
    elements.modeAndroid.classList.toggle("active", isAndroid);
    elements.modeAndroid.setAttribute("aria-pressed", String(isAndroid));
    elements.modePython.classList.toggle("active", isPython);
    elements.modePython.setAttribute("aria-pressed", String(isPython));
    elements.modeWeb.classList.toggle("active", isWeb);
    elements.modeWeb.setAttribute("aria-pressed", String(isWeb));
    elements.appNameField.hidden = !isAndroid;

    elements.promptInput.value = state.prompts[mode] || "";
    updatePromptCounter();
    updateOutputLabels();
    updatePreviewAvailability();

    if (shouldLog) {
      const modeName = isAndroid ? "Android / Java" : isPython ? "Python" : "Web / JavaScript";
      log(`Режим змінено: ${modeName}.`);
    }
  }

  function updatePromptCounter() {
    const length = elements.promptInput.value.length;
    elements.promptCounter.textContent = `${length} / 4000`;
  }

  function updateOutputLabels() {
    const labels = {
      android: { fileName: "MainActivity.java", language: "Java" },
      python: { fileName: "main.py", language: "Python" },
      web: { fileName: "index.html", language: "HTML/CSS/JS" }
    };
    const effectiveMode = state.currentCode ? state.currentMode : state.mode;
    const current = labels[effectiveMode] || labels.android;
    elements.outputFileName.textContent = current.fileName;
    elements.outputLanguage.textContent = current.language;
  }

  function setGenerating(isGenerating) {
    state.generating = isGenerating;
    elements.generateButton.disabled = isGenerating;
    elements.generateSpinner.hidden = !isGenerating;
    elements.generateIcon.hidden = isGenerating;
    elements.generateButtonText.textContent = isGenerating ? "Генерую код…" : "Згенерувати код";
    elements.modeAndroid.disabled = isGenerating;
    elements.modePython.disabled = isGenerating;
    elements.modeWeb.disabled = isGenerating;
    elements.promptInput.disabled = isGenerating;
    elements.appNameInput.disabled = isGenerating;
  }

  function updateProgress(percent, label) {
    const safePercent = Math.max(0, Math.min(100, Math.round(percent)));
    elements.generationProgress.hidden = false;
    elements.generationProgressFill.style.width = `${safePercent}%`;
    elements.generationProgressBar.setAttribute("aria-valuenow", String(safePercent));
    elements.generationProgressPercent.textContent = `${safePercent}%`;
    if (label) {
      elements.generationProgressLabel.textContent = label;
    }
  }

  async function generateProject() {
    if (state.generating) return;

    const prompt = elements.promptInput.value.trim();
    const appName = state.mode === "python" ? "" : (state.appName || elements.appNameInput.value.trim());
    if (!prompt) {
      showToast("Спершу опишіть вашу ідею", "error");
      elements.promptInput.focus();
      return;
    }

    state.prompts[state.mode] = elements.promptInput.value;
    state.appName = appName;
    setGenerating(true);
    updateProgress(8, "Аналізую завдання…");
    const activeModeLabel = state.mode === "android" ? "Android / Java" : state.mode === "python" ? "Python" : "Web / JavaScript";
    log(`[ГЕНЕРАЦІЯ] Проєкт: ${appName || suggestAppName(prompt)} | режим: ${activeModeLabel}.`);

    let generatedCode = "";
    let source = "";
    let usedApi = false;

    try {
      if (state.apiConfig) {
        updateProgress(24, "Підключаюся до AI endpoint…");
        log(`[AI] Запит до моделі «${state.apiConfig.model}».`);
        try {
          generatedCode = await requestCompletion(prompt, appName, (percent) => {
            updateProgress(percent, "Модель аналізує та пише код…");
          });
          if (generatedCode) {
            usedApi = true;
            source = `API: ${state.apiConfig.model}`;
          }
        } catch (error) {
          log(`[ПОПЕРЕДЖЕННЯ] AI endpoint недоступний: ${error.message}. Використовую вбудований шаблон.`, "error");
          showToast("AI endpoint не відповів — застосовано резервний шаблон", "error");
        }
      } else {
        updateProgress(30, "Готую детермінований шаблон…");
        log("[INFO] API не налаштовано. Використовую вбудований template fallback.");
        await wait(420);
      }

      if (!generatedCode) {
        updateProgress(58, "Формую безпечний базовий код…");
        await wait(260);
        generatedCode = buildFallbackForMode(state.mode, prompt, appName);
        source = "Вбудований шаблон";
      }

      updateProgress(84, "Перевіряю структуру коду…");
      await wait(220);
      generatedCode = extractCode(generatedCode, state.mode);

      if (!isPlausibleCode(generatedCode, state.mode)) {
        log("[ПОПЕРЕДЖЕННЯ] Відповідь AI не відповідає формату. Замінюю на вбудований шаблон.", "error");
        generatedCode = buildFallbackForMode(state.mode, prompt, appName);
        source = "Вбудований шаблон";
      }

      displayCode(generatedCode, source);
      updateProgress(100, usedApi ? "Готово — код перевірено" : "Готово — створено резервний шаблон");
      log(`[УСПІХ] Код згенеровано (${source}).`, "success");
      saveHistoryProject(prompt, appName, generatedCode, source);
      showToast("Код готовий — його можна скопіювати або завантажити", "success");
    } catch (error) {
      console.error("Помилка генерації:", error);
      const fallback = buildFallbackForMode(state.mode, prompt, appName);
      displayCode(fallback, "Вбудований шаблон");
      updateProgress(100, "Готово — використано резервний шаблон");
      saveHistoryProject(prompt, appName, fallback, "Вбудований шаблон");
      log(`[ПОМИЛКА] ${error.message}. Показано вбудований шаблон.`, "error");
      showToast("Сталася помилка, але створено резервний шаблон", "error");
    } finally {
      setGenerating(false);
      state.requestController = null;
    }
  }

  async function requestCompletion(prompt, appName, onProgress) {
    const config = state.apiConfig;
    if (!config) throw new Error("API не налаштовано");

    const endpoint = normalizeChatEndpoint(config.baseUrl, config.provider);
    const headers = { "Content-Type": "application/json" };
    if (config.apiKey) {
      headers.Authorization = `Bearer ${config.apiKey}`;
    }

    const systemPrompt = state.mode === "android"
      ? "You are an expert Android Java developer. Return ONLY one complete MainActivity.java source file in a single ```java code block. Use android.app.Activity, no AndroidX, no XML layouts, no R class, no lambdas or anonymous classes. Build the UI programmatically with android.widget views, use a dp(int) helper, validate numeric input, and make buttons work. All visible UI text must be Ukrainian. Do not add explanations."
      : state.mode === "python"
        ? "You are an expert Python 3 developer. Return ONLY one complete executable Python program in a single ```python code block. Use the standard library, read meaningful values from command-line arguments or stdin, handle invalid input, and print exactly the requested result. Add concise Ukrainian comments when useful. Do not add explanations."
        : "You are an expert front-end developer. Return ONLY one complete, self-contained index.html file in a single ```html code block. Put all CSS in a style tag and all JavaScript in a script tag. Build a polished responsive interface with working interactions, accessible labels, no external dependencies, no network requests, and no build step. All visible UI text must be Ukrainian. Do not add explanations.";

    const userPrompt = state.mode === "android"
      ? `Створи Android-застосунок. Назва: ${appName || "придумай доречну назву"}. Опис ідеї: ${prompt}`
      : state.mode === "python"
        ? `Назва проєкту: ${appName || suggestAppName(prompt)}. Завдання: ${prompt}`
        : `Назва Web-проєкту: ${appName || suggestAppName(prompt)}. Опис ідеї: ${prompt}`;

    state.requestController = new AbortController();
    const timeoutId = window.setTimeout(() => state.requestController.abort(), 90000);

    try {
      const response = await fetch(endpoint, {
        method: "POST",
        headers,
        body: JSON.stringify({
          model: config.model,
          messages: [
            { role: "system", content: systemPrompt },
            { role: "user", content: userPrompt }
          ],
          temperature: 0.2,
          stream: false
        }),
        signal: state.requestController.signal
      });

      onProgress(52);

      if (!response.ok) {
        let detail = "";
        try {
          const errorBody = await response.json();
        detail = errorBody.error && (errorBody.error.message || errorBody.error) ? String(errorBody.error.message || errorBody.error) : "";
        } catch (error) {
          detail = "";
        }
        throw new Error(`HTTP ${response.status}${detail ? `: ${detail.slice(0, 140)}` : ""}`);
      }

      const data = await response.json();
      onProgress(72);
      const content = extractMessageContent(data);
      if (!content || !content.trim()) {
        throw new Error("endpoint повернув порожню відповідь");
      }
      return content;
    } catch (error) {
      if (error.name === "AbortError") {
        throw new Error("перевищено час очікування 90 секунд");
      }
      throw error;
    } finally {
      window.clearTimeout(timeoutId);
    }
  }

  function extractMessageContent(data) {
    if (!data || typeof data !== "object") return "";
    const choice = Array.isArray(data.choices) ? data.choices[0] : null;
    if (choice) {
      if (choice.message && typeof choice.message.content === "string") return choice.message.content;
      if (typeof choice.message.content === "object" && Array.isArray(choice.message.content)) {
        return choice.message.content
          .map((part) => typeof part === "string" ? part : (part && (part.text || part.content)) || "")
          .join("");
      }
      if (typeof choice.text === "string") return choice.text;
    }
    if (typeof data.output_text === "string") return data.output_text;
    if (typeof data.response === "string") return data.response;
    if (data.message && typeof data.message.content === "string") return data.message.content;
    if (data.output && Array.isArray(data.output)) {
      return data.output
        .map((item) => item && item.content && Array.isArray(item.content) ? item.content.map((part) => part.text || "").join("") : "")
        .join("");
    }
    return "";
  }

  function normalizeChatEndpoint(baseUrl, provider) {
    let url;
    try {
      url = new URL(String(baseUrl).trim());
    } catch (error) {
      throw new Error("вкажіть коректну Base URL");
    }

    if (!['http:', 'https:'].includes(url.protocol)) {
      throw new Error("endpoint має використовувати HTTP або HTTPS");
    }

    let pathname = url.pathname.replace(/\/+$/, "");
    if (/\/chat\/completions$/i.test(pathname)) {
      return url.toString();
    }

    if (provider === "ollama" && !/\/v1$/i.test(pathname)) {
      pathname = `${pathname}/v1`;
    }
    pathname = `${pathname}/chat/completions`;
    url.pathname = pathname;
    url.search = "";
    url.hash = "";
    return url.toString();
  }

  function extractCode(rawCode, mode) {
    const raw = String(rawCode || "").trim();
    if (!raw) return "";

    const fencePattern = /```(?:html|java|python|py)?\s*([\s\S]*?)```/gi;
    let match;
    const blocks = [];
    while ((match = fencePattern.exec(raw)) !== null) {
      const block = match[1].trim();
      if (block) blocks.push(block);
    }

    if (blocks.length) {
      const preferred = blocks.find((block) => {
        if (mode === "android") return /package\s+[\w.]+;|class\s+MainActivity/i.test(block);
        if (mode === "web") return /<!doctype\s+html|<html[\s>]/i.test(block);
        return /(^|\n)\s*(from\s+\S+\s+import|import\s+\S+|def\s+|class\s+)/i.test(block);
      });
      return preferred || blocks[0];
    }

    if (mode === "android") {
      const packageIndex = raw.search(/package\s+[\w.]+;/i);
      if (packageIndex >= 0) {
        return raw.slice(packageIndex).trim();
      }
    } else if (mode === "web") {
      const htmlIndex = raw.search(/<!doctype\s+html|<html[\s>]/i);
      if (htmlIndex >= 0) {
        return raw.slice(htmlIndex).trim();
      }
    } else {
      const codeIndex = raw.search(/(^|\n)(from\s+\S+\s+import|import\s+\S+|def\s+|class\s+|#!)/i);
      if (codeIndex > 0) {
        return raw.slice(codeIndex).replace(/^\n/, "").trim();
      }
    }

    return raw;
  }

  function isPlausibleCode(code, mode) {
    if (!code || code.length < 40) return false;
    if (mode === "android") {
      return /package\s+[\w.]+;/.test(code) && /class\s+MainActivity/.test(code) && /extends\s+(android\.app\.)?Activity/.test(code);
    }
    if (mode === "web") {
      return /<!doctype\s+html|<html[\s>]/i.test(code) && /<\/html\s*>/i.test(code);
    }
    return /(^|\n)\s*(from\s+\S+\s+import|import\s+\S+|def\s+|class\s+)/i.test(code);
  }

  function buildFallbackForMode(mode, prompt, appName) {
    if (mode === "android") return buildJavaFallback(prompt, appName);
    if (mode === "web") return buildWebFallback(prompt, appName);
    return buildPythonFallback(prompt, appName);
  }

  function buildWebFallback(prompt, appName) {
    const title = sanitizeAppName(appName || suggestAppName(prompt));
    const kind = detectTaskKind(prompt);
    const safeTitle = escapeHtml(title);

    if (kind === "game") {
      return `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>
    :root{color-scheme:dark;--bg:#090C16;--card:#121827;--text:#F8FAFC;--muted:#94A3B8;--accent:#8B5CF6;--accent2:#22D3EE;--gap:10px}
    *{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;font-family:Inter,system-ui,sans-serif;background:radial-gradient(circle at 20% 10%,rgba(139,92,246,.22),transparent 35%),radial-gradient(circle at 90% 80%,rgba(34,211,238,.16),transparent 35%),var(--bg);color:var(--text)}
    main{width:min(100%,520px)}.top{display:flex;align-items:flex-end;justify-content:space-between;gap:20px;margin-bottom:18px}h1{margin:0;font-size:clamp(30px,7vw,48px);letter-spacing:-.05em}.sub{margin:3px 0 0;color:var(--muted);font-size:13px}.scores{display:flex;gap:8px}.score{min-width:74px;padding:8px 12px;border:1px solid rgba(255,255,255,.09);border-radius:12px;background:rgba(255,255,255,.05);text-align:center}.score span{display:block;color:var(--muted);font-size:10px;text-transform:uppercase;letter-spacing:.12em}.score strong{font-size:20px}.board{position:relative;padding:var(--gap);border-radius:20px;background:#202838;box-shadow:0 30px 70px rgba(0,0,0,.35)}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:var(--gap)}.cell{aspect-ratio:1;border-radius:12px;background:#2A3447}.tile{position:absolute;display:grid;aspect-ratio:1;place-items:center;border-radius:12px;background:linear-gradient(145deg,var(--accent),#6D28D9);font-weight:850;font-size:clamp(20px,7vw,38px);transition:transform .12s ease}.overlay{position:absolute;inset:var(--gap);display:grid;place-items:center;border-radius:14px;background:rgba(9,12,22,.82);backdrop-filter:blur(6px);opacity:0;pointer-events:none;transition:opacity .2s}.overlay.show{opacity:1;pointer-events:auto}.overlay div{text-align:center}.overlay strong{display:block;font-size:28px}.overlay button{margin-top:14px;border:0;border-radius:10px;padding:10px 18px;background:var(--accent2);color:#06151A;font-weight:800;cursor:pointer}.hint{margin-top:14px;color:var(--muted);font-size:12px;text-align:center}.controls{display:flex;justify-content:center;gap:8px;margin-top:14px}.controls button{width:46px;height:42px;border:1px solid rgba(255,255,255,.1);border-radius:11px;background:var(--card);color:var(--text);font-size:20px;cursor:pointer}@media(max-width:420px){:root{--gap:7px}.scores{gap:5px}.score{min-width:62px;padding:7px}.cell{border-radius:9px}}
  </style>
</head>
<body>
  <main>
    <div class="top"><div><h1>${safeTitle}</h1><p class="sub">З’єднай однакові плитки. Досягни 2048.</p></div><div class="scores"><div class="score"><span>Рахунок</span><strong id="score">0</strong></div><div class="score"><span>Рекорд</span><strong id="best">0</strong></div></div></div>
    <section class="board" aria-label="Ігрове поле 2048"><div class="grid" id="grid"></div><div class="overlay" id="overlay"><div><strong>Гру завершено</strong><button type="button" id="again">Ще раз</button></div></div></section>
    <p class="hint">Керування: стрілки або свайп. На touch-екранах повертайте телефон.</p>
    <div class="controls" aria-label="Додаткове керування"><button type="button" data-dir="ArrowUp" aria-label="Вгору">↑</button><button type="button" data-dir="ArrowLeft" aria-label="Ліворуч">←</button><button type="button" data-dir="ArrowDown" aria-label="Вниз">↓</button><button type="button" data-dir="ArrowRight" aria-label="Праворуч">→</button></div>
  </main>
  <script>
    (function(){var cells=document.querySelectorAll('.cell'),grid=document.getElementById('grid'),scoreEl=document.getElementById('score'),bestEl=document.getElementById('best'),overlay=document.getElementById('overlay');var board,score=0,best=0;try{best=Number(localStorage.getItem('ai2048best')||0)||0}catch(e){}bestEl.textContent=best;for(var i=0;i<16;i++){var c=document.createElement('div');c.className='cell';grid.appendChild(c)}
    function empty(){var a=[];for(var i=0;i<16;i++)a.push(0);return a}function add(){var e=[];for(var i=0;i<16;i++)if(!board[i])e.push(i);if(!e.length)return false;board[e[Math.floor(Math.random()*e.length)]]=Math.random()<.9?2:4;return true}function start(){board=empty();score=0;scoreEl.textContent='0';overlay.classList.remove('show');add();add();render()}
    function render(){cells.forEach(function(c,i){var v=board[i];c.style.background=v?['#2A3447','#4338CA','#6D28D9','#7C3AED','#2563EB','#0891B2','#0D9488','#16A34A','#65A30D','#D97706','#DC2626','#BE123C'][Math.min(11,Math.floor(Math.log2(v||1))-1)||0]:'#2A3447';c.textContent=v||'';c.style.color=v>4?'#fff':'#F8FAFC';c.style.boxShadow=v?'inset 0 1px 0 rgba(255,255,255,.25),0 8px 16px rgba(0,0,0,.16)':'none';c.style.display='grid';c.style.placeItems='center';c.style.fontWeight='850';c.style.fontSize='clamp(20px,7vw,38px)'});var tiles=Array.prototype.slice.call(document.querySelectorAll('.tile'));tiles.forEach(function(t){t.remove()})}function slide(dir){var moved=false,traversed=[];for(var r=0;r<4;r++)for(var c=0;c<4;c++){var idx;if(dir==='ArrowLeft')idx=r*4+c;else if(dir==='ArrowRight')idx=r*4+3-c;else if(dir==='ArrowUp')idx=c*4+r;else idx=3-c*4+r;traversed.push(idx)}var values=traversed.map(function(i){return board[i]});var compact=values.filter(Boolean),merged=[],i;for(i=0;i<compact.length;i++){if(compact[i]===compact[i+1]){var v=compact[i]*2;merged.push(v);score+=v;i++;}else merged.push(compact[i])}while(merged.length<4)merged.push(0);traversed.forEach(function(idx,j){board[idx]=merged[j];if(values[j]!==merged[j])moved=true});if(moved){add();if(score>best){best=score;bestEl.textContent=best;try{localStorage.setItem('ai2048best',String(best))}catch(e){}}render();if(!canMove())overlay.classList.add('show')}}
    function canMove(){for(var i=0;i<16;i++){if(!board[i])return true;if(i%4<3&&board[i]===board[i+1])return true;if(i<12&&board[i]===board[i+4])return true}return false}document.addEventListener('keydown',function(e){if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].indexOf(e.key)>=0){e.preventDefault();slide(e.key)}});document.querySelectorAll('[data-dir]').forEach(function(b){b.addEventListener('click',function(){slide(b.dataset.dir)})});var sx=0,sy=0;document.addEventListener('touchstart',function(e){sx=e.changedTouches[0].clientX;sy=e.changedTouches[0].clientY},{passive:true});document.addEventListener('touchend',function(e){var dx=e.changedTouches[0].clientX-sx,dy=e.changedTouches[0].clientY-sy;if(Math.max(Math.abs(dx),Math.abs(dy))<24)return;slide(Math.abs(dx)>Math.abs(dy)?(dx>0?'ArrowLeft':'ArrowRight'):(dy>0?'ArrowUp':'ArrowDown'))},{passive:true});document.getElementById('again').addEventListener('click',start);start()})();
  </script>
</body>
</html>`;
    }

    if (kind === "percent" || kind === "calculator") {
      return `<!doctype html>
<html lang="uk">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${safeTitle}</title><style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;font-family:Inter,system-ui,sans-serif;background:linear-gradient(135deg,#0F172A,#312E81);color:#F8FAFC}.card{width:min(100%,520px);padding:clamp(24px,6vw,42px);border:1px solid rgba(255,255,255,.12);border-radius:24px;background:rgba(255,255,255,.08);box-shadow:0 30px 80px rgba(0,0,0,.3);backdrop-filter:blur(18px)}h1{margin:0 0 6px;font-size:clamp(28px,7vw,42px)}p{margin:0 0 26px;color:#CBD5E1}.row{display:grid;grid-template-columns:1fr 1fr;gap:14px}.field{display:grid;gap:7px}.field label{font-size:12px;font-weight:700;color:#CBD5E1}input{width:100%;min-height:50px;padding:11px 13px;border:1px solid rgba(255,255,255,.15);border-radius:12px;outline:0;background:rgba(15,23,42,.55);color:#fff;font-size:18px}input:focus{border-color:#67E8F9;box-shadow:0 0 0 3px rgba(103,232,249,.14)}button{width:100%;min-height:52px;margin-top:18px;border:0;border-radius:13px;background:linear-gradient(135deg,#22D3EE,#6366F1);color:#06151A;font-weight:850;font-size:15px;cursor:pointer}button:hover{filter:brightness(1.08)}.result{margin-top:20px;padding:20px;border-radius:16px;background:rgba(2,6,23,.38)}.result span{display:block;color:#94A3B8;font-size:11px;text-transform:uppercase;letter-spacing:.1em}.result strong{display:block;margin-top:5px;font-size:32px;color:#fff}.error{color:#FCA5A5}@media(max-width:480px){.row{grid-template-columns:1fr}}
</style></head>
<body><main class="card"><h1>${safeTitle}</h1><p>Точний розрахунок суми та відсотка без довгих формул.</p><div class="row"><div class="field"><label for="amount">Сума, ₴</label><input id="amount" type="number" min="0" step="0.01" value="1250"></div><div class="field"><label for="percent">Відсоток</label><input id="percent" type="number" step="0.01" value="15"></div></div><button id="calculate" type="button">Порахувати</button><div class="result" aria-live="polite"><span>Результат</span><strong id="result">1 437,50 ₴</strong><span id="detail">1250,00 ₴ + 187,50 ₴</span></div></main><script>(function(){var amount=document.getElementById('amount'),percent=document.getElementById('percent'),result=document.getElementById('result'),detail=document.getElementById('detail'),button=document.getElementById('calculate');function money(v){return new Intl.NumberFormat('uk-UA',{minimumFractionDigits:2,maximumFractionDigits:2}).format(v)+' ₴'}function calculate(){var a=Number(amount.value),p=Number(percent.value);if(!Number.isFinite(a)||a<0||!Number.isFinite(p)||p<0){result.textContent='Перевірте дані';result.className='error';detail.textContent='Введіть невід’ємні числа.';return}var extra=a*p/100,total=a+extra;result.className='';result.textContent=money(total);detail.textContent=money(a)+' + '+money(extra)}button.addEventListener('click',calculate);amount.addEventListener('keydown',function(e){if(e.key==='Enter')calculate()});percent.addEventListener('keydown',function(e){if(e.key==='Enter')calculate()})})();</script></body></html>`;
    }

    return `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>
    :root{--bg:#F6F8FC;--card:#fff;--text:#0F172A;--muted:#64748B;--blue:#2563EB;--violet:#7C3AED;--teal:#0D9488}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:Inter,system-ui,sans-serif;background:var(--bg);color:var(--text)}header{position:sticky;top:0;z-index:10;border-bottom:1px solid #E2E8F0;background:rgba(255,255,255,.86);backdrop-filter:blur(14px)}.nav{width:min(calc(100% - 36px),1120px);height:68px;margin:auto;display:flex;align-items:center;justify-content:space-between}.brand{font-weight:850;letter-spacing:-.03em}.nav a{color:#334155;text-decoration:none;font-size:14px;font-weight:700}.hero{padding:90px 24px 70px;overflow:hidden;background:radial-gradient(circle at 80% 20%,rgba(124,58,237,.18),transparent 32%),radial-gradient(circle at 15% 60%,rgba(13,148,136,.15),transparent 28%)}.hero-inner{width:min(100%,1120px);margin:auto;display:grid;grid-template-columns:1.05fr .95fr;align-items:center;gap:64px}.eyebrow{display:inline-flex;padding:7px 11px;border:1px solid #BFDBFE;border-radius:999px;background:#EFF6FF;color:#1D4ED8;font-size:12px;font-weight:800}.hero h1{max-width:700px;margin:18px 0;font-size:clamp(42px,7vw,76px);line-height:1.02;letter-spacing:-.06em}.hero h1 span{background:linear-gradient(120deg,#2563EB,#7C3AED,#0D9488);-webkit-background-clip:text;background-clip:text;color:transparent}.lead{max-width:620px;color:#526176;font-size:18px}.actions{display:flex;gap:12px;margin-top:28px;flex-wrap:wrap}.button{display:inline-flex;min-height:50px;align-items:center;justify-content:center;padding:0 20px;border:0;border-radius:12px;background:var(--blue);color:#fff;text-decoration:none;font-weight:800;box-shadow:0 12px 28px rgba(37,99,235,.22)}.button.secondary{background:#fff;color:#1E293B;box-shadow:none;border:1px solid #CBD5E1}.dashboard{padding:20px;border:1px solid rgba(255,255,255,.7);border-radius:24px;background:rgba(255,255,255,.78);box-shadow:0 35px 80px rgba(15,23,42,.14);transform:rotate(1.5deg)}.dash-top{display:flex;justify-content:space-between;padding:10px 4px 18px;color:#64748B;font-size:11px}.dash-card{padding:22px;border-radius:17px;background:#fff;box-shadow:0 15px 35px rgba(15,23,42,.09)}.bars{display:flex;height:150px;align-items:flex-end;gap:10px}.bars i{flex:1;border-radius:7px 7px 3px 3px;background:linear-gradient(#8B5CF6,#2563EB);height:var(--h)}.metric{margin-top:18px;display:flex;justify-content:space-between;align-items:center}.metric strong{font-size:28px}.metric small{padding:6px 9px;border-radius:999px;background:#ECFDF5;color:#047857;font-weight:800}.section{width:min(calc(100% - 36px),1120px);margin:auto;padding:84px 0}.section h2{font-size:clamp(30px,5vw,48px);letter-spacing:-.04em}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}.card{padding:28px;border:1px solid #E2E8F0;border-radius:19px;background:#fff;box-shadow:0 12px 35px rgba(15,23,42,.06)}.card i{display:grid;width:44px;height:44px;place-items:center;border-radius:12px;background:#EFF6FF;color:#2563EB;font-style:normal;font-weight:900}.card h3{margin:20px 0 8px}.card p{margin:0;color:#64748B}.cta{padding:clamp(30px,6vw,64px);border-radius:26px;background:#0F172A;color:#fff}.cta h2{max-width:650px}.cta p{max-width:620px;color:#CBD5E1}.form{display:flex;gap:10px;margin-top:24px;flex-wrap:wrap}.form input{flex:1;min-width:220px;min-height:52px;padding:0 15px;border:1px solid #475569;border-radius:12px;background:#1E293B;color:#fff}.success{display:none;margin-top:12px;color:#5EEAD4;font-weight:700}footer{padding:36px 24px;border-top:1px solid #E2E8F0;color:#64748B;text-align:center}@media(max-width:820px){.hero-inner{grid-template-columns:1fr}.cards{grid-template-columns:1fr}.nav a{display:none}.hero{padding-top:64px}}@media(max-width:520px){.actions .button{width:100%}.dashboard{transform:none}.cards{gap:12px}}
  </style>
</head>
<body>
  <header><nav class="nav"><strong class="brand">${safeTitle}</strong><a href="#features">Можливості</a><a href="#start">Почати</a></nav></header>
  <main>
    <section class="hero"><div class="hero-inner"><div><span class="eyebrow">AI-powered product workspace</span><h1>Ідея, що <span>зростає</span> разом із вами</h1><p class="lead">Створіть чіткий продукт, якому довіряють ваші клієнти. Усе необходимое — від першого екрана до готового CTA — в одному просторі.</p><div class="actions"><a class="button" href="#start">Спробувати безкоштовно</a><a class="button secondary" href="#features">Переглянути можливості</a></div></div><div class="dashboard" aria-label="Демонстрація продуктового дашборду"><div class="dash-top"><strong>Product pulse</strong><span>Live overview</span></div><div class="dash-card"><div class="metric"><div><small>Активні користувачі</small><br><strong>24,8K</strong></div><span class="pill">+32%</span></div><div class="bars"><i style="--h:42%"></i><i style="--h:58%"></i><i style="--h:51%"></i><i style="--h:74%"></i><i style="--h:68%"></i><i style="--h:88%"></i><i style="--h:100%"></i></div></div></div></div></section>
    <section class="section" id="features"><h2>Усе, що потрібно для впевненого запуску</h2><p>Структура, яку легко зрозуміти, і функції, які не заважають.</p><div class="cards"><article class="card"><i>01</i><h3>Швидкий старт</h3><p>Зрозумілий онбординг допомагає користувачу дійти до цінності за кілька хвилин.</p></article><article class="card"><i>02</i><h3>Надійні рішення</h3><p>Зручні сценарії та продумані деталі знижують бар’єр до першої дії.</p></article><article class="card"><i>03</i><h3>Масштабування</h3><p>Модульна структура дозволяє рости, не переписуючи основу продукту.</p></article></div></section>
    <section class="section"><div class="cta"><h2>Готові перейтити від ідеї до першого результату?</h2><p>Залиште контакт — і отримайте план запуску без нав’язливих налаштувань.</p><form class="form" id="signup"><input id="email" type="email" placeholder="name@company.com" aria-label="Робоча електронна пошта" required><button class="button" type="submit">Отримати план</button></form><div class="success" id="success" role="status">Готово! Запит прийнято.</div></div></section>
  </main>
  <footer>© ${new Date().getFullYear()} ${safeTitle}. Усі права захищено.</footer>
  <script>(function(){var form=document.getElementById('signup'),email=document.getElementById('email'),success=document.getElementById('success');form.addEventListener('submit',function(e){e.preventDefault();if(!email.checkValidity()){email.reportValidity();return}success.style.display='block';form.reset()})})();</script>
</body>
</html>`;
  }

  function buildJavaFallback(prompt, appName) {
    const title = sanitizeAppName(appName || suggestAppName(prompt));
    const safePrompt = sanitizeComment(prompt);
    const kind = detectTaskKind(prompt);
    const inputHint = kind === "count" ? "Наприклад, 10" : "Введіть значення";
    let calculation;
    let successText;

    if (kind === "percent") {
      calculation = `            double value = readNumber();\n            double result = value * 1.10d;\n            resultLabel.setText(format(result) + " грн (10% за період)");`;
      successText = "Введіть суму для розрахунку";
    } else if (kind === "count") {
      calculation = `            int limit = (int) readNumber();\n            if (limit < 1 || limit > 10000) {\n                resultLabel.setText("Введіть ціле число від 1 до 10000");\n                return;\n            }\n            StringBuilder output = new StringBuilder();\n            for (int i = 1; i <= limit; i++) {\n                if (i > 1) output.append(", ");\n                output.append(i);\n            }\n            resultLabel.setText(output.toString());`;
      successText = "Введіть верхню межу";
    } else if (kind === "square") {
      calculation = `            double value = readNumber();\n            double result = value * value;\n            resultLabel.setText(format(result));`;
      successText = "Введіть число для підрахунку квадрата";
    } else if (kind === "sum") {
      calculation = `            int limit = (int) readNumber();\n            if (limit < 1) {\n                resultLabel.setText("Введіть ціле додатне число");\n                return;\n            }\n            long result = 0;\n            for (int i = 1; i <= limit; i++) result += i;\n            resultLabel.setText("Сума: " + result);`;
      successText = "Введіть число для підрахунку суми";
    } else if (kind === "greeting") {
      calculation = `            resultLabel.setText("Привіт! Застосунок «${escapeJavaString(title)}» успішно працює.");`;
      successText = "Натисніть, щоб побачити результат";
    } else {
      calculation = `            String value = input.getText().toString().trim();\n            if (value.isEmpty()) {\n                resultLabel.setText("Введіть значення");\n                return;\n            }\n            try {\n                double number = Double.parseDouble(normalizeNumber(value));\n                resultLabel.setText("Оброблено: " + format(number));\n            } catch (NumberFormatException error) {\n                resultLabel.setText("Введіть коректне число");\n            }`;
      successText = "Введіть значення";
    }

    return `package com.example.architector;

import android.app.Activity;
import android.graphics.Color;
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

/**
 * ${escapeJavaString(title)}
 * Згенеровано вбудованим детермінованим шаблоном AI Architector.
 * Завдання: ${safePrompt}
 */
public class MainActivity extends Activity implements View.OnClickListener {

    private static final int MATCH = LinearLayout.LayoutParams.MATCH_PARENT;
    private static final int WRAP = LinearLayout.LayoutParams.WRAP_CONTENT;

    private EditText input;
    private TextView resultLabel;
    private Button runButton;

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private GradientDrawable rounded(int color, int radiusDp) {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(color);
        drawable.setCornerRadius(dp(radiusDp));
        return drawable;
    }

    private GradientDrawable pageBackground() {
        return new GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                new int[]{Color.parseColor("#2563EB"), Color.parseColor("#7C3AED")}
        );
    }

    private LinearLayout.LayoutParams params(int width, int height, int topDp) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(width, height);
        params.topMargin = dp(topDp);
        return params;
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(18), dp(24), dp(18), dp(24));
        root.setBackground(pageBackground());

        TextView title = new TextView(this);
        title.setText("${escapeJavaString(title)}");
        title.setTextSize(24);
        title.setGravity(Gravity.CENTER);
        title.setTextColor(Color.WHITE);
        root.addView(title, params(MATCH, WRAP, 0));

        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(20), dp(20), dp(20), dp(20));
        card.setBackground(rounded(Color.WHITE, 20));
        card.setElevation(dp(7));
        root.addView(card, params(MATCH, WRAP, 22));

        TextView hint = new TextView(this);
        hint.setText("${escapeJavaString(successText)}");
        hint.setTextSize(14);
        hint.setTextColor(Color.parseColor("#64748B"));
        card.addView(hint, params(MATCH, WRAP, 0));

        input = new EditText(this);
        input.setHint("${escapeJavaString(inputHint)}");
        input.setSingleLine(true);
        input.setTextSize(17);
        input.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        input.setPadding(dp(14), dp(12), dp(14), dp(12));
        input.setBackground(rounded(Color.parseColor("#F1F5F9"), 12));
        card.addView(input, params(MATCH, WRAP, 10));

        runButton = new Button(this);
        runButton.setText("Обчислити");
        runButton.setTextSize(16);
        runButton.setAllCaps(false);
        runButton.setTextColor(Color.WHITE);
        runButton.setBackground(rounded(Color.parseColor("#0D9488"), 12));
        runButton.setOnClickListener(this);
        card.addView(runButton, params(MATCH, dp(52), 16));

        resultLabel = new TextView(this);
        resultLabel.setText("Результат з’явиться тут");
        resultLabel.setTextSize(16);
        resultLabel.setGravity(Gravity.CENTER);
        resultLabel.setTextColor(Color.parseColor("#0F172A"));
        card.addView(resultLabel, params(MATCH, WRAP, 18));

        scroll.addView(root, new ScrollView.LayoutParams(MATCH, WRAP));
        setContentView(scroll);
    }

    @Override
    public void onClick(View view) {
        if (view == runButton) {
            runTask();
        }
    }

    private double readNumber() {
        String value = input.getText().toString().trim().replace(',', '.');
        return Double.parseDouble(value);
    }

    private String normalizeNumber(String value) {
        return value.trim().replace(',', '.');
    }

    private String format(double value) {
        if (Double.isNaN(value) || Double.isInfinite(value)) return "0";
        return String.format(Locale.US, "%.2f", value);
    }

    private void runTask() {
        try {
${calculation}
        } catch (NumberFormatException error) {
            resultLabel.setText("Введіть коректне число");
        } catch (Exception error) {
            resultLabel.setText("Не вдалося виконати операцію");
        }
    }
}`;
  }

  function buildPythonFallback(prompt, appName) {
    const title = sanitizeAppName(appName || suggestAppName(prompt));
    const safePrompt = sanitizeComment(prompt);
    const kind = detectTaskKind(prompt);
    let implementation;
    let description;

    if (kind === "calculator" || kind === "percent") {
      description = "Обчислює суму після додавання відсотка.";
      implementation = `def calculate_total(base: float, percent: float) -> float:
    """Повертає суму після додавання відсотка."""
    if base < 0 or percent < 0:
        raise ValueError("Сума та відсоток не можуть бути від'ємними")
    return base + base * percent / 100


def main() -> None:
    values = sys.argv[1:]
    if len(values) < 2:
        values = sys.stdin.read().split()
    if len(values) < 2:
        print("Вкажіть суму та відсоток: python main.py 1250 15")
        return
    try:
        base = float(values[0].replace(",", "."))
        percent = float(values[1].replace(",", "."))
        total = calculate_total(base, percent)
    except ValueError as error:
        print(f"Помилка введення: {error}")
        return
    print(f"Результат: {total:.2f}")`;
    } else if (kind === "telegram") {
      description = "Демонструє обробку команд Telegram-бота.";
      implementation = `def handle_message(text: str) -> str:
    """Перетворює команду Telegram на відповідь бота."""
    command = text.strip().lower()
    if command == "/start":
        return "Вітаю! Я готовий допомогти. Напишіть /help."
    if command == "/help":
        return "Доступні команди: /start, /help. Надішліть текст — я повторю його."
    return f"Ви сказали: {text.strip()}"


def main() -> None:
    sample = sys.stdin.read().strip() or "/start"
    print(handle_message(sample))`;
    } else if (kind === "count") {
      description = "Формує послідовність чисел від 1 до n.";
      implementation = `def generate_numbers(n: int) -> list[int]:
    """Повертає числа від 1 до n включно."""
    return list(range(1, n + 1))


def main() -> None:
    parser = argparse.ArgumentParser(description="${escapePythonString(description)}")
    parser.add_argument("n", type=int, help="верхня межа")
    args = parser.parse_args()

    if args.n < 1:
        raise ValueError("n має бути додатним числом")

    print(", ".join(map(str, generate_numbers(args.n))))`;
    } else if (kind === "even") {
      description = "Повертає лише парні числа діапазону.";
      implementation = `def generate_even(n: int) -> list[int]:
    """Повертає парні числа від 2 до n."""
    return list(range(2, n + 1, 2))


def main() -> None:
    parser = argparse.ArgumentParser(description="${escapePythonString(description)}")
    parser.add_argument("n", type=int, help="верхня межа")
    args = parser.parse_args()

    if args.n < 2:
        raise ValueError("n має бути не менше 2")

    print(", ".join(map(str, generate_even(args.n))))`;
    } else if (kind === "prime") {
      description = "Знаходить прості числа до заданої межі.";
      implementation = `def is_prime(number: int) -> bool:
    """Перевіряє, чи є число простим."""
    if number < 2:
        return False
    divisor = 2
    while divisor * divisor <= number:
        if number % divisor == 0:
            return False
        divisor += 1
    return True


def generate_primes(limit: int) -> list[int]:
    """Повертає всі прості числа до limit включно."""
    return [number for number in range(2, limit + 1) if is_prime(number)]


def main() -> None:
    parser = argparse.ArgumentParser(description="${escapePythonString(description)}")
    parser.add_argument("limit", type=int, help="верхня межа")
    args = parser.parse_args()

    if args.limit < 2:
        raise ValueError("limit має бути не менше 2")

    print(", ".join(map(str, generate_primes(args.limit))))`;
    } else if (kind === "factorial") {
      description = "Обчислює факторіал числа.";
      implementation = `def factorial(number: int) -> int:
    """Обчислює факторіал невід'ємного цілого числа."""
    if number < 0:
        raise ValueError("факторіал визначено лише для невід'ємних чисел")
    result = 1
    for value in range(2, number + 1):
        result *= value
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="${escapePythonString(description)}")
    parser.add_argument("number", type=int, help="число")
    args = parser.parse_args()

    print(factorial(args.number))`;
    } else if (kind === "sum") {
      description = "Обчислює суму чисел від 1 до n.";
      implementation = `def sum_range(n: int) -> int:
    """Повертає суму чисел від 1 до n."""
    if n < 1:
        raise ValueError("n має бути додатним числом")
    return sum(range(1, n + 1))


def main() -> None:
    parser = argparse.ArgumentParser(description="${escapePythonString(description)}")
    parser.add_argument("n", type=int, help="верхня межа")
    args = parser.parse_args()

    print(sum_range(args.n))`;
    } else if (kind === "greeting") {
      description = "Демонструє привітальний сценарій.";
      implementation = `def create_greeting(name: str = "Користувач") -> str:
    """Створює персоналізоване привітання."""
    clean_name = name.strip() or "Користувач"
    return f"Привіт, {clean_name}! Ласкаво просимо до ${escapePythonString(title)}."


def main() -> None:
    parser = argparse.ArgumentParser(description="${escapePythonString(description)}")
    parser.add_argument("name", nargs="?", default="Користувач", help="ім'я користувача")
    args = parser.parse_args()

    print(create_greeting(args.name))`;
    } else {
      description = "Обробляє числове значення й повертає результат.";
      implementation = `def solve(value: float) -> float:
    """Обробляє значення відповідно до опису задачі."""
    if value < 0:
        raise ValueError("значення не має бути від'ємним")
    return round(value * value, 2)


def main() -> None:
    parser = argparse.ArgumentParser(description="${escapePythonString(description)}")
    parser.add_argument("value", type=float, help="числове значення")
    args = parser.parse_args()

    print(f"Результат: {solve(args.value)}")`;
    }

    return `#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
${escapePythonString(title)}
${description}

Завдання: ${safePrompt}
Створено вбудованим детермінованим шаблоном AI Architector.
"""

import argparse
import sys

${implementation}


if __name__ == "__main__":
    main()
`;
  }

  function detectTaskKind(prompt) {
    const text = String(prompt || "").toLowerCase();
    if (/2048|мінігра|mini.?game|гра\b|game/i.test(text)) return "game";
    if (/лендинг|landing|saas|лендінг/i.test(text)) return "landing";
    if (/калькулятор|calculator/i.test(text)) return "calculator";
    if (/telegram|телеграм|бот|bot/i.test(text)) return "telegram";
    if (/прост|primal|prime/i.test(text)) return "prime";
    if (/факторіал|factorial/i.test(text)) return "factorial";
    if (/парн|even/i.test(text)) return "even";
    if (/від 1 до n|послідовн|числа від 1|чисел від 1|count|range|цикл/i.test(text)) return "count";
    if (/сум(а|и)|підсум|sum/i.test(text)) return "sum";
    if (/квадрат|square/i.test(text)) return "square";
    if (/відсот|процент|кредит|interest|compound/i.test(text)) return "percent";
    if (/привіт|hello|greeting/i.test(text)) return "greeting";
    return "generic";
  }

  function suggestAppName(prompt) {
    const text = String(prompt || "").toLowerCase();
    if (/калькулятор|calculator/.test(text)) return "Калькулятор";
    if (/2048|мінігра|mini.?game/.test(text)) return "2048 Neon";
    if (/лендинг|landing|saas/.test(text)) return "Pulse Landing";
    if (/відсот|процент|кредит|фінанс/.test(text)) return "Фінансовий калькулятор";
    if (/задач|todo|планув|planner/.test(text)) return "Planner";
    if (/погод|weather/.test(text)) return "Погода";
    if (/чат|chat/.test(text)) return "Мій чат";
    if (/числ|номер|counter/.test(text)) return "Генератор чисел";
    if (/фото|photo|галере/.test(text)) return "Галерея";
    if (/музи|music|ауді/.test(text)) return "Музика";
    return "Мій застосунок";
  }

  function sanitizeAppName(value) {
    const cleaned = String(value || "")
      .replace(/[<>]/g, "")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 60);
    return cleaned || "AI Застосунок";
  }

  function sanitizeComment(value) {
    return String(value || "")
      .replace(/\*\//g, "* /")
      .replace(/[\r\n]+/g, " ")
      .trim()
      .slice(0, 280);
  }

  function escapeHtml(value) {
    return String(value || "")
      .replace(/&/g, "&" + "amp;")
      .replace(/</g, "&" + "lt;")
      .replace(/>/g, "&" + "gt;")
      .replace(/"/g, "&" + "quot;")
      .replace(/'/g, "&" + "#039;");
  }

  function escapeJavaString(value) {
    return String(value)
      .replace(/\\/g, "\\\\")
      .replace(/"/g, '\\"')
      .replace(/\r?\n/g, " ");
  }

  function escapePythonString(value) {
    return String(value)
      .replace(/\\/g, "\\\\")
      .replace(/"""/g, "\\\"\\\"\\\"")
      .replace(/\r?\n/g, " ");
  }

  function setupQuickPresets() {
    if (!elements.quickPresetsGrid) return;
    elements.quickPresetsGrid.addEventListener("click", (event) => {
      const button = event.target.closest("[data-preset]");
      if (!button || state.generating) return;
      const preset = PRESETS[button.dataset.preset];
      if (!preset) return;

      state.prompts[preset.mode] = preset.prompt;
      state.appName = preset.appName || "";
      setMode(preset.mode, false);
      elements.appNameInput.value = preset.mode === "android" ? state.appName : "";
      elements.promptInput.value = preset.prompt;
      updatePromptCounter();

      elements.quickPresetsGrid.querySelectorAll("[data-preset]").forEach((item) => {
        item.setAttribute("aria-pressed", String(item === button));
      });
      showToast(`Сценарій «${button.querySelector("strong").textContent}» підготовлено. Натисніть «Згенерувати код».`, "success");
      log(`[PRESET] ${button.querySelector("strong").textContent}: поля заповнено. Очікує натискання «Згенерувати код».`, "success");
    });
  }

  function setupLivePreview() {
    if (!elements.previewDialog || !elements.livePreviewFrame) return;
    elements.previewCodeButton.addEventListener("click", openLivePreview);
    elements.closePreviewButton.addEventListener("click", closeLivePreview);
    elements.refreshPreviewButton.addEventListener("click", refreshLivePreview);
    elements.previewCopyButton.addEventListener("click", copyCurrentCode);
    elements.livePreviewFrame.addEventListener("load", () => {
      elements.previewStatus.textContent = "Preview запущено";
    });
    elements.previewDialog.addEventListener("click", (event) => {
      if (event.target !== elements.previewDialog) return;
      const bounds = elements.previewDialog.getBoundingClientRect();
      const inside = event.clientX >= bounds.left && event.clientX <= bounds.right &&
        event.clientY >= bounds.top && event.clientY <= bounds.bottom;
      if (!inside) closeLivePreview();
    });
  }

  function updateCodeMetrics() {
    const code = state.currentCode || "";
    const lines = code ? code.split(/\r\n|\r|\n/).length : 0;
    const characters = Array.from(code).length;
    elements.codeLineCount.textContent = `${lines} ${pluralize(lines, "рядок", "рядки", "рядків")}`;
    elements.codeCharacterCount.textContent = `${characters.toLocaleString("uk-UA")} ${pluralize(characters, "символ", "символи", "символів")}`;
  }

  function pluralize(value, one, few, many) {
    const number = Math.abs(Number(value) || 0);
    const mod10 = number % 10;
    const mod100 = number % 100;
    if (mod10 === 1 && mod100 !== 11) return one;
    if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return few;
    return many;
  }

  function updatePreviewAvailability() {
    if (!elements.previewCodeButton) return;
    const canPreview = Boolean(state.currentCode && state.currentMode === "web" && /<html[\s>]|<!doctype\s+html/i.test(state.currentCode));
    elements.previewCodeButton.disabled = !canPreview;
    elements.previewCodeButton.title = canPreview
      ? "Запустити згенерований Web-код в ізольованому preview"
      : "Live Preview доступний для результату в режимі Web / JS";
  }

  function buildPreviewDocument(code) {
    const policy = `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'">`;
    const document = String(code || "");
    const head = /<head(?:\s[^>]*)?>/i.exec(document);
    if (head) {
      const insertAt = head.index + head[0].length;
      return document.slice(0, insertAt) + policy + document.slice(insertAt);
    }
    const doctype = /^\s*<!doctype\s+html[^>]*>/i.exec(document);
    if (doctype) {
      const insertAt = doctype[0].length;
      return document.slice(0, insertAt) + "\n<head>" + policy + "</head>" + document.slice(insertAt);
    }
    return "<!doctype html>\n<html><head>" + policy + "</head><body>" + document + "</body></html>";
  }

  function openLivePreview() {
    if (!state.currentCode || state.currentMode !== "web") {
      showToast("Live Preview доступний для Web / JS результату", "error");
      return;
    }
    elements.previewStatus.textContent = "Запускаємо preview…";
    elements.livePreviewFrame.srcdoc = buildPreviewDocument(state.currentCode);
    if (typeof elements.previewDialog.showModal === "function") {
      elements.previewDialog.showModal();
    } else {
      elements.previewDialog.setAttribute("open", "");
    }
  }

  function refreshLivePreview() {
    elements.previewStatus.textContent = "Перезапускаємо preview…";
    elements.livePreviewFrame.srcdoc = buildPreviewDocument(state.currentCode);
  }

  function closeLivePreview() {
    if (typeof elements.previewDialog.close === "function") {
      elements.previewDialog.close();
    } else {
      elements.previewDialog.removeAttribute("open");
    }
    elements.previewCodeButton.focus();
  }

  function displayCode(code, source = "") {
    state.currentCode = String(code || "");
    state.currentSource = source;
    state.currentMode = state.mode;
    elements.codeOutput.textContent = state.currentCode;
    elements.codeViewer.hidden = false;
    elements.codeEmptyState.hidden = true;
    elements.codeViewerEmpty.classList.remove("has-code");
    elements.copyCodeButton.disabled = !state.currentCode;
    elements.downloadCodeButton.disabled = !state.currentCode;
    updateOutputLabels();
    updateCodeMetrics();
    updatePreviewAvailability();
  }

  async function copyCurrentCode() {
    if (!state.currentCode) return;
    try {
      let copied = false;
      if (navigator.clipboard && window.isSecureContext) {
        try {
          await navigator.clipboard.writeText(state.currentCode);
          copied = true;
        } catch (clipboardError) {
          copied = false;
        }
      }
      if (!copied) {
        const helper = document.createElement("textarea");
        helper.value = state.currentCode;
        helper.setAttribute("readonly", "");
        helper.style.position = "fixed";
        helper.style.opacity = "0";
        document.body.appendChild(helper);
        helper.select();
        copied = document.execCommand("copy");
        helper.remove();
        if (!copied) throw new Error("copy failed");
      }
      setCopyFeedback(true);
      showToast("Код скопійовано в буфер обміну", "success");
      log("[EXPORT] Код скопійовано.", "success");
    } catch (error) {
      showToast("Не вдалося скопіювати код", "error");
      log(`[ПОМИЛКА] Копіювання: ${error.message}`, "error");
    }
  }

  function setCopyFeedback(isCopied) {
    if (!elements.copyCodeButton || !elements.copyCodeLabel) return;
    elements.copyCodeButton.classList.toggle("is-copied", isCopied);
    elements.copyCodeButton.setAttribute("aria-label", isCopied ? "Код скопійовано" : "Копіювати код");
    elements.copyCodeLabel.textContent = isCopied ? "Скопійовано!" : "Копіювати";
    if (state.copyFeedbackTimer) {
      window.clearTimeout(state.copyFeedbackTimer);
      state.copyFeedbackTimer = null;
    }
    if (isCopied) {
      state.copyFeedbackTimer = window.setTimeout(() => {
        setCopyFeedback(false);
        state.copyFeedbackTimer = null;
      }, 1800);
    }
  }

  function downloadCurrentCode() {
    if (!state.currentCode) return;
    const resultMode = state.currentMode || state.mode;
    const extension = resultMode === "android" ? "java" : resultMode === "web" ? "html" : "py";
    const suggestedName = resultMode === "android"
      ? (state.appName || suggestAppName(state.prompts[resultMode]))
      : resultMode === "web" ? "index" : "main";
    const fileName = `${sanitizeFileName(suggestedName)}.${extension}`;

    // Android WebView cannot hand blob: URLs to DownloadManager. The native
    // wrapper exposes a narrow bridge that writes the UTF-8 source directly
    // into the public Downloads collection instead.
    const androidBridge = window.AIArchitectorAndroid;
    if (androidBridge && typeof androidBridge.saveTextFile === "function") {
      try {
        const result = androidBridge.saveTextFile(fileName, state.currentCode);
        if (typeof result === "string" && result.startsWith("ERROR:")) {
          throw new Error(result.slice(6).trim() || "Unknown native export error");
        }
        showToast(`Файл ${fileName} збережено`, "success");
        log(`[EXPORT] Збережено файл ${fileName}.`, "success");
      } catch (error) {
        showToast("Не вдалося зберегти файл на Android", "error");
        log(`[ПОМИЛКА] Android export: ${error.message}`, "error");
      }
      return;
    }

    const blob = new Blob([state.currentCode], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = fileName;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast(`Файл ${fileName} завантажено`, "success");
    log(`[EXPORT] Збережено файл ${fileName}.`, "success");
  }

  function sanitizeFileName(value) {
    const cleaned = String(value || "project")
      .replace(/[\\/:*?"<>|]/g, "-")
      .replace(/\s+/g, "_")
      .replace(/_+/g, "_")
      .replace(/^[-_.]+|[-_.]+$/g, "")
      .slice(0, 70);
    return cleaned || "project";
  }

  function setupApiDialog() {
    elements.apiSettingsButton.addEventListener("click", openApiDialog);
    elements.apiCloseButton.addEventListener("click", closeApiDialog);

    elements.apiProvider.addEventListener("change", () => {
      if (elements.apiProvider.value === "ollama") {
        elements.apiBaseUrl.value = DEFAULTS.ollamaBaseUrl;
        elements.apiModel.value = DEFAULTS.ollamaModel;
        setDialogStatus("Ollama буде викликана через OpenAI-сумісний /v1/chat/completions endpoint.", "success");
      } else {
        setDialogStatus("Вкажіть базову адресу OpenAI-сумісного endpoint і назву моделі.");
      }
    });

    elements.useOllamaButton.addEventListener("click", () => {
      elements.apiProvider.value = "ollama";
      elements.apiBaseUrl.value = DEFAULTS.ollamaBaseUrl;
      elements.apiModel.value = DEFAULTS.ollamaModel;
      setDialogStatus("Параметри Ollama localhost заповнено. Натисніть «Зберегти».", "success");
      showToast("Налаштування Ollama заповнено", "success");
    });

    elements.toggleApiKeyButton.addEventListener("click", () => {
      const willShow = elements.apiKey.type === "password";
      elements.apiKey.type = willShow ? "text" : "password";
      elements.toggleApiKeyButton.textContent = willShow ? "Приховати" : "Показати";
      elements.toggleApiKeyButton.setAttribute("aria-pressed", String(willShow));
    });

    elements.clearApiKeyButton.addEventListener("click", () => {
      elements.apiKey.value = "";
      setDialogStatus("API-ключ очищено з форми. Після збереження він не залишиться у sessionStorage.");
    });

    elements.apiSaveButton.addEventListener("click", saveApiConfig);
    elements.apiTestButton.addEventListener("click", testApiConfig);
    elements.apiClearButton.addEventListener("click", () => {
      clearApiConfig();
      closeApiDialog();
      showToast("Відкочено вбудований template fallback", "success");
    });

    elements.apiDialog.addEventListener("click", (event) => {
      if (event.target !== elements.apiDialog) return;
      const bounds = elements.apiDialog.getBoundingClientRect();
      const inside = event.clientX >= bounds.left && event.clientX <= bounds.right &&
        event.clientY >= bounds.top && event.clientY <= bounds.bottom;
      if (!inside) closeApiDialog();
    });
  }

  function openApiDialog() {
    if (state.apiConfig) {
      elements.apiProvider.value = state.apiConfig.provider || "custom";
      elements.apiBaseUrl.value = state.apiConfig.baseUrl || "";
      elements.apiModel.value = state.apiConfig.model || "";
      elements.apiKey.value = state.apiConfig.apiKey || "";
      setDialogStatus("Налаштування відновлено з поточної сесії. API-ключ зберігається лише в sessionStorage.", "success");
    } else {
      elements.apiProvider.value = "custom";
      elements.apiBaseUrl.value = "";
      elements.apiModel.value = "";
      elements.apiKey.value = "";
      setDialogStatus("Без налаштувань workspace використовуватиме вбудований шаблон.");
    }

    if (typeof elements.apiDialog.showModal === "function") {
      elements.apiDialog.showModal();
    } else {
      elements.apiDialog.setAttribute("open", "");
    }
    window.setTimeout(() => elements.apiBaseUrl.focus(), 50);
  }

  function closeApiDialog() {
    if (typeof elements.apiDialog.close === "function") {
      elements.apiDialog.close();
    } else {
      elements.apiDialog.removeAttribute("open");
    }
  }

  function readApiForm() {
    return {
      provider: elements.apiProvider.value === "ollama" ? "ollama" : "custom",
      baseUrl: elements.apiBaseUrl.value.trim(),
      model: elements.apiModel.value.trim(),
      apiKey: elements.apiKey.value.trim()
    };
  }

  function validateApiForm(config) {
    if (!config.baseUrl) return "Вкажіть Base URL endpoint.";
    if (!config.model) return "Вкажіть назву моделі.";

    let url;
    try {
      url = new URL(config.baseUrl);
    } catch (error) {
      return "Base URL має бути повною коректною URL-адресою.";
    }
    if (!['http:', 'https:'].includes(url.protocol)) {
      return "Підтримуються лише HTTP та HTTPS endpoints.";
    }
    return "";
  }

  function saveApiConfig() {
    const config = readApiForm();
    const error = validateApiForm(config);
    if (error) {
      setDialogStatus(error, "error");
      showToast(error, "error");
      return;
    }

    try {
      normalizeChatEndpoint(config.baseUrl, config.provider);
    } catch (endpointError) {
      setDialogStatus(endpointError.message, "error");
      return;
    }

    state.apiConfig = config;
    try {
      sessionStorage.setItem(STORAGE_KEYS.api, JSON.stringify(config));
    } catch (storageError) {
      setDialogStatus("Браузер не дозволив зберегти налаштування в sessionStorage.", "error");
      return;
    }

    updateApiIndicator();
    closeApiDialog();
    showToast("API-налаштування збережено в поточній сесії", "success");
    log(`[API] Налаштовано провайдера «${config.provider}», модель «${config.model}».`, "success");
  }

  function clearApiConfig() {
    state.apiConfig = null;
    try {
      sessionStorage.removeItem(STORAGE_KEYS.api);
    } catch (error) {
      console.warn("Не вдалося очистити API-конфігурацію:", error);
    }
    elements.apiProvider.value = "custom";
    elements.apiBaseUrl.value = "";
    elements.apiModel.value = "";
    elements.apiKey.value = "";
    updateApiIndicator();
    log("[API] З'єднання вимкнено. Активовано вбудований template fallback.");
  }

  async function testApiConfig() {
    const config = readApiForm();
    const validationError = validateApiForm(config);
    if (validationError) {
      setDialogStatus(validationError, "error");
      return;
    }

    elements.apiTestButton.disabled = true;
    elements.apiTestButton.textContent = "Перевіряємо…";
    setDialogStatus("Надсилаємо короткий тестовий запит…");

    try {
      const endpoint = normalizeChatEndpoint(config.baseUrl, config.provider);
      const headers = { "Content-Type": "application/json" };
      if (config.apiKey) headers.Authorization = `Bearer ${config.apiKey}`;

      const controller = new AbortController();
      const timeoutId = window.setTimeout(() => controller.abort(), 20000);
      try {
        const response = await fetch(endpoint, {
          method: "POST",
          headers,
          body: JSON.stringify({
            model: config.model,
            messages: [{ role: "user", content: "Reply with OK" }],
            temperature: 0,
            stream: false
          }),
          signal: controller.signal
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const data = await response.json();
        const content = extractMessageContent(data);
        if (!content) throw new Error("Endpoint повернув порожню відповідь");
        setDialogStatus("З’єднання працює. Можна зберегти налаштування.", "success");
        showToast("API endpoint доступний", "success");
      } finally {
        window.clearTimeout(timeoutId);
      }
    } catch (error) {
      const message = error.name === "AbortError" ? "Час очікування минув" : error.message;
      setDialogStatus(`Не вдалося підключитися: ${message}. Перевірте URL, модель, CORS і запуск Ollama.`, "error");
      showToast("Перевірка API не пройдена", "error");
    } finally {
      elements.apiTestButton.disabled = false;
      elements.apiTestButton.textContent = "Перевірити";
    }
  }

  function setDialogStatus(message, type = "") {
    elements.apiDialogStatus.textContent = message;
    elements.apiDialogStatus.classList.remove("success", "error");
    if (type) elements.apiDialogStatus.classList.add(type);
  }

  function updateApiIndicator() {
    const hasApi = Boolean(state.apiConfig && state.apiConfig.baseUrl && state.apiConfig.model);
    const statusText = elements.workspaceEngineStatus.querySelector("span");
    if (statusText) {
      statusText.textContent = hasApi ? `API: ${state.apiConfig.model}` : "Вбудований режим";
    }
    elements.workspaceEngineStatus.classList.toggle("api-active", hasApi);

    const badgeDot = document.createElement("i");
    const badgeText = hasApi ? `API: ${state.apiConfig.model}` : "Template fallback";
    elements.engineBadge.textContent = "";
    elements.engineBadge.appendChild(badgeDot);
    elements.engineBadge.appendChild(document.createTextNode(` ${badgeText}`));
    elements.engineBadge.classList.toggle("api-active", hasApi);
  }

  function setupConsole() {
    elements.consoleLog.textContent = "";
  }

  function setupNativeApp() {
    if (!window.AIArchitectorAndroid) return;
    document.body.classList.add("native-app");

    const downloadsTitle = byId("downloads-title");
    if (downloadsTitle) downloadsTitle.textContent = "AI Architector уже у вашому застосунку";

    const downloadsCopy = document.querySelector(".downloads-copy > p:not(.eyebrow)");
    if (downloadsCopy) {
      downloadsCopy.textContent = "Користуйтеся browser workspace, локальною історією та Live Preview без завантаження додаткових файлів.";
    }

    const actions = document.querySelector(".download-actions");
    if (actions) {
      actions.textContent = "";
      const installed = document.createElement("div");
      installed.className = "native-installed-card";
      installed.innerHTML = '<span aria-hidden="true">✓</span><div><strong>Desktop-версія доступна на сайті</strong><small>Відкрийте цю сторінку в сучасному браузері, щоб завантажити Windows ZIP.</small></div>';
      actions.appendChild(installed);
    }

    document.querySelectorAll('.footer-links a[href*="downloads/"]').forEach((link) => link.hidden = true);
    const installGuides = document.querySelector(".install-guides");
    if (installGuides) installGuides.hidden = true;
  }

  function log(message, level = "info") {
    const now = new Date();
    const time = now.toLocaleTimeString("uk-UA", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    const prefix = level === "success" ? "[SUCCESS]" : level === "error" ? "[ERROR]" : "[INFO]";
    const line = `${time} ${prefix} ${message}`;
    elements.consoleLog.textContent += `${line}\n`;
    const lines = elements.consoleLog.textContent.split("\n");
    if (lines.length > 250) {
      elements.consoleLog.textContent = lines.slice(-200).join("\n");
    }
    elements.consoleLog.scrollTop = elements.consoleLog.scrollHeight;
  }

  function setupHistory() {
    state.history = readHistory();
    renderHistory();

    elements.clearHistoryButton.addEventListener("click", () => {
      if (!state.history.length) return;
      if (!window.confirm("Видалити всі збережені проєкти з історії?")) return;
      state.history = [];
      persistHistory();
      renderHistory();
      showToast("Історію проєктів очищено", "success");
      log("[HISTORY] Усі проєкти видалено.");
    });
  }

  function readHistory() {
    try {
      const raw = localStorage.getItem(STORAGE_KEYS.history);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) return [];
      return parsed
        .filter((item) => item && typeof item === "object" &&
          typeof item.code === "string" &&
          typeof item.prompt === "string" &&
          ["android", "python", "web"].includes(item.mode))
        .map((item) => ({
          ...item,
          id: typeof item.id === "string" ? item.id : `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
          name: sanitizeAppName(item.name || item.appName || suggestAppName(item.prompt)),
          appName: typeof item.appName === "string" ? item.appName : "",
          source: typeof item.source === "string" ? item.source : "Історія сесії",
          createdAt: Number.isNaN(Date.parse(item.createdAt)) ? new Date().toISOString() : item.createdAt
        }))
        .slice(0, DEFAULTS.maxHistoryItems);
    } catch (error) {
      console.warn("Не вдалося прочитати історію:", error);
      return [];
    }
  }

  function persistHistory() {
    try {
      localStorage.setItem(STORAGE_KEYS.history, JSON.stringify(state.history));
    } catch (error) {
      console.warn("Не вдалося зберегти історію:", error);
      showToast("Не вдалося зберегти історію у localStorage", "error");
    }
  }

  function saveHistoryProject(prompt, appName, code, source) {
    const entry = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      name: sanitizeAppName(appName || suggestAppName(prompt)),
      prompt,
      appName,
      mode: state.mode,
      code,
      source,
      metrics: {
        lines: code ? code.split(/\r\n|\r|\n/).length : 0,
        characters: Array.from(code || "").length
      },
      createdAt: new Date().toISOString()
    };

    state.history = [entry, ...state.history].slice(0, DEFAULTS.maxHistoryItems);
    persistHistory();
    renderHistory();
  }

  function renderHistory() {
    elements.historyList.textContent = "";
    elements.historyCount.textContent = String(state.history.length);
    elements.clearHistoryButton.disabled = state.history.length === 0;

    if (!state.history.length) {
      const empty = document.createElement("p");
      empty.className = "history-empty";
      empty.id = "history-empty";
      empty.textContent = "Тут поки немає результатів. Останні 10 запитів автоматично з’являться тут після генерації.";
      elements.historyList.appendChild(empty);
      return;
    }

    state.history.forEach((entry) => {
      const item = document.createElement("article");
      item.className = "history-item";

      const icon = document.createElement("span");
      icon.className = `history-file-icon${entry.mode === "python" ? " python" : entry.mode === "web" ? " web" : ""}`;
      icon.setAttribute("aria-hidden", "true");
      icon.textContent = entry.mode === "python" ? "PY" : entry.mode === "web" ? "WEB" : "J";

      const main = document.createElement("div");
      main.className = "history-item-main";
      const title = document.createElement("strong");
      title.className = "history-item-title";
      title.textContent = entry.name;
      const meta = document.createElement("span");
      meta.className = "history-item-meta";
      const date = new Date(entry.createdAt);
      const modeLabel = entry.mode === "python" ? "Python" : entry.mode === "web" ? "Web / JavaScript" : "Android / Java";
      meta.textContent = `${modeLabel} · ${date.toLocaleString("uk-UA")}`;
      main.append(title, meta);

      const actions = document.createElement("div");
      actions.className = "history-item-actions";
      const loadButton = document.createElement("button");
      loadButton.className = "button button-secondary";
      loadButton.type = "button";
      loadButton.textContent = "Відновити";
      loadButton.setAttribute("aria-label", `Відновити результат ${entry.name}`);
      loadButton.addEventListener("click", () => loadHistoryProject(entry));

      const deleteButton = document.createElement("button");
      deleteButton.className = "button button-secondary history-delete";
      deleteButton.type = "button";
      deleteButton.textContent = "Видалити";
      deleteButton.setAttribute("aria-label", `Видалити проєкт ${entry.name}`);
      deleteButton.addEventListener("click", () => deleteHistoryProject(entry.id));

      actions.append(loadButton, deleteButton);
      item.append(icon, main, actions);
      elements.historyList.appendChild(item);
    });
  }

  function loadHistoryProject(entry) {
    state.mode = ["android", "python", "web"].includes(entry.mode) ? entry.mode : "android";
    state.prompts[state.mode] = entry.prompt || "";
    state.appName = entry.appName || "";
    elements.promptInput.value = state.prompts[state.mode];
    elements.appNameInput.value = state.appName;
    setMode(state.mode, false);
    displayCode(entry.code, entry.source || "Історія проєктів");
    updatePromptCounter();
    log(`[HISTORY] Завантажено проєкт «${entry.name}».`, "success");
    showToast("Проєкт завантажено з історії", "success");
    document.getElementById("workspace").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function deleteHistoryProject(id) {
    const entry = state.history.find((item) => item.id === id);
    if (!entry) return;
    if (!window.confirm(`Видалити проєкт «${entry.name}» з історії?`)) return;
    state.history = state.history.filter((item) => item.id !== id);
    persistHistory();
    renderHistory();
    showToast("Проєкт видалено з історії", "success");
    log(`[HISTORY] Видалено проєкт «${entry.name}».`);
  }

  function showToast(message, type = "info") {
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.setAttribute("role", "status");
    toast.textContent = message;
    elements.toastRegion.appendChild(toast);
    window.setTimeout(() => {
      toast.classList.add("leaving");
      window.setTimeout(() => toast.remove(), 200);
    }, 3400);
  }

  function restoreSessionApiConfig() {
    try {
      const raw = sessionStorage.getItem(STORAGE_KEYS.api);
      if (!raw) return;
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed.baseUrl === "string" && typeof parsed.model === "string") {
        state.apiConfig = {
          provider: parsed.provider === "ollama" ? "ollama" : "custom",
          baseUrl: parsed.baseUrl,
          model: parsed.model,
          apiKey: typeof parsed.apiKey === "string" ? parsed.apiKey : ""
        };
      }
    } catch (error) {
      console.warn("Не вдалося відновити API-налаштування сесії:", error);
      sessionStorage.removeItem(STORAGE_KEYS.api);
    }
  }

  // Відновлення налаштувань API виконується до першого рендера індикаторів.
  restoreSessionApiConfig();

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
})();
