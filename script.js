(() => {
  "use strict";

  // Polyfill for AbortSignal.timeout (supported in Chrome 114+, Firefox 122+, Safari 16.4+)
  if (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout !== "function") {
    AbortSignal.timeout = function(ms) {
      const controller = new AbortController();
      setTimeout(() => controller.abort(), ms);
      return controller.signal;
    };
  }

  const STORAGE_KEYS = {
    theme: "aiArchitectorTheme",
    history: "aiArchitectorProjectHistory",
    api: "aiArchitectorApiSession",
    localModel: "aiArchitectorLocalModelSession",
    nvidiaNimKey: "aiArchitectorNvidiaNimKey"
  };

  const DEFAULTS = {
    androidPrompt: "Створи мобільний додаток для розрахунку складних відсотків і кредитів.",
    pythonPrompt: "Напиши код, який виводить числа від 1 до n.",
    webPrompt: "Створи сучасний лендінг для SaaS-стартапу з адаптивною версткою та CTA-формою.",
    ollamaBaseUrl: "http://localhost:8080/v1",
    ollamaDirectUrl: "http://localhost:11500/v1",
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
    localModelConfig: null,
    localServerStatus: { primary: false, fallback: false, models: [], checkedAt: 0 },
    generating: false,
    requestController: null,
    history: [],
    copyFeedbackTimer: null
  };

  const byId = (id) => document.getElementById(id);

  // Elements will be initialized in init() after DOM is ready
  let elements = {};

  const wait = (milliseconds) => new Promise((resolve) => window.setTimeout(resolve, milliseconds));

  function init() {
    // Initialize all DOM elements after DOM is ready
    elements = {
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
      generateOfflineButton: byId("generate-offline-button"),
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
      codeContainer: byId("code-container"),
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
      useLocalModelButton: byId("use-local-model-button"),
      useNvidiaNimButton: byId("use-nvidia-nim-button"),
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

    // Log missing elements for debugging
    const missingElements = Object.entries(elements).filter(([, el]) => !el).map(([name]) => name);
    if (missingElements.length) {
      console.warn("AI Architector: missing DOM elements:", missingElements.join(", "));
    }

    if (!elements.apiDialog || !elements.generateButton) {
      console.error("AI Architector: не вдалося ініціалізувати основні елементи сторінки.");
      return;
    }

    console.log("AI Architector: DOM elements initialized, starting setup...");

    // Wrap each setup in try-catch so one failure doesn't break others
    const runSetup = (name, fn) => {
      try {
        fn();
        console.log(`AI Architector: ${name} initialized`);
      } catch (err) {
        console.error(`AI Architector: ${name} failed:`, err);
      }
    };

    runSetup("theme", setupTheme);
    runSetup("navigation", setupNavigation);
    runSetup("workspace", setupWorkspace);
    runSetup("quickPresets", setupQuickPresets);
    runSetup("livePreview", setupLivePreview);
    runSetup("apiDialog", setupApiDialog);
    runSetup("history", setupHistory);
    runSetup("console", setupConsole);
    runSetup("nativeApp", setupNativeApp);
    runSetup("scrollSpy", setupScrollSpy);

    elements.currentYear.textContent = String(new Date().getFullYear());

    state.prompts.android = elements.promptInput?.value?.trim() || DEFAULTS.androidPrompt;
    updatePromptCounter();
    updateApiIndicator();

    // Auto-load Gemini config from author config (index.html)
    if (!state.apiConfig && window.AI_AUTHOR_CONFIG?.proxyUrl) {
      state.apiConfig = {
        provider: window.AI_AUTHOR_CONFIG.provider || "gemini",
        proxyUrl: window.AI_AUTHOR_CONFIG.proxyUrl,
        model: window.AI_AUTHOR_CONFIG.model || "gemini-3.5-flash-lite",
        apiKey: ""
      };
      state.localModelConfig = null;
      updateApiIndicator();
      log("[GEMINI] Автозавантажено конфігурацію автора з index.html (проксі Cloudflare).", "success");
    }
    
    // Check local server status (non-blocking)
    checkLocalServerStatus().catch(err => console.warn("Local server status check failed:", err));
    
    log("Workspace ініціалізовано. Система готова до роботи.", "success");
  }

  // Helper to create abort signal with timeout (with polyfill fallback)
  function createAbortSignal(timeoutMs) {
    try {
      return AbortSignal.timeout(timeoutMs);
    } catch (e) {
      // Fallback for browsers without AbortSignal.timeout
      const controller = new AbortController();
      setTimeout(() => controller.abort(), timeoutMs);
      return controller.signal;
    }
  }

  async function checkLocalServerStatus() {
    // Check primary server (port 8080 - our FastAPI proxy with CORS)
    let primaryOk = false;
    let fallbackOk = false;
    let models = [];
    
    let respOk = false;
    try {
      const resp = await fetch("http://localhost:8080/api/status", { 
        method: "GET",
        headers: { "Content-Type": "application/json" },
        signal: createAbortSignal(5000)
      });
      respOk = resp.ok;
      if (resp.ok) {
        const data = await resp.json();
        primaryOk = data.ollama_primary?.available === true;
        fallbackOk = data.ollama_fallback?.available === true;
        models = data.all_models || [];
        // proxyRunning = true whenever /api/status responds 200 (server.py is up),
        // even if Ollama itself is not available
        if (primaryOk) {
          log(`[Local AI] Primary server (8080) connected. Models: ${models.join(", ") || "none"}`, "success");
        } else if (fallbackOk) {
          log(`[Local AI] Fallback server (11434) connected. Models: ${models.join(", ") || "none"}`, "success");
        } else {
          log("[Local AI] Server (8080) running but no Ollama instance available on 11500 or 11434 — NVIDIA NIM proxy still available", "info");
        }
      }
    } catch (e) {
      log("[Local AI] Primary server (8080) not running. Start server.py for AI generation.", "error");
    }
    
    // If primary not ok, try direct fallback (11500 - desktop Ollama with OLLAMA_ORIGINS=*)
    if (!primaryOk) {
      try {
        const resp = await fetch("http://localhost:11500/api/tags", { 
          method: "GET",
          signal: createAbortSignal(3000)
        });
        if (resp.ok) {
          const data = await resp.json();
          const directModels = data.models?.map(m => m.name) || [];
          if (directModels.length) {
            fallbackOk = true;
            models = directModels;
            log(`[Local AI] Direct desktop Ollama (11500) available. Models: ${directModels.join(", ")}`, "success");
          }
        }
      } catch (e) {
        // Silent - fallback not available
      }
    }
    
    state.localServerStatus = {
      primary: primaryOk,
      fallback: fallbackOk,
      proxyRunning: respOk,
      models: models,
      checkedAt: Date.now()
    };
    updateApiIndicator();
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
    if (!("IntersectionObserver" in window) || !elements.primaryNav) return;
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

  // Helper to safely add event listeners
  function safeAddEventListener(element, event, handler) {
    if (element && typeof handler === "function") {
      try {
        element.addEventListener(event, handler);
      } catch (err) {
        console.warn(`Failed to add ${event} listener:`, err);
      }
    }
  }

  function setupWorkspace() {
    safeAddEventListener(elements.modeAndroid, "click", () => setMode("android"));
    safeAddEventListener(elements.modePython, "click", () => setMode("python"));
    safeAddEventListener(elements.modeWeb, "click", () => setMode("web"));

    safeAddEventListener(elements.promptInput, "input", () => {
      state.prompts[state.mode] = elements.promptInput?.value || "";
      updatePromptCounter();
    });

    safeAddEventListener(elements.appNameInput, "input", () => {
      state.appName = elements.appNameInput?.value || "";
    });

    safeAddEventListener(elements.generateButton, "click", (event) => {
      if (event.currentTarget !== elements.generateButton) return;
      void generateProject();
    });

    safeAddEventListener(elements.generateOfflineButton, "click", () => {
      void generateOfflineTemplate();
    });

    safeAddEventListener(elements.copyCodeButton, "click", copyCurrentCode);
    safeAddEventListener(elements.downloadCodeButton, "click", downloadCurrentCode);
    safeAddEventListener(elements.clearConsoleButton, "click", () => {
      if (elements.consoleLog) elements.consoleLog.textContent = "";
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
    if (elements.generateOfflineButton) elements.generateOfflineButton.disabled = isGenerating;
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

    // === Пріоритет генерації ===
    // 1) Gemini ключ (author config або localStorage) → хмарний API Google Gemini
    // 2) Локальний сервер (localhost:8080/11500) → локальна модель
    // 3) Інакше → офлайн-шаблон із підказкою
    const authorConfig = window.AI_AUTHOR_CONFIG;
    const isGemini = authorConfig?.provider === "gemini" && !!authorConfig?.proxyUrl;

    const serverStatus = state.localServerStatus || { primary: false, fallback: false, models: [] };
    const hasServer = serverStatus.primary || serverStatus.fallback;

    let config;
    let isLocal;

    if (isGemini) {
      // Gemini через Cloudflare Worker проксі (без ключа в коді)
      config = {
        provider: "gemini",
        proxyUrl: window.AI_AUTHOR_CONFIG?.proxyUrl,
        model: window.AI_AUTHOR_CONFIG?.model || "gemini-3.5-flash-lite",
        apiKey: ""
      };
      isLocal = false;
      state.apiConfig = config;
      state.localModelConfig = null;
      log(`[ГЕНЕРАЦІЯ] Використовується Gemini через проксі Cloudflare. Модель: ${config.model}.`);
    } else if (hasServer) {
      // Локальна модель
      config = state.localModelConfig || state.apiConfig;
      isLocal = !!state.localModelConfig;
      log(`[ГЕНЕРАЦІЯ] Локальний сервер доступний. Ядро AI Architector використовує модель «${config?.model || 'невідома'}».`);
    } else {
      // Нічого не налаштовано → офлайн-шаблон
      config = null;
      isLocal = false;
    }

    try {
      if (config) {
        updateProgress(24, "Підключаюся до ядра AI Architector…");
        log(`[AI] Запит до ядра AI Architector «${config.model}»${isLocal ? " (локальне ядро)" : ""}.`);
        
        generatedCode = await requestCompletion(prompt, appName, (percent) => {
          updateProgress(percent, "Модель аналізує та пише код…");
        });
        
        if (generatedCode) {
          generatedCode = extractCode(generatedCode, state.mode);
          if (!isPlausibleCode(generatedCode, state.mode)) {
            throw new Error("AI code failed validation");
          }
          usedApi = true;
          source = isGemini ? `Ядро AI Architector: ${config.model}` : isLocal ? `Ядро AI Architector (локально): ${config.model}` : `Ядро AI Architector`;
        }
      } else {
        // No AI config at all - throw to trigger offline template
        throw new Error("NO_AI_CONFIG");
      }

      // If we have valid generated code, use it
      if (generatedCode) {
        updateProgress(84, "Перевіряю структуру коду…");
        await wait(220);
        generatedCode = extractCode(generatedCode, state.mode);
        
        displayCode(generatedCode, source);
        const isLocalUsed = usedApi && state.localModelConfig;
        const statusMsg = usedApi 
          ? (isLocalUsed ? "Готово — згенеровано локальною AI" : "Готово — згенеровано AI") 
          : "Готово";
        updateProgress(100, statusMsg);
        log(`[УСПІХ] Код згенерено (${source}).`, "success");
        saveHistoryProject(prompt, appName, generatedCode, source);
        showToast(`Код готовий — ${usedApi ? "нейромережею AI Architector" : "локальний шаблон"}`, "success");
      } else {
        // This shouldn't happen with new logic, but fallback just in case
        throw new Error("EMPTY_RESPONSE");
      }
    } catch (error) {
      const errorMsg = error.message;
      
      if (errorMsg === "LOCAL_SERVER_UNAVAILABLE") {
        log("[ПОПЕРЕДЖЕННЯ] Локальний AI сервер не доступний. Запустіть server.py або перевірте Ollama.", "error");
        showServerUnavailableError(isLocal);
      } else if (errorMsg === "NO_AI_CONFIG") {
        log("[INFO] AI не налаштовано. Генеруємо офлайн-шаблон.", "info");
        showNoConfigError();
      } else if (errorMsg === "AI code failed validation" || errorMsg === "EMPTY_RESPONSE") {
        log(`[ПОПЕРЕДЖЕННЯ] AI повернув невалідний код: ${errorMsg}.`, "error");
        showToast(`AI повернув невалідний код. Спробуйте ще раз або згенеруйте офлайн-шаблон.`, "error");
      } else {
        log(`[ПОМИЛКА] Генерація не вдалася: ${errorMsg}`, "error");
        showToast(`Помилка: ${errorMsg}`, "error");
      }
    } finally {
      // Don't auto-fallback! Wait for user action.
      setGenerating(false);
    }
  }

  function showServerUnavailableError(isLocal) {
    const message = isLocal 
      ? "Локальний AI-сервер не відповідає. Переконайтеся, що:<br>" +
        "• Запущено <code>python server.py --port 8080</code> (порт 8080)<br>" +
        "• Або працює Ollama на порту 11500 (desktop app)<br>" +
        "• Моделі завантажені (<code>ollama list</code>)"
      : "AI endpoint не відповідає. Перевірте URL, модель та CORS налаштування.";
    
    showErrorDialog(
      "Локальна модель недоступна",
      message,
      [
        { text: "🔄 Перевірити знову", action: () => checkLocalServerStatus().then(() => generateProject()) },
        { text: "📋 Згенерувати офлайн-шаблон", action: () => generateOfflineTemplate(), primary: false },
        { text: "⚙️ Налаштування API", action: () => openApiDialog(), primary: false }
      ]
    );
  }

  function showNoConfigError() {
    showErrorDialog(
      "Ядро AI Architector не налаштовано",
      "Для генерації коду потрібно підключити ядро AI Architector.<br>" +
      "Варіанти:<br>" +
      "• <strong>Хмарне ядро AI Architector:</strong> У Налаштуваннях API вкажіть Base URL, модель та свій API-ключ, потім натисніть «Зберегти». Ключ залишається лише у localStorage вашого браузера.<br>" +
      "• <strong>Локальний сервер AI Architector:</strong> Запустіть <code>python server.py</code> та натисніть «Використати локальний сервер» в налаштуваннях<br>" +
      "• <strong>OpenAI-compatible API:</strong> Вкажіть свій endpoint та ключ",
      [
        { text: "⚙️ Відкрити налаштування API", action: () => openApiDialog(), primary: true },
        { text: "📋 Згенерувати офлайн-шаблон", action: () => generateOfflineTemplate(), primary: false }
      ]
    );
  }

  function showErrorDialog(title, message, buttons) {
    // Remove existing error dialog if any
    const existing = document.getElementById("ai-error-dialog");
    if (existing) existing.remove();

    const dialog = document.createElement("dialog");
    dialog.id = "ai-error-dialog";
    dialog.className = "api-dialog";
    
    // Build dialog content without inline onclick handlers
    const headerHtml = `
      <div class="dialog-header">
        <div>
          <p class="panel-kicker">Попередження</p>
          <h2>${title}</h2>
        </div>
        <button class="icon-button" type="button" aria-label="Закрити" id="ai-error-close-btn">
          <svg viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg>
        </button>
      </div>`;
    
    const bodyHtml = `
      <div class="dialog-body">
        <div class="dialog-notice" style="border-color: var(--warning); background: rgba(245,158,11,0.1);">
          <svg viewBox="0 0 24 24" style="color: var(--warning);"><path d="M12 3 4 7v10l8 4 8-4V7l-8-4Zm0 0v18M4 7l8 4 8-4"/></svg>
          <span>${message}</span>
        </div>
      </div>`;
    
    const footerHtml = `
      <div class="dialog-footer" id="ai-error-footer">
        ${buttons.map((btn, i) => `
          <button class="button ${btn.primary ? 'button-primary' : 'button-secondary'}" 
                  type="button" 
                  data-action-index="${i}">
            ${btn.text}
          </button>
        `).join('')}
      </div>`;
    
    dialog.innerHTML = headerHtml + bodyHtml + footerHtml;
    document.body.appendChild(dialog);
    
    // Add event listeners after dialog is in DOM
    const closeBtn = dialog.querySelector("#ai-error-close-btn");
    if (closeBtn) {
      closeBtn.addEventListener("click", () => dialog.close());
    }
    
    const footer = dialog.querySelector("#ai-error-footer");
    if (footer) {
      footer.addEventListener("click", (e) => {
        const btn = e.target.closest("button[data-action-index]");
        if (!btn) return;
        const idx = parseInt(btn.getAttribute("data-action-index"), 10);
        const action = buttons[idx]?.action;
        if (typeof action === "function") {
          try {
            action();
          } catch (err) {
            console.error("Error dialog action failed:", err);
          }
        }
        dialog.close();
      });
    }
    
    // Close on backdrop click
    dialog.addEventListener("click", (e) => {
      if (e.target === dialog) dialog.close();
    });
    
    dialog.showModal();
  }

  function generateOfflineTemplate() {
    if (state.generating) return;
    
    const prompt = elements.promptInput.value.trim();
    const appName = state.mode === "python" ? "" : (state.appName || elements.appNameInput.value.trim());
    if (!prompt) {
      showToast("Спершу опишіть вашу ідею", "error");
      return;
    }

    state.prompts[state.mode] = elements.promptInput.value;
    state.appName = appName;
    setGenerating(true);
    updateProgress(30, "Генерую офлайн-шаблон…");
    log("[INFO] Користувач обрав офлайн-шаблон.");

    setTimeout(() => {
      const generatedCode = buildFallbackForMode(state.mode, prompt, appName);
      displayCode(generatedCode, "Офлайн-шаблон (користувач)");
      updateProgress(100, "Готово — офлайн-шаблон");
      log(`[УСПІХ] Офлайн-шаблон згенерено.`, "success");
      showToast("Офлайн-шаблон готовий", "success");
      setGenerating(false);
    }, 300);
  }

  async function displayCode(code, source) {
    state.currentCode = code;
    state.currentSource = source;
    state.currentMode = state.mode;

    // Hide the entire empty state container
    const emptyContainer = document.getElementById("code-viewer-empty");
    if (emptyContainer) emptyContainer.hidden = true;
    
    // Ensure the container is visible
    if (elements.codeContainer) elements.codeContainer.hidden = false;
    
    // Show the code viewer (remove hidden attribute)
    elements.codeViewer.hidden = false;
    elements.codeViewer.removeAttribute("hidden");
    
    // Determine language for syntax highlighting
    const lang = getLanguageForMode(state.mode);
    
    // Set code content with proper syntax highlighting
    // codeViewer is <pre>, codeOutput is <code> inside it
    elements.codeViewer.className = `code-viewer language-${lang}`;
    elements.codeOutput.textContent = code;
    elements.codeOutput.className = `language-${lang}`;
    
    // Apply syntax highlighting via Prism.js with retry logic
    await highlightWithPrism(elements.codeViewer, lang);
    
    updateCodeMetrics();
    updateOutputLabels();
    elements.copyCodeButton.disabled = false;
    elements.downloadCodeButton.disabled = false;
    elements.previewCodeButton.disabled = state.mode !== "web" || !/<html[\\s>]|<!doctype\\s+html/i.test(code);
  }

  async function highlightWithPrism(element, lang) {
    if (!window.Prism) {
      // Prism not loaded yet, wait and retry
      setTimeout(() => highlightWithPrism(element, lang), 50);
      return;
    }
    
    // Prism expects the <pre> element to have the language class
    element.className = `code-viewer language-${lang}`;
    
    // The <code> element is directly inside the <pre>
    const codeElement = element.querySelector('code');
    if (codeElement && window.Prism) {
      codeElement.className = `language-${lang}`;
      
      // Force load the language via autoloader
      if (window.Prism.plugins && window.Prism.plugins.autoloader) {
        try {
          await window.Prism.plugins.autoloader.loadLanguages([lang]);
        } catch (e) {
          console.warn('Failed to load Prism language:', lang, e);
        }
      }
      
      // Force highlight - try highlightElement first, fallback to manual highlighting
      try {
        window.Prism.highlightElement(codeElement);
      } catch (e) {
        console.warn('highlightElement failed, trying manual highlight:', e);
        // Fallback: use Prism.highlight on the text content
        const highlighted = window.Prism.highlight(elements.codeOutput.textContent, window.Prism.languages[lang], lang);
        elements.codeOutput.innerHTML = highlighted;
      }
    }
  }

  function getLanguageForMode(mode) {
    switch (mode) {
      case "android": return "java";
      case "python": return "python";
      case "web": return "html";
      default: return "plaintext";
    }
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
    const canPreview = Boolean(state.currentCode && state.currentMode === "web" && /<html[\\s>]|<!doctype\\s+html/i.test(state.currentCode));
    elements.previewCodeButton.disabled = !canPreview;
    elements.previewCodeButton.title = canPreview
      ? "Запустити згенерований Web-код в ізольованому preview"
      : "Live Preview доступний для результату в режимі Web / JS";
  }

  function buildPreviewDocument(code) {
    const policy = `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'">`;
    const document = String(code || "");
    const head = /<head(?:\\s[^>]*)?>/i.exec(document);
    if (head) {
      const insertAt = head.index + head[0].length;
      return document.slice(0, insertAt) + policy + document.slice(insertAt);
    }
    const doctype = /^\\s*<!doctype\\s+html[^>]*>/i.exec(document);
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
    if (!state.currentCode || state.currentMode !== "web") return;
    elements.previewStatus.textContent = "Оновлюємо preview…";
    elements.livePreviewFrame.srcdoc = buildPreviewDocument(state.currentCode);
  }

  function closeLivePreview() {
    if (typeof elements.previewDialog.close === "function") {
      elements.previewDialog.close();
    } else {
      elements.previewDialog.removeAttribute("open");
    }
  }

  function copyCurrentCode() {
    if (!state.currentCode) return;
    navigator.clipboard.writeText(state.currentCode).then(() => {
      const originalText = elements.copyCodeLabel.textContent;
      elements.copyCodeLabel.textContent = "Скопійовано!";
      setTimeout(() => elements.copyCodeLabel.textContent = originalText, 2000);
      showToast("Код скопійовано в буфер обміну", "success");
    }).catch(() => showToast("Не вдалося скопіювати", "error"));
  }

  function downloadCurrentCode() {
    if (!state.currentCode) return;
    const blob = new Blob([state.currentCode], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = elements.outputFileName.textContent || "code.txt";
    a.click();
    URL.revokeObjectURL(url);
    showToast("Файл завантажено", "success");
  }

  function setupLivePreview() {
    if (!elements.previewDialog || !elements.livePreviewFrame) return;
    safeAddEventListener(elements.previewCodeButton, "click", openLivePreview);
    safeAddEventListener(elements.closePreviewButton, "click", closeLivePreview);
    safeAddEventListener(elements.refreshPreviewButton, "click", refreshLivePreview);
    safeAddEventListener(elements.previewCopyButton, "click", copyCurrentCode);
    safeAddEventListener(elements.livePreviewFrame, "load", () => {
      if (elements.previewStatus) elements.previewStatus.textContent = "Preview запущено";
    });
    safeAddEventListener(elements.previewDialog, "click", (event) => {
      if (event.target !== elements.previewDialog) return;
      const bounds = elements.previewDialog.getBoundingClientRect();
      const inside = event.clientX >= bounds.left && event.clientX <= bounds.right &&
        event.clientY >= bounds.top && event.clientY <= bounds.bottom;
      if (!inside) closeLivePreview();
    });
  }

  function setupApiDialog() {
    if (!elements.apiDialog) return;

    safeAddEventListener(elements.apiSettingsButton, "click", () => {
      if (state.apiConfig) {
        if (elements.apiProvider) elements.apiProvider.value = state.apiConfig.provider || "custom";
        if (elements.apiBaseUrl) elements.apiBaseUrl.value = state.apiConfig.baseUrl || "";
        if (elements.apiModel) elements.apiModel.value = state.apiConfig.model || "";
        if (elements.apiKey) elements.apiKey.value = state.apiConfig.apiKey || "";
        setDialogStatus("Налаштування відновлено з поточної сесії. API-ключ зберігається лише в sessionStorage.", "success");
      } else {
        if (elements.apiProvider) elements.apiProvider.value = "custom";
        if (elements.apiBaseUrl) elements.apiBaseUrl.value = "";
        if (elements.apiModel) elements.apiModel.value = "";
        if (elements.apiKey) elements.apiKey.value = "";
        setDialogStatus("Без налаштувань workspace використовуватиме вбудований шаблон.");
      }

      if (elements.apiDialog) {
        if (typeof elements.apiDialog.showModal === "function") {
          elements.apiDialog.showModal();
        } else {
          elements.apiDialog.setAttribute("open", "");
        }
        window.setTimeout(() => { if (elements.apiBaseUrl) elements.apiBaseUrl.focus(); }, 50);
      }
    });

    safeAddEventListener(elements.apiCloseButton, "click", () => {
      if (elements.apiDialog) {
        if (typeof elements.apiDialog.close === "function") {
          elements.apiDialog.close();
        } else {
          elements.apiDialog.removeAttribute("open");
        }
      }
    });

    safeAddEventListener(elements.toggleApiKeyButton, "click", () => {
      if (!elements.apiKey || !elements.toggleApiKeyButton) return;
      const willShow = elements.apiKey.type === "password";
      elements.apiKey.type = willShow ? "text" : "password";
      elements.toggleApiKeyButton.textContent = willShow ? "Приховати" : "Показати";
      elements.toggleApiKeyButton.setAttribute("aria-pressed", String(willShow));
    });

    safeAddEventListener(elements.clearApiKeyButton, "click", () => {
      if (elements.apiKey) elements.apiKey.value = "";
      setDialogStatus("API-ключ очищено з форми. Після збереження він не залишиться у sessionStorage.");
    });

    safeAddEventListener(elements.apiSaveButton, "click", saveApiConfig);
    safeAddEventListener(elements.apiTestButton, "click", testApiConfig);
    safeAddEventListener(elements.apiClearButton, "click", () => {
      clearApiConfig();
      closeApiDialog();
      showToast("Відключено вбудований template fallback", "success");
    });

    // Ollama preset button
    if (elements.useOllamaButton) {
      safeAddEventListener(elements.useOllamaButton, "click", () => {
        if (elements.apiProvider) elements.apiProvider.value = "ollama";
        if (elements.apiBaseUrl) elements.apiBaseUrl.value = "http://localhost:11434/v1";
        if (elements.apiModel) elements.apiModel.value = "phi3:latest";
        if (elements.apiKey) elements.apiKey.value = "";
        setDialogStatus("Налаштування для Ollama localhost підготовлено. Натисніть «Перевірити» або «Зберегти».", "success");
      });
    }

    // Local model server preset button
    if (elements.useLocalModelButton) {
      safeAddEventListener(elements.useLocalModelButton, "click", () => {
        if (elements.apiProvider) elements.apiProvider.value = "custom";
        if (elements.apiBaseUrl) elements.apiBaseUrl.value = "http://localhost:8080/v1";
        if (elements.apiModel) elements.apiModel.value = "phi3:latest";
        if (elements.apiKey) elements.apiKey.value = "local";
        setDialogStatus("Налаштування для локального AI-сервера підготовлено. Запустіть server.py та натисніть «Перевірити».", "success");
      });
    }

    // Gemini preset button
    if (elements.useNvidiaNimButton) {
      safeAddEventListener(elements.useNvidiaNimButton, "click", () => {
        if (elements.apiProvider) elements.apiProvider.value = "gemini";
        if (elements.apiBaseUrl) elements.apiBaseUrl.value = "https://ai-architect-proxy.obertasartem87.workers.dev";
        if (elements.apiModel) elements.apiModel.value = "gemini-3.5-flash-lite";
        if (elements.apiKey) elements.apiKey.value = "";
        setDialogStatus("Налаштування для Gemini підготовлено (проксі Cloudflare). Ключ не потрібен.", "success");
      });
    }

    // Auto-fill fields when provider changes
    if (elements.apiProvider) {
      safeAddEventListener(elements.apiProvider, "change", () => {
        const provider = elements.apiProvider.value;
        if (provider === "gemini") {
          if (elements.apiBaseUrl) elements.apiBaseUrl.value = "https://ai-architect-proxy.obertasartem87.workers.dev";
          if (elements.apiModel) elements.apiModel.value = "gemini-3.5-flash-lite";
          setDialogStatus("Провайдер Gemini обрано (проксі Cloudflare). Ключ не потрібен.", "info");
        }
      });
    }

    safeAddEventListener(elements.apiDialog, "click", (event) => {
      if (event.target !== elements.apiDialog) return;
      const bounds = elements.apiDialog.getBoundingClientRect();
      const inside = event.clientX >= bounds.left && event.clientX <= bounds.right &&
        event.clientY >= bounds.top && event.clientY <= bounds.bottom;
      if (!inside) closeApiDialog();
    });
  }

  function openApiDialog() {
    const config = state.localModelConfig || state.apiConfig;
    const isLocal = !!state.localModelConfig;
    
    if (config) {
      elements.apiProvider.value = config.provider || "custom";
      elements.apiBaseUrl.value = config.baseUrl || "";
      elements.apiModel.value = config.model || "";
      elements.apiKey.value = config.apiKey || "";
      if (isLocal) {
        setDialogStatus("Локальна AI модель налаштована. Сервер має працювати на localhost:8080.", "success");
      } else {
        setDialogStatus("Налаштування відновлено з поточної сесії. API-ключ зберігається лише в sessionStorage.", "success");
      }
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

    // Detect if it's a local model server (localhost:8080)
    const isLocalModel = config.baseUrl.includes("localhost:8080") || config.baseUrl.includes("127.0.0.1:8080");
    const isGemini = config.provider === "gemini" || config.baseUrl.includes("generativelanguage.googleapis.com");

    if (isGemini) {
      // Gemini: save API key to localStorage (persists across sessions)
      try {
        localStorage.setItem(STORAGE_KEYS.nvidiaNimKey, config.apiKey);
      } catch (storageError) {
        setDialogStatus("Браузер не дозволив зберегти Gemini ключ в localStorage.", "error");
        return;
      }
      config.provider = "gemini";
      state.apiConfig = config;
      state.localModelConfig = null;
      try {
        sessionStorage.setItem(STORAGE_KEYS.api, JSON.stringify(config));
        sessionStorage.removeItem(STORAGE_KEYS.localModel);
      } catch (storageError) {
        setDialogStatus("Браузер не дозволив зберегти налаштування в sessionStorage.", "error");
        return;
      }
      updateApiIndicator();
      closeApiDialog();
      showToast("Ключ ядра AI Architector збережено в localStorage", "success");
      log(`[Ядро AI Architector] Налаштовано модель «${config.model}» на ${config.baseUrl}.`, "success");
    } else if (isLocalModel) {
      config.provider = "custom";
      config.apiKey = "local";
      state.localModelConfig = config;
      state.apiConfig = null; // Clear API config when using local model
      try {
        sessionStorage.setItem(STORAGE_KEYS.localModel, JSON.stringify(config));
        sessionStorage.removeItem(STORAGE_KEYS.api);
      } catch (storageError) {
        setDialogStatus("Браузер не дозволив зберегти налаштування в sessionStorage.", "error");
        return;
      }
      updateApiIndicator();
      closeApiDialog();
      showToast("Налаштування локальної AI збережено", "success");
      log(`[Local AI] Налаштовано модель «${config.model}» на ${config.baseUrl}.`, "success");
    } else {
      state.apiConfig = config;
      state.localModelConfig = null; // Clear local model config when using API
      try {
        sessionStorage.setItem(STORAGE_KEYS.api, JSON.stringify(config));
        sessionStorage.removeItem(STORAGE_KEYS.localModel);
      } catch (storageError) {
        setDialogStatus("Браузер не дозволив зберегти налаштування в sessionStorage.", "error");
        return;
      }
      updateApiIndicator();
      closeApiDialog();
      showToast("API-налаштування збережено в поточній сесії", "success");
      log(`[API] Налаштовано провайдера «${config.provider}», модель «${config.model}».`, "success");
    }
  }

  function clearApiConfig() {
    state.apiConfig = null;
    state.localModelConfig = null;
    try {
      sessionStorage.removeItem(STORAGE_KEYS.api);
      sessionStorage.removeItem(STORAGE_KEYS.localModel);
    } catch (error) {
      console.warn("Не вдалося очистити конфігурацію:", error);
    }
    elements.apiProvider.value = "custom";
    elements.apiBaseUrl.value = "";
    elements.apiModel.value = "";
    elements.apiKey.value = "";
    updateApiIndicator();
    log("[API] З'єднання вимкнено. Активовано вбудований template fallback.");
  }

  function saveLocalModelConfig() {
    const config = readApiForm();
    const error = validateApiForm(config);
    if (error) {
      setDialogStatus(error, "error");
      showToast(error, "error");
      return;
    }

    // For local model, we force provider to custom and use local key
    config.provider = "custom";
    config.apiKey = "local";

    try {
      normalizeChatEndpoint(config.baseUrl, config.provider);
    } catch (endpointError) {
      setDialogStatus(endpointError.message, "error");
      return;
    }

    state.localModelConfig = config;
    try {
      sessionStorage.setItem(STORAGE_KEYS.localModel, JSON.stringify(config));
    } catch (storageError) {
      setDialogStatus("Браузер не дозволив зберегти налаштування в sessionStorage.", "error");
      return;
    }

    updateApiIndicator();
    closeApiDialog();
    showToast("Налаштування локальної AI збережено", "success");
    log(`[Local AI] Налаштовано модель «${config.model}» на ${config.baseUrl}.`, "success");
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
        setDialogStatus("З'єднання працює. Можна зберегти налаштування.", "success");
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
    const hasApiConfig = state.apiConfig || state.localModelConfig;
    const config = state.localModelConfig || state.apiConfig;
    const isLocal = !!state.localModelConfig;
    const hasApi = Boolean(hasApiConfig && (config.baseUrl || config.proxyUrl) && config.model);
    
    // Check local server status
    const serverStatus = state.localServerStatus || { primary: false, fallback: false, models: [] };
    const serverAvailable = serverStatus.primary || serverStatus.fallback;
    const serverIndicator = serverAvailable ? "🟢" : "🔴";
    const serverText = serverAvailable ? "Підключено" : "Недоступний";
    
    const statusText = elements.workspaceEngineStatus.querySelector("span");
    if (statusText) {
      if (hasApi) {
        statusText.textContent = "Нейромережа активна";
      } else {
        statusText.textContent = "Вбудований режим";
      }
    }
    elements.workspaceEngineStatus.classList.toggle("api-active", hasApi);

    const badgeDot = document.createElement("i");
    let badgeText = "";
    if (hasApi) {
      badgeText = "Нейромережа активна";
    } else {
      badgeText = "Вбудований режим";
    }
    elements.engineBadge.textContent = "";
    elements.engineBadge.appendChild(badgeDot);
    elements.engineBadge.appendChild(document.createTextNode(` ${badgeText}`));
    elements.engineBadge.classList.toggle("api-active", hasApi);
  }

  function normalizeChatEndpoint(baseUrl, provider) {
    let url;
    try {
      url = new URL(baseUrl);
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

  // ===== System Prompts with Few-Shot Examples =====
  
  const ANDROID_SYSTEM_PROMPT = `You are an expert Android developer. Write ONE complete Java file: MainActivity.java.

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
12. Output ONLY the Java code inside one \`\`\`java block. No explanations.`;

  const ANDROID_EXAMPLE_HELPERS = `    private static final int MATCH = LinearLayout.LayoutParams.MATCH_PARENT;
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
} `;

  const ANDROID_TIP_EXAMPLE = `package __PKG__;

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
                tvResult.setText("Чайові: " + fmt(tip) + "\\nРазом: " + fmt(bill + tip));
            } catch (NumberFormatException e) {
                tvResult.setText("Введіть числа в обидва поля");
            }
        }
    }
}`.replace("__HELPERS__", ANDROID_EXAMPLE_HELPERS);

  const ANDROID_COUNTER_EXAMPLE = `package __PKG__;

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
}`.replace("__HELPERS__", ANDROID_EXAMPLE_HELPERS);

  const PYTHON_SYSTEM_PROMPT = `You are an expert Python 3 programmer and a careful problem solver.
The task may be written in any language (Ukrainian, Russian, English...). Reply with code only.

RULES:
1. Output exactly ONE complete, runnable Python 3 program inside a single \`\`\`python block. Nothing else: no explanations, no second code block, no text before or after it.
2. Read ALL input from stdin (input() or sys.stdin) exactly as the task's input format describes. NEVER hardcode values from the examples. NEVER pass a prompt text to input(), write input() with empty parentheses.
3. Print exactly what the task's output format requires with print(): no extra words, labels, blank lines or debug output. If the task has no input, just print the result.
4. Respect the constraints: choose an efficient algorithm (avoid O(n^2) when n can be large; use sys.stdin for fast reading of big input).
5. Handle edge cases: smallest and largest values, empty or single-element input, repeated values, negative numbers, zero.
6. No comments in the code. Standard library only.`;

  const WEB_SYSTEM_PROMPT = `You are a professional front-end engineer. Generate exactly ONE complete, 
self-contained index.html file. Put CSS inside one style tag and JavaScript 
inside one script tag. Do not use external libraries, CDNs, network requests, 
build tools, or placeholder sections. The result must be responsive, visually 
polished, accessible, and have working interactions. Return only one \`\`\`html 
code block with no explanation.

HARD RULES:
- NO external CDN links (no Bootstrap, Tailwind, jQuery, React, Vue, etc.)
- NO external font loads (use system fonts or @font-face with data: URI)
- NO external images (use inline SVG, CSS gradients, or emoji)
- NO placeholder text like "Content goes here" or "Your image here"
- Single file: HTML + CSS + JS only
- Must work offline when saved as .html`;


  async function requestCompletion(prompt, appName, onProgress) {
    const config = state.localModelConfig || state.apiConfig;
    if (!config) throw new Error("API не налаштовано");

    const isLocal = !!state.localModelConfig;
    const headers = { "Content-Type": "application/json" };
    if (config.apiKey) headers.Authorization = `Bearer ${config.apiKey}`;

    // Build system prompt with few-shot examples for Android
    let systemPrompt;
    let userPrompt;
    
    if (state.mode === "android") {
      // Use few-shot prompting with examples for better Android code generation
      const packageName = "com.aiarchitector.app";
      const styledHelpers = ANDROID_EXAMPLE_HELPERS
        .replace(/__TOP__/g, "#2563EB")
        .replace(/__BOTTOM__/g, "#7C3AED")
        .replace(/__ACCENT__/g, "#2563EB")
        .replace(/__ACCENT_DARK__/g, "#1D4ED8")
        .replace(/__ACCENT_SOFT__/g, "#DBEAFE");
      
      const styledTipExample = ANDROID_TIP_EXAMPLE
        .replace(/__PKG__/g, packageName)
        .replace(/__TOP__/g, "#2563EB")
        .replace(/__BOTTOM__/g, "#7C3AED")
        .replace(/__ACCENT__/g, "#2563EB")
        .replace(/__ACCENT_DARK__/g, "#1D4ED8")
        .replace(/__ACCENT_SOFT__/g, "#DBEAFE");
      
      const styledCounterExample = ANDROID_COUNTER_EXAMPLE
        .replace(/__PKG__/g, packageName)
        .replace(/__TOP__/g, "#2563EB")
        .replace(/__BOTTOM__/g, "#7C3AED")
        .replace(/__ACCENT__/g, "#2563EB")
        .replace(/__ACCENT_DARK__/g, "#1D4ED8")
        .replace(/__ACCENT_SOFT__/g, "#DBEAFE");

      systemPrompt = ANDROID_SYSTEM_PROMPT
        .replace(/__PKG__/g, packageName)
        .replace(/__TOP__/g, "#2563EB")
        .replace(/__BOTTOM__/g, "#7C3AED")
        .replace(/__ACCENT__/g, "#2563EB")
        .replace(/__ACCENT_DARK__/g, "#1D4ED8")
        .replace(/__ACCENT_SOFT__/g, "#DBEAFE");

      userPrompt = `Створи Android-застосунок. Назва: ${appName || "придумай доречну назву"}. Опис ідеї: ${prompt}. Всі видимі тексти українською.`;
      
      // Build few-shot messages
      const messages = [
        { role: "system", content: systemPrompt },
        { role: "user", content: "Калькулятор чайових: сума рахунку і відсоток чайових. Назва: TipCalc" },
        { role: "assistant", content: "```java\n" + styledTipExample + "\n```" },
        { role: "user", content: "Лічильник кліків з кнопками плюс, мінус і скидання. Назва: ClickCounter" },
        { role: "assistant", content: "```java\n" + styledCounterExample + "\n```" },
        { role: "user", content: userPrompt }
      ];

      return await sendWithFallback(messages, config, onProgress, isLocal);
    } else if (state.mode === "python") {
      systemPrompt = PYTHON_SYSTEM_PROMPT;
      userPrompt = `Назва проєкту: ${appName || suggestAppName(prompt)}. Завдання: ${prompt}`;
    } else {
      systemPrompt = WEB_SYSTEM_PROMPT;
      userPrompt = `Назва Web-проєкту: ${appName || suggestAppName(prompt)}. Опис ідеї: ${prompt}. Жодних зовнішніх залежностей, CDN або placeholder-ів.`;
    }

    const messages = [
      { role: "system", content: systemPrompt },
      { role: "user", content: userPrompt }
    ];

    return await sendWithFallback(messages, config, onProgress, isLocal);
  }

  async function sendWithFallback(messages, config, onProgress, isLocal) {
    state.requestController = new AbortController();
    let timeoutId = window.setTimeout(() => state.requestController.abort(), 120000);

    const isGemini = config.provider === "gemini";

    // For local model: try primary (8080) then fallback (11500)
    // For Gemini: use Cloudflare Worker proxy (no API key in code)
    // For other providers: direct call to OpenAI-compatible endpoint
    const endpoints = isLocal
      ? [
          { url: "http://localhost:8080/v1/chat/completions", label: "Primary (8080)" },
          { url: "http://localhost:11500/v1/chat/completions", label: "Fallback (11500)" }
        ]
      : isGemini
        ? [
            {
              url: `${config.proxyUrl || window.AI_AUTHOR_CONFIG?.proxyUrl}?model=${encodeURIComponent(config.model)}`,
              label: "Gemini через Cloudflare проксі"
            }
          ]
        : [{ url: normalizeChatEndpoint(config.baseUrl, config.provider || "custom"), label: config.provider || "API" }];

    // Build headers inside the function — Gemini via Cloudflare proxy uses no Authorization header
    const headers = { "Content-Type": "application/json" };

    let lastError = null;

    try {
      for (const endpoint of endpoints) {
        try {
          log(`[AI] Trying ${endpoint.label}...`, "info");

          // Build a single combined prompt from all messages for Gemini proxy
          const fullPrompt = messages.map(m => `${m.role === "system" ? "System: " : ""}${m.content}`).join("\n\n");
          const geminiBody = {
            contents: [{
              role: "user",
              parts: [{ text: fullPrompt }]
            }]
          };
          log(`[DEBUG] Fetch URL: ${endpoint.url}`, "info");
          const response = await fetch(endpoint.url, {
            method: "POST",
            headers,
            body: JSON.stringify(geminiBody),
            signal: state.requestController.signal,
            mode: "cors"
          });

        onProgress(52);

        if (!response.ok) {
          const responseText = await response.text().catch(() => "");
          throw new Error(`HTTP ${response.status} at ${endpoint.url}${responseText ? ": " + responseText.slice(0, 300) : ""}`);
        }

        const data = await response.json();
        onProgress(72);
        // Extract text from Gemini native response format
        const content = data.candidates?.[0]?.content?.parts?.[0]?.text || "";
        if (!content) throw new Error("Gemini повернув порожню відповідь");
        log(`[AI] Success via ${endpoint.label}`, "success");
        return content;
      } catch (error) {
        lastError = error;
        log(`[AI] ${endpoint.label} failed: ${error.message}`, "error");
        if (error.name === "AbortError") {
          throw new Error("перевищено час очікування 120 секунд");
        }
        // Continue to next endpoint
      }
    }

    // All endpoints failed
    throw lastError || new Error("Всі ендпоінти недоступні");
  } finally {
    window.clearTimeout(timeoutId);
  }
  }

  function extractCode(rawCode, mode) {
    let raw = String(rawCode || "").trim();
    if (!raw) return "";

    // Видаляємо теги <think>...</think> (NVIDIA Nemotron може додавати роздуни)
    raw = raw.replace(/<think[\s\S]*?<\/think>/gi, "").trim();
    if (!raw) return "";

    const fencePattern = /```[\s\S]*?```/gi;
    let match;
    const blocks = [];
    while ((match = fencePattern.exec(raw)) !== null) {
      const fullMatch = match[0];
      // Extract content between opening and closing fence
      const block = fullMatch.replace(/^```[^\n]*\n/, "").replace(/\n```$/, "").trim();
      if (block) blocks.push(block);
    }

    if (blocks.length) {
      const preferred = blocks.find((block) => {
        if (mode === "android") return /package\\s+[\\w.]+;|class\\s+MainActivity/i.test(block);
        if (mode === "web") return /<!doctype\\s+html|<html[\\s>]/i.test(block);
        return /(^|\n)\\s*(from\\s+\\S+\\s+import|import\\s+\\S+|def\\s+|class\\s+)/i.test(block);
      });
      return preferred || blocks[0];
    }

    if (mode === "android") {
      const packageIndex = raw.search(/package\\s+[\\w.]+;/i);
      if (packageIndex >= 0) {
        return raw.slice(packageIndex).trim();
      }
    } else if (mode === "web") {
      const htmlIndex = raw.search(/<!doctype\\s+html|<html[\\s>]/i);
      if (htmlIndex >= 0) {
        return raw.slice(htmlIndex).trim();
      }
    } else {
      const codeIndex = raw.search(/(^|\n)\\s*(from\\s+\\S+\\s+import|import\\s+\\S+|def\\s+|class\\s+)/i);
      if (codeIndex > 0) {
        return raw.slice(codeIndex).replace(/^\n/, "").trim();
      }
    }

    return raw;
  }

  function isPlausibleCode(code, mode) {
    if (!code || code.length < 30) return false;
    // Reject if it looks like an error message
    if (/^\s*\{"error":/i.test(code)) return false;

    if (mode === "android") {
      return /class\s+\w+/.test(code) || /Activity/.test(code) || /void\s+\w+\s*\(/.test(code) || /import\s+/i.test(code);
    }
    if (mode === "web") {
      return /<html/i.test(code) || /<div/i.test(code) || /<script/i.test(code) || /<style/i.test(code) || /<!DOCTYPE/i.test(code);
    }
    // Python
    return /def\s+\w+/.test(code) || /import\s+/i.test(code) || /\bprint\s*\(/.test(code) || /for\s+\w+\s+in/.test(code) || /while\s+/.test(code) || /class\s+\w+/.test(code) || /\w+\s*=.+/.test(code);
  }

  function buildFallbackForMode(mode, prompt, appName) {
    if (mode === "android") return buildJavaFallback(prompt, appName);
    if (mode === "web") return buildWebFallback(prompt, appName);
    return buildPythonFallback(prompt, appName);
  }

  // ===== CSS/JS Generators for Web Fallback =====

  function getLandingCSS() { return `
:root{--bg:#0a0f1a;--fg:#f1f5f9;--muted:#94a3b8;--accent:#3b82f6;--accent-2:#22d3ee;--card:#111827;--border:#1f2937;--radius:12px;--shadow:0 10px 40px rgba(0,0,0,.4);--success:#22c55e;--warning:#f59e0b;--danger:#ef4444;--info:#3b82f6}@{media(prefers-color-scheme:light)}{:root{--bg:#f8fafc;--fg:#0f172a;--muted:#64748b;--card:#ffffff;--border:#e2e8f0}}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--fg);line-height:1.6}.container{width:min(92%,1200px);margin:0 auto}.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:14px 28px;border:0;border-radius:var(--radius);font-weight:700;font-size:1rem;cursor:pointer;transition:.2s}.btn-primary{background:linear-gradient(135deg,var(--accent),var(--accent-2));color:#051222}.btn-primary:hover{filter:brightness(1.1)}.btn-secondary{background:transparent;color:var(--fg);border:2px solid var(--border)}.btn-secondary:hover{border-color:var(--accent)}.btn-outline{background:transparent;color:var(--accent);border:2px solid var(--accent)}.btn-outline:hover{background:var(--accent);color:#051222}.btn-ghost{background:transparent;color:var(--muted);border:none}.btn-ghost:hover{color:var(--fg)}.btn-lg{padding:16px 36px;font-size:1.1rem}.btn-block{width:100%}.header{position:sticky;top:0;z-index:100;background:rgba(10,15,26,.9);backdrop-filter:blur(20px);border-bottom:1px solid var(--border)}@media(prefers-color-scheme:light){.header{background:rgba(248,250,252,.9)}}.nav{display:flex;align-items:center;justify-content:space-between;height:72px}.logo{font-weight:800;font-size:1.25rem;color:var(--fg);text-decoration:none}.nav-links{display:flex;gap:32px;list-style:none;margin:0;padding:0}.nav-links a{color:var(--muted);text-decoration:none;font-weight:500;transition:.2s}.nav-links a:hover{color:var(--accent)}.hero{padding:100px 0;overflow:hidden}.hero-grid{display:grid;grid-template-columns:1fr 1fr;gap:60px;align-items:center}.badge{display:inline-block;padding:6px 14px;background:rgba(59,130,246,.15);border:1px solid rgba(59,130,246,.3);border-radius:999px;font-size:.8rem;font-weight:700;color:var(--accent);margin-bottom:24px}.hero h1{font-size:clamp(2.5rem,5vw,4rem);line-height:1.05;margin:0 0 24px;letter-spacing:-0.02em}.highlight{background:linear-gradient(135deg,var(--accent),var(--accent-2));-webkit-background-clip:text;background-clip:text;color:transparent}.hero-desc{font-size:1.25rem;color:var(--muted);max-width:540px;margin:0 0 36px}.hero-actions{display:flex;gap:16px;flex-wrap:wrap;margin-bottom:32px}.hero-trust{color:var(--muted);font-size:.9rem}.logos{margin-top:8px;font-size:1.5rem;opacity:.5}.section-header{text-align:center;margin-bottom:60px}.section-header h2{font-size:clamp(2rem,4vw,3rem);margin:0 0 12px}.section-header p{color:var(--muted);font-size:1.1rem;margin:0}.

/* Stats */
.stats-preview{display:grid;grid-template-columns:repeat(2,1fr);gap:16px}.stats-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:20px}.stat-card{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:24px;text-align:center;transition:.3s}.stat-card:hover{transform:translateY(-4px);border-color:var(--accent);box-shadow:var(--shadow)}.stat-card.good{border-left:4px solid var(--success)}.stat-card.warning{border-left:4px solid var(--warning)}.stat-card.danger{border-left:4px solid var(--danger)}.stat-value{font-size:2.5rem;font-weight:800;color:var(--fg);line-height:1.2}.stat-unit{font-size:1rem;font-weight:400;color:var(--muted)}.stat-label{font-size:.9rem;color:var(--muted);margin-top:8px}.stat-desc{font-size:.8rem;color:var(--muted);margin-top:4px}.

/* Locations */
.locations-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px}.location-card{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:20px;transition:.3s}.location-card:hover{transform:translateY(-4px);border-color:var(--accent);box-shadow:var(--shadow)}.location-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}.location-type{font-size:.75rem;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);background:var(--bg);padding:4px 10px;border-radius:999px}.location-status{width:10px;height:10px;border-radius:50%}.location-status.status-good{background:var(--success);box-shadow:0 0 8px var(--success)}.location-status.status-warning{background:var(--warning);box-shadow:0 0 8px var(--warning)}.location-status.status-danger{background:var(--danger);box-shadow:0 0 8px var(--danger)}.location-name{margin:0 0 8px;font-size:1.1rem}.location-rating{color:var(--accent);font-size:.9rem;margin-bottom:12px}.location-params{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:12px}.param{display:flex;flex-direction:column;gap:2px}.param-name{font-size:.7rem;color:var(--muted);text-transform:uppercase}.param-value{font-size:.9rem;font-weight:600;color:var(--fg)}.location-desc{margin:0;font-size:.85rem;color:var(--muted)}.

/* Actions */
.actions-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}.action-btn{display:flex;align-items:center;gap:12px;padding:20px;background:var(--card);border:1px solid var(--border);border-radius:var(--radius);cursor:pointer;transition:.3s;text-align:left}.action-btn:hover{transform:translateY(-4px);border-color:var(--btn-color,var(--accent));box-shadow:0 12px 30px rgba(0,0,0,.3)}.action-icon{font-size:1.5rem}.action-label{font-weight:600;font-size:1rem}.

/* Forms */
.contact-form{max-width:600px;margin:0 auto;display:flex;flex-direction:column;gap:20px}.form-group{display:flex;flex-direction:column;gap:8px}.form-group label{font-size:.9rem;font-weight:500;color:var(--fg)}.form-group input,.form-group select,.form-group textarea{padding:14px 16px;border:1px solid var(--border);background:var(--bg);color:var(--fg);border-radius:10px;font-size:1rem;font-family:inherit;transition:.2s}.form-group input:focus,.form-group select:focus,.form-group textarea:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px rgba(59,130,246,.15)}.form-group input[aria-invalid="true"],.form-group select[aria-invalid="true"],.form-group textarea[aria-invalid="true"]{border-color:var(--danger)}.form-status{margin-top:16px;padding:16px;border-radius:10px;text-align:center;min-height:24px}.form-status.success{background:rgba(34,197,94,.15);border:1px solid var(--success);color:var(--success)}.form-status.error{background:rgba(239,68,68,.15);border:1px solid var(--danger);color:var(--danger)}.

/* Footer */
.footer{padding:60px 0 32px;border-top:1px solid var(--border)}.footer-grid{display:grid;grid-template-columns:2fr repeat(3,1fr);gap:40px;margin-bottom:40px}.footer h4{margin:0 0 16px;font-size:1rem}.footer nav{display:flex;flex-direction:column;gap:10px}.footer a{color:var(--muted);text-decoration:none;transition:.2s}.footer a:hover{color:var(--accent)}.footer-bottom{text-align:center;color:var(--muted);font-size:.9rem;padding-top:24px;border-top:1px solid var(--border)}@media(max-width:900px){.hero-grid,.stats-preview,.footer-grid{grid-template-columns:1fr}.nav-links{display:none}.hero{padding:60px 0}.section-header{margin-bottom:40px}}`; }

  function getLandingJS() { return `
(() => {
  // Smooth scroll for anchor links
  document.querySelectorAll('a[href^="#"]').forEach(a => {
    a.addEventListener('click', e => {
      const id = a.getAttribute('href');
      if (id.length > 1) {
        e.preventDefault();
        document.querySelector(id)?.scrollIntoView({behavior:'smooth'});
      }
    });
  });

  // Action buttons
  document.querySelectorAll('.action-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const action = btn.dataset.action;
      const label = btn.querySelector('.action-label')?.textContent || action;
      alert('Дія: ' + label + ' (реалізується при підключенні бекенду)');
      console.log('Action triggered:', action);
    });
  });

  // Contact form
  const contactForm = document.getElementById('contact-form');
  const formStatus = document.getElementById('form-status');
  if (contactForm) {
    contactForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const data = Object.fromEntries(new FormData(contactForm).entries());
      formStatus.className = 'form-status success';
      formStatus.innerHTML = '✓ Повідомлення надіслано! Дякуємо за звернення. Ми зв\'яжемось з вами найближчим часом.';
      console.log('Form submitted:', data);
      contactForm.reset();
    });
  }

  // Location cards - click to expand
  document.querySelectorAll('.location-card').forEach(card => {
    card.style.cursor = 'pointer';
    card.addEventListener('click', () => {
      const name = card.querySelector('.location-name')?.textContent;
      const params = card.querySelector('.location-params');
      if (params) {
        const isHidden = params.style.display === 'none';
        params.style.display = isHidden ? 'flex' : 'none';
      }
    });
  });

  // Intersection Observer for animations
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = 1;
        entry.target.style.transform = 'translateY(0)';
      }
    });
  }, {threshold: 0.1, rootMargin: '0px 0px -50px 0px'});

  document.querySelectorAll('.stat-card, .location-card, .action-btn').forEach(el => {
    el.style.opacity = 0;
    el.style.transform = 'translateY(20px)';
    el.style.transition = 'opacity .6s ease, transform .6s ease';
    observer.observe(el);
  });

  // Hero stats preview animation
  const heroStats = document.querySelector('.stats-preview');
  if (heroStats) {
    const heroObserver = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.querySelectorAll('.stat-card').forEach((card, i) => {
            card.style.opacity = 0;
            card.style.transform = 'translateY(20px)';
            card.style.transition = 'opacity .5s ease, transform .5s ease';
            card.style.transitionDelay = (i * 100) + 'ms';
            requestAnimationFrame(() => {
              card.style.opacity = 1;
              card.style.transform = 'translateY(0)';
            });
          });
          heroObserver.unobserve(entry.target);
        }
      });
    }, {threshold: 0.3});
    heroObserver.observe(heroStats);
  }
})();`; }

  function getCalculatorCSS() { return `
:root{--bg:#0f172a;--fg:#f8fafc;--muted:#94a3b8;--accent:#22d3ee;--accent-2:#3b82f6;--card:#1e293b;--border:#334155;--radius:14px;--shadow:0 20px 50px rgba(0,0,0,.5)}*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--fg);min-height:100vh}.app-container{max-width:640px;margin:0 auto;padding:24px 16px 80px}.app-header{text-align:center;margin-bottom:32px}.app-header h1{font-size:clamp(2rem,5vw,3rem);margin:0 0 8px;background:linear-gradient(135deg,var(--accent),var(--accent-2));-webkit-background-clip:text;background-clip:text;color:transparent}.subtitle{color:var(--muted);margin:0}.app-main{display:flex;flex-direction:column;gap:28px}.calc-section{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:24px}.calc-section h2{margin:0 0 20px;font-size:1.2rem;color:var(--fg)}.calc-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}.input-group{display:flex;flex-direction:column;gap:6px}.input-group label{font-size:.85rem;color:var(--muted);font-weight:500}.input-group input,.input-group select{padding:14px 16px;border:1px solid var(--border);background:var(--bg);color:var(--fg);border-radius:10px;font-size:1rem;outline:none;transition:.2s}.input-group input:focus,.input-group select:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(34,211,238,.15)}.calc-actions{display:flex;gap:12px;flex-wrap:wrap;margin-top:16px}.result-display{margin-top:20px;padding:20px;background:var(--bg);border-radius:10px;border:1px solid var(--border)}.result-label{display:block;font-size:.85rem;color:var(--muted);margin-bottom:8px}.result-value{font-size:2.5rem;font-weight:700;color:var(--accent)}.result-details{font-family:monospace;font-size:.9rem;white-space:pre-wrap;color:var(--muted)}.app-footer{text-align:center;margin-top:40px;color:var(--muted);font-size:.9rem}@media(max-width:500px){.calc-grid{grid-template-columns:1fr}.calc-actions{flex-direction:column}.calc-actions button{width:100%}}`; }

  function getCalculatorJS() { return `
(() => {
  const n1 = document.getElementById('num1');
  const n2 = document.getElementById('num2');
  const op = document.getElementById('operator');
  const calcBtn = document.getElementById('calc-btn');
  const resultEl = document.getElementById('result-value');
  const baseAmt = document.getElementById('base-amount');
  const pct = document.getElementById('percent');
  const addPct = document.getElementById('add-percent');
  const subPct = document.getElementById('sub-percent');
  const calcTotal = document.getElementById('calc-total');
  const pctResult = document.getElementById('percent-details');
  const loanAmt = document.getElementById('loan-amount');
  const loanRate = document.getElementById('loan-rate');
  const loanTerm = document.getElementById('loan-term');
  const loanBtn = document.getElementById('loan-btn');
  const loanResult = document.getElementById('loan-result');

  function calc(a,b,operator){switch(operator){case'+':return a+b;case'-':return a-b;case'*':return a*b;case'/':return b!==0?a/b:'Помилка: ділення на 0';case'%':return a*b/100;}}
  calcBtn?.addEventListener('click',()=>{const a=parseFloat(n1.value),b=parseFloat(n2.value);if(isNaN(a)||isNaN(b)){resultEl.textContent='Введіть числа';return}resultEl.textContent=calc(a,b,op.value);});

  function showPct(details){pctResult.textContent=details;}
  addPct?.addEventListener('click',()=>{const a=parseFloat(baseAmt.value),p=parseFloat(pct.value);if(isNaN(a)||isNaN(p))return;const extra=a*p/100,total=a+extra;showPct(\`База: \${a.toLocaleString()}\\n%\${p}: \${extra.toLocaleString()}\\n\u0420\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442: \${total.toLocaleString()}\`);});
  subPct?.addEventListener('click',()=>{const a=parseFloat(baseAmt.value),p=parseFloat(pct.value);if(isNaN(a)||isNaN(p))return;const extra=a*p/100,total=a-extra;showPct(\`База: \${a.toLocaleString()}\\n-%\${p}: \${extra.toLocaleString()}\\n\u0420\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442: \${total.toLocaleString()}\`);});
  calcTotal?.addEventListener('click',()=>{const a=parseFloat(baseAmt.value),p=parseFloat(pct.value);if(isNaN(a)||isNaN(p))return;const extra=a*p/100;showPct(\`Базова сума: \${a.toLocaleString()}\\nВiдсоток (\${p}%): \${extra.toLocaleString()}\\n+\u0414\u043e\u0434\u0430\u0442\u0438: \${(a+extra).toLocaleString()}\\n-\u0412\u0456\u0434\u043d\u044f\u0442\u0438: \${(a-extra).toLocaleString()}\`);});

  loanBtn?.addEventListener('click',()=>{const P=parseFloat(loanAmt.value),r=parseFloat(loanRate.value)/100/12,n=parseInt(loanTerm.value);if(isNaN(P)||isNaN(r)||isNaN(n))return;const monthly=r>0?P*r*Math.pow(1+r,n)/(Math.pow(1+r,n)-1):P/n;const total=monthly*n;loanResult.innerHTML=\`<div class="result-label">Місячний платіж:</div><strong class="result-value" style="font-size:2rem">\${monthly.toFixed(2).replace(/\\B(?=(\\d{3})+(?!\\d))/g,' ')} \u20b4</strong><div style="margin-top:16px;color:var(--muted)"><div>Загальна сума: \${total.toFixed(2).replace(/\\B(?=(\\d{3})+(?!\\d))/g,' ')} \u20b4</div><div>Переплата: \${(total-P).toFixed(2).replace(/\\B(?=(\\d{3})+(?!\\d))/g,' ')} \u20b4</div><div>Перший внесок (20%): \${(P*0.2).toFixed(2).replace(/\\B(?=(\\d{3})+(?!\\d))/g,' ')} \u20b4</div></div>\`;});

  n1?.addEventListener('keydown',e=>{if(e.key==='Enter')calcBtn.click()});
  n2?.addEventListener('keydown',e=>{if(e.key==='Enter')calcBtn.click()});
})();`; }

  function getTodoCSS() { return `
:root{--bg:#0f172a;--fg:#f8fafc;--muted:#94a3b8;--accent:#22d3ee;--accent-2:#3b82f6;--card:#1e293b;--border:#334155;--radius:14px;--success:#22c55e;--warning:#f59e0b;--danger:#ef4444}*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--fg);min-height:100vh}.app-container{max-width:560px;margin:0 auto;padding:24px 16px 80px}.app-header{text-align:center;margin-bottom:28px}.app-header h1{font-size:clamp(2rem,5vw,3rem);margin:0 0 8px}.subtitle{color:var(--muted);margin:0}.todo-form{display:flex;gap:12px;margin-bottom:20px;flex-wrap:wrap}.todo-form input{flex:1;min-width:200px;padding:14px 16px;border:1px solid var(--border);background:var(--card);color:var(--fg);border-radius:10px;font-size:1rem}.todo-form select{padding:14px 16px;border:1px solid var(--border);background:var(--card);color:var(--fg);border-radius:10px;font-size:1rem}.todo-filters{display:flex;gap:8px;align-items:center;margin-bottom:16px;flex-wrap:wrap}.filter-btn{padding:8px 16px;border:1px solid var(--border);background:var(--card);color:var(--fg);border-radius:999px;font-size:.9rem;cursor:pointer;transition:.2s}.filter-btn.active,.filter-btn:hover{border-color:var(--accent);color:var(--accent)}.todo-count{margin-left:auto;color:var(--muted);font-size:.9rem}.todo-list{list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:8px}.todo-item{display:flex;align-items:center;gap:12px;padding:14px 16px;background:var(--card);border:1px solid var(--border);border-radius:10px;transition:.2s}.todo-item:hover{border-color:var(--accent)}.todo-item.completed .todo-text{text-decoration:line-through;color:var(--muted)}.todo-checkbox{width:22px;height:22px;border:2px solid var(--border);border-radius:6px;appearance:none;cursor:pointer;display:flex;align-items:center;justify-content:center;transition:.2s;flex-shrink:0}.todo-checkbox:checked{background:var(--accent);border-color:var(--accent);color:#051222}.todo-checkbox:checked::before{content:'✓';font-size:.8rem;font-weight:700}.todo-text{flex:1;font-size:1rem;word-break:break-word}.todo-priority{font-size:.7rem;padding:2px 8px;border-radius:999px;text-transform:uppercase}.priority-high{background:rgba(239,68,68,.2);color:var(--danger);border:1px solid var(--danger)}.priority-medium{background:rgba(245,158,11,.2);color:var(--warning);border:1px solid var(--warning)}.priority-low{background:rgba(34,197,94,.2);color:var(--success);border:1px solid var(--success)}.todo-delete{padding:8px;background:transparent;border:none;color:var(--muted);cursor:pointer;border-radius:6px;transition:.2s}.todo-delete:hover{background:rgba(239,68,68,.1);color:var(--danger)}.todo-actions{display:flex;gap:12px;margin-top:20px;padding-top:20px;border-top:1px solid var(--border)}.app-footer{text-align:center;margin-top:40px;color:var(--muted);font-size:.9rem}@media(max-width:480px){.todo-form{flex-direction:column}.todo-form button{width:100%}.todo-actions{flex-direction:column}.todo-actions button{width:100%}}`; }

  function getTodoJS() { return `
(() => {
  const STORAGE_KEY = 'aiarch_todos';
  const form = document.getElementById('todo-form');
  const input = document.getElementById('todo-input');
  const priority = document.getElementById('todo-priority');
  const list = document.getElementById('todo-list');
  const countEl = document.getElementById('todo-count');
  const filterBtns = document.querySelectorAll('.filter-btn');
  const clearBtn = document.getElementById('clear-completed');
  const selectAllBtn = document.getElementById('select-all');
  let todos = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
  let currentFilter = 'all';

  function save(){localStorage.setItem(STORAGE_KEY, JSON.stringify(todos));}
  function render(){list.innerHTML='';let filtered=todos;if(currentFilter==='active')filtered=todos.filter(t=>!t.done);else if(currentFilter==='completed')filtered=todos.filter(t=>t.done);filtered.forEach((todo,i)=>{const li=document.createElement('li');li.className='todo-item'+(todo.done?' completed':'');li.innerHTML=\`<input type="checkbox" class="todo-checkbox" \${todo.done?'checked':''} data-id="\${todo.id}"><span class="todo-text">\${escapeHtml(todo.text)}</span><span class="todo-priority priority-\${todo.priority}">\${todo.priority==='high'?'Високий':todo.priority==='medium'?'Середній':'Низький'}</span><button class="todo-delete" data-id="\${todo.id}" aria-label="Видалити">🗑️</button>\`;list.appendChild(li);});updateCount();}
  function updateCount(){const active=todos.filter(t=>!t.done).length;countEl.textContent=\`\${active} задач\` + (todos.length!==active?\` (\${todos.length-active} виконано)\`:'');}
  function escapeHtml(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');}

  form?.addEventListener('submit',e=>{e.preventDefault();const text=input.value.trim();if(!text)return;todos.unshift({id:Date.now()+Math.random(),text,done:false,priority:priority.value});save();input.value='';render();});
  list?.addEventListener('click',e=>{const id=Number(e.target.dataset.id);if(e.target.classList.contains('todo-checkbox')){todos=todos.map(t=>t.id===id?{...t,done:e.target.checked}:t);save();render();}else if(e.target.classList.contains('todo-delete')){todos=todos.filter(t=>t.id!==id);save();render();}});
  filterBtns.forEach(btn=>{btn.addEventListener('click',()=>{filterBtns.forEach(b=>b.classList.remove('active'));btn.classList.add('active');currentFilter=btn.dataset.filter;render();});});
  clearBtn?.addEventListener('click',()=>{if(!confirm('Видалити всі виконані задачі?'))return;todos=todos.filter(t=>!t.done);save();render();});
  selectAllBtn?.addEventListener('click',()=>{const allDone=todos.every(t=>t.done);todos=todos.map(t=>({...t,done:!allDone}));save();render();});
  render();
})();`; }

  function getDashboardCSS() { return `
:root{--bg:#0b1020;--fg:#f1f5f9;--muted:#94a3b8;--accent:#22d3ee;--accent-2:#3b82f6;--card:#111827;--border:#1f2937;--radius:12px;--success:#22c55e;--danger:#ef4444;--warning:#f59e0b}*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--fg);min-height:100vh}.dashboard{display:grid;grid-template-columns:260px 1fr;min-height:100vh}.sidebar{background:var(--card);border-right:1px solid var(--border);padding:24px 0;display:flex;flex-direction:column}.sidebar-header{padding:0 24px 24px;border-bottom:1px solid var(--border)}.sidebar-header h2{margin:0;font-size:1.25rem;background:linear-gradient(135deg,var(--accent),var(--accent-2));-webkit-background-clip:text;background-clip:text;color:transparent}.sidebar-nav{flex:1;padding:16px 12px;display:flex;flex-direction:column;gap:4px}.nav-item{display:flex;align-items:center;gap:12px;padding:12px 16px;border-radius:8px;color:var(--muted);text-decoration:none;transition:.2s;font-weight:500}.nav-item:hover,.nav-item.active{background:rgba(34,211,238,.1);color:var(--accent);border-left:3px solid var(--accent)}.sidebar-footer{padding:16px 24px;border-top:1px solid var(--border);color:var(--muted);font-size:.8rem;text-align:center}.main-content{padding:32px;overflow:auto}.top-bar{display:flex;justify-content:space-between;align-items:center;margin-bottom:32px;flex-wrap:wrap;gap:16px}.top-bar h1{margin:0;font-size:1.75rem}.metrics-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;margin-bottom:32px}.metric-card{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:24px}.metric-card header{display:flex;align-items:center;gap:10px;margin-bottom:12px}.metric-icon{font-size:1.5rem}.metric-name{color:var(--muted);font-size:.9rem;font-weight:500}.metric-value{font-size:2rem;font-weight:700;margin-bottom:8px}.metric-change{font-size:.85rem;font-weight:600}.metric-change.positive{color:var(--success)}.metric-change.negative{color:var(--danger)}.charts-section{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:32px}.chart-card{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:24px}.chart-card h3{margin:0 0 16px;font-size:1.1rem}.chart-card canvas{width:100%;height:200px}.table-section{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);overflow:hidden}.table-section h3{padding:20px 24px;margin:0;border-bottom:1px solid var(--border)}.table-wrapper{overflow-x:auto}table{width:100%;border-collapse:collapse}th,td{padding:14px 20px;text-align:left;border-bottom:1px solid var(--border)}th{color:var(--muted);font-weight:600;font-size:.85rem;text-transform:uppercase;letter-spacing:.05em}tbody tr:last-child td{border-bottom:none}tbody tr:hover{background:rgba(255,255,255,.02)}.status{display:inline-block;padding:4px 10px;border-radius:999px;font-size:.75rem;font-weight:600}.status-new{background:rgba(59,130,246,.2);color:var(--accent-2)}.status-processing{background:rgba(245,158,11,.2);color:var(--warning)}.status-delivered{background:rgba(34,197,94,.2);color:var(--success)}.status-cancelled{background:rgba(239,68,68,.2);color:var(--danger)}@media(max-width:1000px){.dashboard{grid-template-columns:1fr}.sidebar{position:fixed;left:-280px;top:0;bottom:0;z-index:50;width:260px;transition:left .3s}.sidebar.open{left:0}.metrics-grid{grid-template-columns:repeat(2,1fr)}.charts-section{grid-template-columns:1fr}}@media(max-width:600px){.metrics-grid{grid-template-columns:1fr}.top-bar{flex-direction:column;align-items:flex-start}}`; }

  function getDashboardJS() { return `
(() => {
  const orders = [
    {id:'#ORD-2024-001',client:'Олена Коваленко',amount:'12,450 ₴',status:'delivered',date:'2024-01-15'},
    {id:'#ORD-2024-002',client:'Максим Петренко',amount:'8,990 ₴',status:'processing',date:'2024-01-14'},
    {id:'#ORD-2024-003',client:'Анна Сидоренко',amount:'23,100 ₴',status:'new',date:'2024-01-13'},
    {id:'#ORD-2024-004',client:'Дмитро Бондар',amount:'5,600 ₴',status:'delivered',date:'2024-01-12'},
    {id:'#ORD-2024-005',client:'Катерина Мельник',amount:'18,750 ₴',status:'cancelled',date:'2024-01-11'}
  ];
  const tbody = document.querySelector('#orders-table tbody');
  tbody.innerHTML = orders.map(o => \`<tr><td>\${o.id}</td><td>\${o.client}</td><td>\${o.amount}</td><td><span class="status status-\${o.status}">\${o.status==='new'?'Нове':o.status==='processing'?'В обробці':o.status==='delivered'?'Доставлено':'Скасовано'}</span></td><td>\${o.date}</td></tr>\`).join('');
  const trafficCtx = document.getElementById('traffic-chart')?.getContext('2d');
  if(trafficCtx){new Chart(trafficCtx,{type:'line',data:{labels:['Пн','Вт','Ср','Чт','Пт','Сб','Нд'],datasets:[{label:'Візити',data:[1200,1900,3000,5000,2300,3400,2800],borderColor:'#22d3ee',backgroundColor:'rgba(34,211,238,.1)',fill:true,tension:.4}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,grid:{color:'rgba(255,255,255,.05)'}},x:{grid:{display:false}}}});}}
  const salesCtx = document.getElementById('sales-chart')?.getContext('2d');
  if(salesCtx){new Chart(salesCtx,{type:'doughnut',data:{labels:['Електроніка','Одяг','Дім','Спорт','Інше'],datasets:[{data:[45,25,15,10,5],backgroundColor:['#22d3ee','#3b82f6','#22c55e','#f59e0b','#ef4444'],borderWidth:0}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:'bottom',labels:{color:'#94a3b8',padding:20}}}});}}
  document.getElementById('export-btn')?.addEventListener('click',()=>{alert('Експорт CSV реалізується на бекенді');});
})();`; }

  function getFormCSS() { return `
:root{--bg:#0f172a;--fg:#f8fafc;--muted:#94a3b8;--accent:#22d3ee;--accent-2:#3b82f6;--card:#1e293b;--border:#334155;--radius:12px;--success:#22c55e;--error:#ef4444}*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--fg);min-height:100vh;display:flex;align-items:center;justify-content:center;padding:40px 16px}.form-container{width:100%;max-width:640px}.form-card{background:var(--card);border:1px solid var(--border);border-radius:20px;padding:40px;box-shadow:0 25px 50px rgba(0,0,0,.5)}.form-header{text-align:center;margin-bottom:32px}.form-header h1{margin:0 0 12px;font-size:clamp(1.75rem,4vw,2.5rem)}.form-header p{margin:0;color:var(--muted)}.form{display:flex;flex-direction:column;gap:20px}.form-row{display:grid;grid-template-columns:1fr 1fr;gap:20px}.form-group{display:flex;flex-direction:column;gap:8px}.form-group label{font-size:.9rem;font-weight:500;color:var(--fg)}.form-group input,.form-group select,.form-group textarea{padding:14px 16px;border:1px solid var(--border);background:var(--bg);color:var(--fg);border-radius:10px;font-size:1rem;font-family:inherit;transition:.2s}.form-group input:focus,.form-group select:focus,.form-group textarea:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px rgba(34,211,238,.15)}.form-group input[aria-invalid="true"],.form-group select[aria-invalid="true"],.form-group textarea[aria-invalid="true"]{border-color:var(--error)}.checkbox-group{flex-direction:row;align-items:flex-start;gap:10px}.checkbox-group input{width:20px;height:20px;accent-color:var(--accent);margin-top:2px}.checkbox-group label{font-size:.9rem;color:var(--muted);line-height:1.5}.checkbox-group a{color:var(--accent);text-decoration:none}.checkbox-group a:hover{text-decoration:underline}.btn-block{width:100%;margin-top:8px}.form-status{margin-top:16px;padding:16px;border-radius:10px;text-align:center;min-height:24px}.form-status.success{background:rgba(34,197,94,.15);border:1px solid var(--success);color:var(--success)}.form-status.error{background:rgba(239,68,68,.15);border:1px solid var(--error);color:var(--error)}.form-benefits{display:flex;justify-content:center;gap:24px;margin-top:24px;padding-top:24px;border-top:1px solid var(--border)}.benefit{display:flex;align-items:center;gap:8px;color:var(--muted);font-size:.9rem}.benefit span{font-size:1.2rem}@media(max-width:600px){.form-row{grid-template-columns:1fr}.form-card{padding:24px}.form-benefits{flex-direction:column;gap:12px;align-items:center}}`; }

  function getFormJS() { return `
(() => {
  const form = document.getElementById('contact-form');
  const status = document.getElementById('form-status');
  const submitBtn = document.getElementById('submit-btn');
  form?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(form).entries());
    submitBtn.disabled = true;
    submitBtn.textContent = 'Надсилання...';
    status.innerHTML = '';
    await new Promise(r => setTimeout(r, 1200));
    console.log('Form submitted:', data);
    status.className = 'form-status success';
    status.innerHTML = '✓ Повідомлення надіслано! Ми зв\'яжемось з вами найближчим часом.';
    form.reset();
    submitBtn.disabled = false;
    submitBtn.textContent = 'Відправити';
  });
  form?.querySelectorAll('input,select,textarea').forEach(el => {
    el.addEventListener('invalid', e => { e.target.setAttribute('aria-invalid','true'); });
    el.addEventListener('input', e => { e.target.removeAttribute('aria-invalid'); });
  });
})();`; }

  function getBlogCSS() { return `
:root{--bg:#ffffff;--fg:#111827;--muted:#6b7280;--accent:#2563eb;--accent-2:#06b6d4;--card:#ffffff;--border:#e5e7eb;--radius:12px}@media(prefers-color-scheme:dark){:root{--bg:#0f172a;--fg:#f8fafc;--muted:#94a3b8;--card:#1e293b;--border:#334155}}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--fg);line-height:1.7}.skip-link{position:absolute;top:-100px;left:16px;background:var(--accent);color:#fff;padding:12px 16px;border-radius:8px;z-index:100;text-decoration:none}.skip-link:focus{top:16px}.container{width:min(92%,800px);margin:0 auto;padding:0 16px}.site-header{position:sticky;top:0;z-index:100;background:rgba(var(--bg),.95);backdrop-filter:blur(20px);border-bottom:1px solid var(--border)}.site-header .container{display:flex;justify-content:space-between;align-items:center;height:64px}.site-logo{font-weight:800;font-size:1.25rem;color:var(--fg);text-decoration:none}.site-nav{display:flex;gap:24px}.site-nav a{color:var(--muted);text-decoration:none;font-weight:500;transition:.2s}.site-nav a:hover{color:var(--accent)}.article-header{margin:48px 0 32px;text-align:center}.article-category{display:inline-block;padding:4px 12px;background:rgba(37,99,235,.1);color:var(--accent);border-radius:999px;font-size:.8rem;font-weight:700;margin-bottom:16px}.article-title{font-size:clamp(2rem,5vw,3.5rem);line-height:1.15;margin:0 0 16px}.article-meta{display:flex;justify-content:center;gap:24px;color:var(--muted);font-size:.9rem;flex-wrap:wrap}.article-hero{margin:40px -16px 48px;border-radius:16px;overflow:hidden}.hero-placeholder{aspect-ratio:16/9;background:linear-gradient(135deg,rgba(37,99,235,.1),rgba(6,182,212,.1));display:flex;align-items:center;justify-content:center;color:var(--muted);font-size:1.2rem}.article-content{font-size:1.1rem;max-width:720px;margin:0 auto}.article-content p{margin:0 0 24px}.article-content .lead{font-size:1.25rem;font-weight:500;color:var(--fg);border-left:4px solid var(--accent);padding-left:20px;margin-bottom:32px}.article-content h2{font-size:1.75rem;margin:48px 0 16px;padding-bottom:8px;border-bottom:1px solid var(--border)}.article-content h3{font-size:1.3rem;margin:32px 0 12px}.article-content ul,.article-content ol{margin:16px 0;padding-left:24px}.article-content li{margin:8px 0}.article-content blockquote{margin:32px 0;padding:24px;background:var(--card);border-left:4px solid var(--accent);border-radius:0 12px 12px 0;font-style:italic}.article-content blockquote p{margin:0}.article-footer{margin-top:48px;padding-top:24px;border-top:1px solid var(--border)}.tags{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}.tags a{padding:6px 12px;background:var(--card);border:1px solid var(--border);border-radius:999px;font-size:.85rem;color:var(--muted);text-decoration:none;transition:.2s}.tags a:hover{border-color:var(--accent);color:var(--accent)}.share{display:flex;gap:12px;align-items:center;color:var(--muted)}.share a{color:var(--muted);text-decoration:none;transition:.2s}.share a:hover{color:var(--accent)}.newsletter{margin:60px 0;padding:40px;background:var(--card);border:1px solid var(--border);border-radius:16px;text-align:center}.newsletter h3{margin:0 0 16px}.newsletter form{display:flex;gap:12px;max-width:400px;margin:0 auto;flex-wrap:wrap;justify-content:center}.newsletter input{flex:1;min-width:240px;padding:14px 16px;border:1px solid var(--border);background:var(--bg);color:var(--fg);border-radius:10px}.site-footer{padding:40px 0;border-top:1px solid var(--border);text-align:center;color:var(--muted)}@media(max-width:600px){.article-meta{flex-direction:column;gap:8px}.newsletter form{flex-direction:column}}`; }

  function getBlogJS() { return `
(() => {
  const form = document.getElementById('newsletter-form');
  if(form){form.addEventListener('submit',e=>{e.preventDefault();const email=form.querySelector('input').value;form.innerHTML='<p style="color:var(--accent)">✓ Дякуємо, '+email+'! Перевірте пошту для підтвердження.</p>';});}
})();`; }

  function getShopCSS() { return `
:root{--bg:#fafafa;--fg:#111827;--muted:#6b7280;--accent:#2563eb;--accent-2:#06b6d4;--card:#ffffff;--border:#e5e7eb;--radius:12px;--success:#22c55e}@media(prefers-color-scheme:dark){:root{--bg:#0b1020;--fg:#f8fafc;--muted:#94a3b8;--card:#1e293b;--border:#334155}}*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--fg);line-height:1.6}.container{width:min(92%,1200px);margin:0 auto;padding:0 16px}.shop-header{position:sticky;top:0;z-index:100;background:var(--card);border-bottom:1px solid var(--border)}.shop-header .container{display:flex;justify-content:space-between;align-items:center;height:64px}.logo{font-weight:800;font-size:1.25rem;color:var(--fg);text-decoration:none}.shop-header nav{display:flex;gap:24px}.shop-header nav a{color:var(--muted);text-decoration:none;font-weight:500}.shop-header nav a:hover{color:var(--accent)}.product-page{display:grid;grid-template-columns:1fr 1fr;gap:48px;padding:48px 0}.product-gallery{position:sticky;top:80px}.main-image{aspect-ratio:1;background:linear-gradient(135deg,rgba(37,99,235,.1),rgba(6,182,212,.1));border-radius:16px;display:flex;align-items:center;justify-content:center;color:var(--muted);font-size:1.2rem;margin-bottom:16px}.thumbnails{display:flex;gap:12px}.thumbnails button{width:80px;height:80px;border:2px solid transparent;border-radius:10px;background:var(--card);cursor:pointer;overflow:hidden;transition:.2s}.thumbnails button.active,.thumbnails button:hover{border-color:var(--accent)}.product-category{color:var(--muted);font-size:.9rem}.product-title{font-size:clamp(2rem,4vw,3rem);margin:12px 0 8px;line-height:1.2}.rating{color:var(--muted);margin-bottom:16px}.price-block{display:flex;align-items:center;gap:16px;flex-wrap:wrap;margin:24px 0}.current-price{font-size:2.5rem;font-weight:800}.old-price{font-size:1.5rem;text-decoration:line-through;color:var(--muted)}.discount{background:rgba(239,68,68,.1);color:var(--error);padding:4px 12px;border-radius:999px;font-weight:700}.description{color:var(--muted);margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid var(--border)}.options{margin-bottom:24px}.option-group{margin-bottom:20px}.option-group label{display:block;margin-bottom:10px;font-weight:500}.color-options,.storage-options{display:flex;gap:12px;flex-wrap:wrap}.color-btn,.storage-btn{padding:10px 18px;border:2px solid var(--border);background:var(--card);color:var(--fg);border-radius:10px;cursor:pointer;transition:.2s;font-weight:500}.color-btn.active,.storage-btn.active,.color-btn:hover,.storage-btn:hover{border-color:var(--accent);color:var(--accent)}.quantity{margin-bottom:24px}.quantity label{display:block;margin-bottom:10px;font-weight:500}.qty-selector{display:flex;align-items:center;gap:8px;max-width:160px}.qty-btn{width:44px;height:44px;border:1px solid var(--border);background:var(--card);color:var(--fg);border-radius:10px;font-size:1.2rem;cursor:pointer}.qty-selector input{width:60px;height:44px;text-align:center;border:1px solid var(--border);background:var(--bg);color:var(--fg);border-radius:10px;font-size:1rem}.actions{display:flex;gap:16px;margin-bottom:24px}.btn-lg{padding:16px 32px;font-size:1.1rem}.features-list{display:grid;grid-template-columns:1fr 1fr;gap:12px}.feature-item{display:flex;align-items:center;gap:10px;padding:12px;background:var(--card);border:1px solid var(--border);border-radius:10px}.related-products{padding:48px 0}.related-products h2{margin:0 0 24px}.products-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:20px}.product-card{background:var(--card);border:1px solid var(--border);border-radius:12px;overflow:hidden;transition:.3s}.product-card:hover{transform:translateY(-4px);box-shadow:0 20px 40px rgba(0,0,0,.1)}.product-card img{aspect-ratio:1;background:var(--border)}.product-card .info{padding:16px}.product-card h4{margin:0 0 8px;font-size:1rem}.product-card .price{font-weight:700;color:var(--accent)}.shop-footer{padding:32px 0;border-top:1px solid var(--border);text-align:center;color:var(--muted)}@media(max-width:900px){.product-page{grid-template-columns:1fr}.product-gallery{position:static}.products-grid{grid-template-columns:repeat(2,1fr)}}@media(max-width:600px){.products-grid{grid-template-columns:1fr}.features-list{grid-template-columns:1fr}.actions{flex-direction:column}}`; }

  function getShopJS() { return `
(() => {
  let cartCount = 0;
  const countEl = document.getElementById('cart-count');
  function updateCart(){if(countEl)countEl.textContent=cartCount;}
  document.querySelectorAll('.color-btn').forEach(btn=>{btn.addEventListener('click',()=>{document.querySelectorAll('.color-btn').forEach(b=>b.classList.remove('active'));btn.classList.add('active');});});
  document.querySelectorAll('.storage-btn').forEach(btn=>{btn.addEventListener('click',()=>{document.querySelectorAll('.storage-btn').forEach(b=>b.classList.remove('active'));btn.classList.add('active');});});
  document.getElementById('qty-minus')?.addEventListener('click',()=>{const inp=document.getElementById('quantity');if(parseInt(inp.value)>1)inp.value=parseInt(inp.value)-1;});
  document.getElementById('qty-plus')?.addEventListener('click',()=>{const inp=document.getElementById('quantity');if(parseInt(inp.value)<10)inp.value=parseInt(inp.value)+1;});
  document.getElementById('add-to-cart')?.addEventListener('click',()=>{cartCount++;updateCart();alert('Додано до кошика!');});
  document.getElementById('buy-now')?.addEventListener('click',()=>{alert('Перенаправлення на оформлення замовлення...');});
  updateCart();
})();`; }

  function getPortfolioCSS() { return `
:root{--bg:#ffffff;--fg:#111827;--muted:#6b7280;--accent:#2563eb;--accent-2:#06b6d4;--card:#ffffff;--border:#e5e7eb;--radius:12px}@media(prefers-color-scheme:dark){:root{--bg:#0b1020;--fg:#f8fafc;--muted:#94a3b8;--card:#1e293b;--border:#334155}}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--fg);line-height:1.7}.container{width:min(92%,1000px);margin:0 auto;padding:0 16px}.portfolio-header{position:sticky;top:0;z-index:100;background:rgba(var(--bg),.95);backdrop-filter:blur(20px);border-bottom:1px solid var(--border)}.portfolio-header nav{display:flex;justify-content:flex-end;gap:24px;padding:16px 0}.portfolio-header a{color:var(--muted);text-decoration:none;font-weight:500;transition:.2s}.portfolio-header a:hover{color:var(--accent)}.hero-portfolio{min-height:100vh;display:flex;align-items:center;justify-content:center;text-align:center;padding:80px 16px}.hero-portfolio h1{font-size:clamp(3rem,8vw,5rem);margin:0 0 16px;background:linear-gradient(135deg,var(--accent),var(--accent-2));-webkit-background-clip:text;background-clip:text;color:transparent}.tagline{font-size:clamp(1.25rem,3vw,1.75rem);color:var(--muted);margin:0 0 16px}.bio{max-width:640px;margin:0 auto 32px;font-size:1.1rem;color:var(--muted)}.hero-actions{display:flex;gap:16px;justify-content:center;flex-wrap:wrap;margin-bottom:32px}.skills{color:var(--muted);font-size:.9rem;max-width:700px;margin:0 auto}.portfolio-section{padding:80px 0}.portfolio-section h2{font-size:clamp(2rem,4vw,3rem);margin:0 0 40px;text-align:center}.projects-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:24px}.project-card{background:var(--card);border:1px solid var(--border);border-radius:16px;overflow:hidden;transition:.3s}.project-card:hover{transform:translateY(-8px);box-shadow:0 25px 50px rgba(0,0,0,.15)}.project-image{aspect-ratio:16/10;background:linear-gradient(135deg,rgba(37,99,235,.1),rgba(6,182,212,.1));display:flex;align-items:center;justify-content:center;color:var(--muted);font-size:1.5rem}.project-info{padding:24px}.project-info h3{margin:0 0 8px;font-size:1.25rem}.project-info p{margin:0 0 16px;color:var(--muted)}.project-tags{display:flex;flex-wrap:wrap;gap:8px}.project-tags span{padding:4px 10px;background:rgba(37,99,235,.1);color:var(--accent);border-radius:999px;font-size:.8rem;font-weight:500}.about-section{padding:80px 0;background:rgba(37,99,235,.03)}.about-grid{display:grid;grid-template-columns:1fr 1fr;gap:48px;align-items:start}.about-text h3{margin:24px 0 12px}.about-text ul{padding-left:20px}.about-text li{margin:8px 0;color:var(--muted)}.about-stats{display:grid;grid-template-columns:repeat(2,1fr);gap:24px}.stat{text-align:center;padding:24px;background:var(--card);border:1px solid var(--border);border-radius:16px}.stat strong{display:block;font-size:2.5rem;font-weight:800;color:var(--accent);margin-bottom:4px}.stat span{color:var(--muted);font-size:.9rem}.contact-section{padding:80px 0;text-align:center}.contact-section h2{margin:0 0 12px;font-size:clamp(2rem,4vw,3rem)}.contact-section p{color:var(--muted);margin-bottom:32px}.contact-section form{max-width:560px;margin:0 auto;display:flex;flex-direction:column;gap:16px;text-align:left}.contact-section .form-row{display:grid;grid-template-columns:1fr 1fr;gap:16px}.contact-section input,.contact-section textarea{width:100%;padding:14px 16px;border:1px solid var(--border);background:var(--bg);color:var(--fg);border-radius:10px;font-size:1rem;font-family:inherit}.contact-section button{margin-top:8px}.portfolio-footer{padding:40px 0;border-top:1px solid var(--border)}.portfolio-footer .container{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:16px}.portfolio-footer nav{display:flex;gap:24px}.portfolio-footer a{color:var(--muted);text-decoration:none;transition:.2s}.portfolio-footer a:hover{color:var(--accent)}@media(max-width:700px){.about-grid{grid-template-columns:1fr}.contact-section .form-row{grid-template-columns:1fr}.portfolio-footer .container{flex-direction:column;text-align:center}}`; }

  function getPortfolioJS() { return `
(() => {
  const projects = [
    {title:'E-commerce Platform',desc:'Повнофункціональний магазин з кошиком, оплатою та адмінкою',tags:['React','Node.js','PostgreSQL'],img:'🛒'},
    {title:'Task Management App',desc:'Командний трекер з дошками, спринтами та аналітикою',tags:['Vue','TypeScript','Firebase'],img:'📋'},
    {title:'Design System',desc:'Компонентна бібліотека з токенами дизайну та Storybook',tags:['React','Styled Components','Design Tokens'],img:'🎨'},
    {title:'Real-time Chat',desc:'Месенджер з кімнатами, файлами та енд-ту-енд шифруванням',tags:['Socket.io','React Native','Encryption'],img:'💬'},
    {title:'Analytics Dashboard',desc:'B2B дашборд з візуалізацією даних та експортом звітів',tags:['Next.js','Chart.js','PostgreSQL'],img:'📊'},
    {title:'Learning Platform',desc:'LMS з курсами, тестами, сертифікатами та гейміфікацією',tags:['React','GraphQL','Hasura'],img:'🎓'}
  ];
  const grid = document.getElementById('projects-grid');
  if(grid){grid.innerHTML = projects.map(p => \`<article class="project-card"><div class="project-image">\${p.img}</div><div class="project-info"><h3>\${p.title}</h3><p>\${p.desc}</p><div class="project-tags">\${p.tags.map(t => '<span>' + t + '</span>').join('')}</div></div></article>\`).join('');}
  document.getElementById('contact-form')?.addEventListener('submit',e=>{e.preventDefault();alert('Дякуємо! Повідомлення надіслано (демо).');e.target.reset();});
})();`; }

  function getGenericCSS() { return `
:root{--bg:#fafafa;--fg:#111827;--muted:#6b7280;--accent:#2563eb;--accent-2:#06b6d4;--card:#ffffff;--border:#e5e7eb;--radius:12px;--success:#22c55e}@media(prefers-color-scheme:dark){:root{--bg:#0b1020;--fg:#f8fafc;--muted:#94a3b8;--card:#1e293b;--border:#334155}}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--fg);line-height:1.6}.container{width:min(92%,900px);margin:0 auto;padding:0 16px}.app-header{position:sticky;top:0;z-index:100;background:rgba(var(--card),.95);backdrop-filter:blur(20px);border-bottom:1px solid var(--border)}.app-header .container{display:flex;justify-content:space-between;align-items:center;height:64px}.app-title{font-weight:800;font-size:1.25rem;color:var(--fg)}.app-header nav{display:flex;gap:24px}.app-header a{color:var(--muted);text-decoration:none;font-weight:500;transition:.2s}.app-header a:hover{color:var(--accent)}.hero-section{padding:100px 0;text-align:center}.hero-section h1{font-size:clamp(2.5rem,5vw,4rem);margin:0 0 16px}.hero-description{font-size:1.25rem;color:var(--muted);max-width:600px;margin:0 auto 32px}.hero-actions{display:flex;gap:16px;justify-content:center;flex-wrap:wrap}.features-section{padding:80px 0;background:rgba(37,99,235,.03)}.features-section h2{text-align:center;margin:0 0 40px;font-size:clamp(2rem,4vw,3rem)}.features-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:24px}.feature{padding:28px;background:var(--card);border:1px solid var(--border);border-radius:16px;text-align:center;transition:.3s}.feature:hover{transform:translateY(-4px);border-color:var(--accent)}.feature .icon{font-size:2.5rem;margin-bottom:16px}.feature h3{margin:0 0 12px}.feature p{margin:0;color:var(--muted)}.demo-section{padding:80px 0}.demo-section h2{text-align:center;margin:0 0 40px;font-size:clamp(2rem,4vw,3rem)}.demo-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:24px}.demo-card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:24px}.demo-card h3{margin:0 0 16px;text-align:center}.counter{font-size:4rem;font-weight:800;text-align:center;margin:16px 0;color:var(--accent)}.counter-controls{display:flex;gap:8px;justify-content:center}.palette{display:grid;grid-template-columns:repeat(8,1fr);gap:8px}.palette div{aspect-ratio:1;border-radius:8px;cursor:pointer;transition:.2s}.palette div:hover{transform:scale(1.1)}.palette-hint{text-align:center;color:var(--muted);font-size:.9rem;margin-top:12px}.about-section{padding:80px 0;background:rgba(37,99,235,.03)}.about-section h2{text-align:center;margin:0 0 16px}.tech-stack{margin-top:32px}.tech-stack h3{margin:0 0 16px;text-align:center}.stack-tags{display:flex;flex-wrap:wrap;gap:8px;justify-content:center}.stack-tags span{padding:6px 14px;background:var(--card);border:1px solid var(--border);border-radius:999px;font-size:.85rem;font-weight:500}.app-footer{padding:32px 0;border-top:1px solid var(--border);text-align:center;color:var(--muted)}@media(max-width:600px){.hero-actions,.counter-controls{flex-direction:column;align-items:center}.palette{grid-template-columns:repeat(4,1fr)}}`; }

  function getGenericJS() { return `
(() => {
  let count = 0;
  const countEl = document.getElementById('count');
  document.getElementById('inc')?.addEventListener('click',()=>{count++;countEl.textContent=count;});
  document.getElementById('dec')?.addEventListener('click',()=>{count--;countEl.textContent=count;});
  document.getElementById('reset')?.addEventListener('click',()=>{count=0;countEl.textContent=0;});
  const todoForm = document.getElementById('demo-todo-form');
  const todoList = document.getElementById('demo-todo-list');
  let todos = JSON.parse(localStorage.getItem('demo_todos') || '[]');
  function render(){todoList.innerHTML=todos.map((t,i)=>\`<li style="display:flex;gap:10px;padding:10px;background:var(--card);border:1px solid var(--border);border-radius:8px;margin-bottom:8px"><input type="checkbox" \${t.done?'checked':''} onchange="todos[\${i}].done=this.checked;localStorage.setItem('demo_todos',JSON.stringify(todos));">\${t.done?'<s>\${t.text}</s>':t.text}<button onclick="todos.splice(\${i},1);localStorage.setItem('demo_todos',JSON.stringify(todos));render();" style="margin-left:auto;background:none;border:none;color:var(--muted);cursor:pointer">✕</button></li>\`).join('');}
  todoForm?.addEventListener('submit',e=>{e.preventDefault();const input=todoForm.querySelector('input');const text=input.value.trim();if(!text)return;todos.unshift({text,done:false});localStorage.setItem('demo_todos',JSON.stringify(todos));input.value='';render();});
  render();
  const palette = document.getElementById('palette');
  const colors = ['#ef4444','#f97316','#f59e0b','#22c55e','#06b6d4','#3b82f6','#8b5cf6','#ec4899'];
  if(palette){palette.innerHTML=colors.map(c=>\`<div style="background:\${c}" title="\${c}" onclick="navigator.clipboard.writeText('\${c}')"></div>\`).join('');}
  document.getElementById('demo-btn')?.addEventListener('click',()=>{document.getElementById('demo')?.scrollIntoView({behavior:'smooth'});});
  document.getElementById('code-btn')?.addEventListener('click',()=>{alert('Код вже згенеровано — це файл який ви зараз переглядаєте!');});
})();`; }

  // ===== Context Extraction for Relevant Content =====
  function extractPromptContext(prompt) {
    const p = prompt.toLowerCase();
    const context = {
      topic: '',
      location: '',
      entities: [],
      metrics: [],
      features: [],
      audience: '',
      tone: 'professional',
      title: ''
    };

    // Extract location (city names, regions) - word boundaries
    const locations = ['луцьк', 'лвів', 'кіїв', 'одеса', 'харків', 'дніпро', 'запоріжжя', 'увжгород', 'івано-франківськ', 'чернівці', 'тернопіль', 'хмельницький', 'черкаси', 'чернігів', 'суми', 'полтава', 'кіровоград', 'міколаїв', 'херсон', 'кривий ріг', 'маріуполь'];
    locations.forEach(loc => {
      const regex = new RegExp('\\b' + loc.replace(/\s+/g, '\\s+') + '\\b', 'i');
      if (regex.test(prompt)) context.location = loc.charAt(0).toUpperCase() + loc.slice(1);
    });

    // Extract topic keywords using word roots/stems for better matching
    // Order matters: more specific topics first, generic last
    const topics = [
      { topic: 'ecology', roots: ['еколог', 'ecology', 'повітря', 'air', 'вода', 'water', 'забруднен', 'pollution', 'природ', 'nature', 'парк', 'park', 'річк', 'river', 'озер', 'lake', 'ліс', 'forest', 'зелен', 'green', 'еко', 'eco'] },
      { topic: 'tourism', roots: ['туризм', 'tourism', 'подорож', 'travel', 'готел', 'hotel', 'ресторан', 'restaurant', 'достопримечател', 'landmark', "пам'ятк", 'monument', 'музей', 'museum'] },
      { topic: 'business', roots: ['бізнес', 'business', 'стартап', 'startup', 'компан', 'company', 'підприємств', 'enterprise', 'послуг', 'service', 'продукт', 'product'] },
      { topic: 'education', roots: ['освіт', 'education', 'навчан', 'learning', 'курс', 'course', 'школ', 'school', 'університет', 'university', 'лекц', 'lecture'] },
      { topic: 'health', roots: ['здоров', 'health', 'медицин', 'medicine', 'лікарн', 'hospital', 'лікар', 'doctor', 'фітнес', 'fitness', 'спорт', 'sport'] },
      { topic: 'realty', roots: ['нерухом', 'realty', 'real estate', 'квартир', 'apartment', 'будинок', 'house', 'оренд', 'rent', 'продаж', 'sale'] },
      { topic: 'auto', roots: ['авто', 'auto', 'машин', 'car', 'транспорт', 'transport', 'таксі', 'taxi', 'прокат', 'rental'] },
      { topic: 'finance', roots: ['фінанс', 'finance', 'банк', 'bank', 'кредит', 'credit', 'інвестиц', 'invest', 'крипт', 'crypto', 'біткоін', 'bitcoin'] },
      { topic: 'it', roots: ['it', 'програмуван', 'programming', 'розробк', 'development', 'сайт', 'website', 'додатк', 'app', 'софт', 'software'] }
    ];

    // Check topics in order - first match wins (more specific first)
    for (const { topic, roots } of topics) {
      if (roots.some(root => p.includes(root))) {
        context.topic = topic;
        break;
      }
    }

    // Extract specific entities mentioned - improved patterns with word boundaries
    const entityPatterns = [
      /\bр(?:ічка|eka)\s+([а-яіїєґa-z]+)/gi,
      /\bпарк\s+([а-яіїєґa-z\s]+)/gi,
      /\bо(?:зеро|зеро)\s+([а-яіїєґa-z]+)/gi,
      /\bм(?:істо|iсто)\s+([а-яіїєґa-z]+)/gi,
      /\bо(?:бласть|бласть)\s+([а-яіїєґa-z]+)/gi
    ];
    entityPatterns.forEach(re => {
      let match;
      while ((match = re.exec(prompt)) !== null) {
        if (match[1] && match[1].trim().length > 1) {
          context.entities.push(match[1].trim());
        }
      }
    });

    // Extract numbers as potential metrics
    const numbers = prompt.match(/\d+(?:[.,]\d+)?/g);
    if (numbers) context.metrics = numbers.slice(0, 5);

    // Detect audience
    if (/\b(?:для|for)\s+(?:дітей|children|кIDS|старших|senior|студент|student|початківців|beginner|професіонал|professional)/i.test(p)) {
      context.audience = p.match(/\b(?:для|for)\s+([а-яіїєґa-z]+)/i)?.[1] || 'general';
    }

    // Detect tone
    if (/\b(?:весело|fun|гр(?:а|и)|game|розвага|entertainment|квест|quest)/i.test(p)) context.tone = 'playful';
    else if (/\b(?:серйозно|serious|офіційно|official|уряд|government|правовий|legal)/i.test(p)) context.tone = 'formal';
    else if (/\b(?:мінімально|minimal|чисто|clean|просто|simple)/i.test(p)) context.tone = 'minimal';

    // Generate dynamic title from prompt
    context.title = generateDynamicTitle(prompt);

    return context;
  }

  function generateDynamicTitle(prompt) {
    // Remove common prefix words and clean up
    let title = prompt
      .replace(/^(створи|створити|зроби|зробити|напиши|написати|розробіть|розроби|створи|згенеруй|згенерувати)\s+/gi, '')
      .replace(/^(веб-?сайт|сайт|сайт|web-?site|website|сторінку|сторінка|сторінку|програму|програма|додаток|додатку|apk|app|скрипт|скрипта|програму|програма)\s*(про|на|для|з|в|по)?\s*/gi, '')
      .replace(/^(про|про\s+|на\s+|для\s+|щоб\s+)/gi, '')
      .trim();

    // Capitalize first letter
    if (title) {
      title = title.charAt(0).toUpperCase() + title.slice(1);
    }

    // Fallback if empty after cleaning
    if (!title || title.length < 3) {
      title = 'Мій застосунок';
    }

    // Truncate if too long
    if (title.length > 60) {
      title = title.substring(0, 57) + '...';
    }

    return title;
  }

  function getTopicContent(context, safeTitle) {
    const c = context;
    const loc = c.location || 'вашому місті';
    const entities = c.entities.length ? c.entities : ['головні локації'];
    const metrics = c.metrics.length ? c.metrics : ['—', '—', '—'];

    switch (c.topic) {
      case 'ecology':
        return {
          heroTitle: `Екологія ${loc}: стан та перспективи`,
          heroDesc: `Переглядайте актуальні показники якості повітря, води та стану зелених зон у ${loc}. Дані оновлюються в реальному часі.`,
          stats: [
            { label: 'Якість повітря (AQI)', value: metrics[0] || '42', unit: '', status: 'good', desc: 'Добре' },
            { label: 'Рівень шуму', value: metrics[1] || '35', unit: 'дБ', status: 'good', desc: 'Норма' },
            { label: 'Зелені насадження', value: metrics[2] || '23%', unit: '', status: 'warning', desc: 'Від норми 30%' },
            { label: 'Якість води', value: metrics[3] || '78', unit: '/100', status: 'good', desc: 'Придатна' }
          ],
          locations: entities.map((e, i) => ({
            name: e.charAt(0).toUpperCase() + e.slice(1),
            type: /р(?:ічка|eka)/i.test(e) ? 'Річка' : /парк/i.test(e) ? 'Парк' : /озеро/i.test(e) ? 'Озеро' : 'Зона',
            status: ['good', 'warning', 'good', 'good'][i % 4],
            params: { aqi: 30 + i * 10, noise: 30 + i * 5, green: 20 + i * 3 }
          })),
          actions: [
            { id: 'report', label: 'Повідомити про порушення', icon: '🚨', color: '#ef4444' },
            { id: 'subscribe', label: 'Підписатися на алерти', icon: '🔔', color: '#3b82f6' },
            { id: 'volunteer', label: 'Стати волонтером', icon: '🌱', color: '#22c55e' }
          ],
          formFields: [
            { id: 'issue-type', label: 'Тип порушення', type: 'select', options: ['Забруднення повітря', 'Скид стоків', 'Зруйнування зелених насаджень', 'Шумове забруднення', 'Інше'] },
            { id: 'location', label: 'Локація', type: 'text', placeholder: 'Напр. р. Стир, парк імені Лесі Українки' },
            { id: 'description', label: 'Опис', type: 'textarea', placeholder: 'Деталі...' },
            { id: 'photo', label: 'Фото (опціонально)', type: 'file', accept: 'image/*' },
            { id: 'contact', label: 'Контакт для зв\'язку', type: 'email', placeholder: 'email@domain.com' }
          ]
        };
      case 'tourism':
        return {
          heroTitle: `Відкрийте ${loc} з новим поглядом`,
          heroDesc: `Найкращі маршрути, приховані перлини та автентичні місця. Плануйте ідеальну подорож за хвилини.`,
          stats: [
            { label: 'Достопримечательностей', value: metrics[0] || '24', unit: '', status: 'good' },
            { label: 'Маршрутів', value: metrics[1] || '8', unit: '', status: 'good' },
            { label: 'Рейтинг відвідувачів', value: metrics[2] || '4.8', unit: '/5', status: 'good' },
            { label: 'Сезон', value: metrics[3] || 'Цілоріч', unit: '', status: 'good' }
          ],
          locations: entities.map((e, i) => ({
            name: e.charAt(0).toUpperCase() + e.slice(1),
            type: ['Пам\'ятка', 'Музей', 'Парк', 'Видовища'][i % 4],
            rating: (4.5 + i * 0.1).toFixed(1),
            desc: 'Опис місця...'
          })),
          actions: [
            { id: 'plan', label: 'Створити маршрут', icon: '🗺️', color: '#3b82f6' },
            { id: 'book', label: 'Забронювати екскурсію', icon: '🎫', color: '#8b5cf6' },
            { id: 'save', label: 'Зберегти в обране', icon: '❤️', color: '#ec4899' }
          ],
          formFields: [
            { id: 'dates', label: 'Дати подорожі', type: 'text', placeholder: 'Напр. 15-20 червня' },
            { id: 'interests', label: 'Інтереси', type: 'select', options: ['Історія та архітектура', 'Природа та парки', 'Гастрономія', 'Активний відпочинок', 'Фотосесії'] },
            { id: 'budget', label: 'Бюджет', type: 'select', options: ['Економ', 'Середній', 'Преміум', 'Немає обмежень'] },
            { id: 'people', label: 'Кількість людей', type: 'number', placeholder: '2' }
          ]
        };
      case 'business':
        return {
          heroTitle: `${safeTitle} — ваш бізнес-партнер`,
          heroDesc: `Сучасні рішення для автоматизації, масштабування та зростання вашого бізнесу. Результат — від першого місяця.`,
          stats: [
            { label: 'Клієнтів', value: metrics[0] || '500+', unit: '', status: 'good' },
            { label: 'Проектів', value: metrics[1] || '1200+', unit: '', status: 'good' },
            { label: 'Ефективність', value: metrics[2] || '+40%', unit: '', status: 'good' },
            { label: 'Підтримка', value: metrics[3] || '24/7', unit: '', status: 'good' }
          ],
          locations: [
            { name: 'CRM-система', type: 'Продукт', status: 'good', desc: 'Управління клієнтами та продажами' },
            { name: 'Аналітика', type: 'Модуль', status: 'good', desc: 'Дашборди та звіти в реальному часі' },
            { name: 'Автоматизація', type: 'Сервіс', status: 'warning', desc: 'Workflows без коду' },
            { name: 'Інтеграції', type: 'API', status: 'good', desc: '50+ готових підключень' }
          ],
          actions: [
            { id: 'demo', label: 'Замовити демо', icon: '🚀', color: '#3b82f6' },
            { id: 'trial', label: 'Безкоштовний період', icon: '⏱️', color: '#22c55e' },
            { id: 'contact', label: 'Зв\'язатися з експертом', icon: '💬', color: '#8b5cf6' }
          ],
          formFields: [
            { id: 'company', label: 'Компанія', type: 'text', placeholder: 'Назва вашої компанії' },
            { id: 'role', label: 'Ваша роль', type: 'select', options: ['CEO/Власник', 'CTO/Технічний директор', 'Менеджер продажів', 'Маркетолог', 'Інше'] },
            { id: 'employees', label: 'Кількість співробітників', type: 'select', options: ['1-10', '11-50', '51-200', '201-500', '500+'] },
            { id: 'needs', label: 'Що потрібно', type: 'textarea', placeholder: 'Опишіть ваші виклики...' }
          ]
        };
      default:
        return {
          heroTitle: safeTitle,
          heroDesc: `Сучасний веб-додаток, створений на основі вашого запиту. Інтерактивно, швидко, адаптивно.`,
          stats: [
            { label: 'Швидкість', value: '99', unit: '%', status: 'good' },
            { label: 'Доступність', value: '24/7', unit: '', status: 'good' },
            { label: 'Безпека', value: 'A+', unit: '', status: 'good' },
            { label: 'Мобільний', value: '100%', unit: '', status: 'good' }
          ],
          locations: entities.map((e, i) => ({
            name: e.charAt(0).toUpperCase() + e.slice(1),
            type: 'Елемент',
            status: ['good', 'warning', 'good', 'good'][i % 4],
            desc: 'Опис...'
          })),
          actions: [
            { id: 'start', label: 'Почати використовувати', icon: '▶️', color: '#3b82f6' },
            { id: 'learn', label: 'Дізнатися більше', icon: '📖', color: '#8b5cf6' }
          ],
          formFields: [
            { id: 'email', label: 'Email для оновлень', type: 'email', placeholder: 'ваш@email.com' },
            { id: 'interest', label: 'Що цікавить', type: 'select', options: ['Основні функції', 'API та інтеграції', 'Ціни', 'Кейси'] }
          ]
        };
    }
  }

  function buildWebFallback(prompt, appName) {
    const title = sanitizeAppName(appName || suggestAppName(prompt));
    const kind = detectTaskKind(prompt);
    const safeTitle = escapeHtml(title);
    const safePrompt = escapeHtml(prompt);
    const context = extractPromptContext(prompt);
    const topicContent = getTopicContent(context, safeTitle);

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
    (function(){var cells=document.querySelectorAll('.cell'),grid=document.getElementById('grid'),scoreEl=document.getElementById('score'),bestEl=document.getElementById('best'),overlay=document.getElementById('overlay');var board,score=0,best=0;try{best=Number(localStorage.getItem('ai2048best')||0)||0}catch(e){}bestEl.textContent=best;for(var i=0;i<16;i++){var c=document.createElement('div');c.className='cell';grid.appendChild(c)}function empty(){var a=[];for(var i=0;i<16;i++)a.push(0);return a}function add(){var e=[];for(var i=0;i<16;i++)if(!board[i])e.push(i);if(!e.length)return false;board[e[Math.floor(Math.random()*e.length)]]=Math.random()<.9?2:4;return true}function start(){board=empty();score=0;overlay.classList.remove('show');add();add();render()}function render(){cells.forEach(function(c,i){var v=board[i];c.style.background=v?['#2A3447','#4338CA','#6D28D9','#7C3AED','#2563EB','#0891B2','#0D9488','#16A34A','#65A30D','#D97706','#DC2626','#BE123C'][Math.min(11,Math.floor(Math.log2(v||1))-1)||0]:'#2A3447';c.textContent=v||'';c.style.color=v>4?'#fff':'#F8FAFC';c.style.boxShadow=v?'inset 0 1px 0 rgba(255,255,255,.25),0 8px 16px rgba(0,0,0,.16)':'none';c.style.display='grid';c.style.placeItems='center';c.style.fontWeight='850';c.style.fontSize='clamp(20px,7vw,38px)'});var tiles=Array.prototype.slice.call(document.querySelectorAll('.tile'));tiles.forEach(function(t){t.remove()})}function slide(dir){var moved=false,traversed=[];for(var r=0;r<4;r++)for(var c=0;c<4;c++){if(dir==='ArrowLeft')idx=r*4+c;else if(dir==='ArrowRight')idx=r*4+3-c;else if(dir==='ArrowUp')idx=c*4+r;else idx=3-c*4+r;traversed.push(idx)}var values=traversed.map(function(i){return board[i]});var compact=values.filter(Boolean),merged=[],i;for(i=0;i<compact.length;i++){if(compact[i]===compact[i+1]){var v=compact[i]*2;merged.push(v);score+=v;i++;}else merged.push(compact[i])}while(merged.length<4)merged.push(0);traversed.forEach(function(idx,j){board[idx]=merged[j];if(values[j]!==merged[j])moved=true});if(moved){add();if(score>best){best=score;bestEl.textContent=best;try{localStorage.setItem('ai2048best',String(best))}catch(e){}}render();if(!canMove())overlay.classList.add('show')}}
function canMove(){for(var i=0;i<16;i++){if(!board[i])return true;if(i%4<3&&board[i]===board[i+1])return true;if(i<12&&board[i]===board[i+4])return true}return false}document.addEventListener('keydown',function(e){if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].indexOf(e.key)>=0){e.preventDefault();slide(e.key)};document.querySelectorAll('[data-dir]').forEach(function(b){b.addEventListener('click',function(){slide(b.dataset.dir)})});var sx=0,sy=0;document.addEventListener('touchstart',function(e){sx=e.changedTouches[0].clientX;sy=e.changedTouches[0].clientY},{passive:true});document.addEventListener('touchend',function(e){var dx=e.changedTouches[0].clientX-sx,dy=e.changedTouches[0].clientY-sy;if(Math.max(Math.abs(dx),Math.abs(dy))<24)return;slide(Math.abs(dx)>Math.abs(dy)?(dx>0?'ArrowLeft':'ArrowRight'):(dy>0?'ArrowUp':'ArrowDown'))},{passive:true});document.getElementById('again').addEventListener('click',start);start()})();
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

    // Generic template based on prompt - generate actual working code
    const promptLower = prompt.toLowerCase();
    const isLanding = /лендінг|landing|hero|saas|стартап|промо|promo|сторінка|page|сайт|website/.test(promptLower);
    const isCalculator = /калькулятор|calculator|розрахунок|calculate|сума|percent|відсоток|кальк/.test(promptLower);
    const isTodo = /todo|список|завдання|tasks?|to.?do|планувальник|planner|нотатки|notes/.test(promptLower);
    const isDashboard = /дашборд|dashboard|адмін|admin|панель|panel|метрики|metrics|графіки|charts|статистика|stats/.test(promptLower);
    const isForm = /форма|form|заявк|contact|зворотн|feedback|реєстрац|register|логін|login|sign.?up/.test(promptLower);
    const isBlog = /блог|blog|стаття|article|пост|post|читати|read|публікац|publish/.test(promptLower);
    const isShop = /магазин|shop|e.?commerce|товар|product|кошик|cart|оплат|payment|замовлення|order/.test(promptLower);
    const isPortfolio = /портфоліо|portfolio|резюме|resume|cv|проекти|projects|роботи|works|галерея|gallery/.test(promptLower);

    let html = '';
    let css = '';
    let js = '';

    if (isLanding) {
      // Dynamic Landing Page based on prompt context
      const tc = topicContent;
      const statsHtml = tc.stats.map(s => `
        <article class="stat-card ${s.status || ''}">
          <div class="stat-value">${s.value}${s.unit ? `<span class="stat-unit">${s.unit}</span>` : ''}</div>
          <div class="stat-label">${s.label}</div>
          ${s.desc ? `<div class="stat-desc">${s.desc}</div>` : ''}
        </article>
      `).join('');

      const locationsHtml = tc.locations.map((loc, i) => `
        <article class="location-card ${loc.status || ''}" data-index="${i}">
          <div class="location-header">
            <span class="location-type">${loc.type || 'Локація'}</span>
            <span class="location-status status-${loc.status || 'good'}"></span>
          </div>
          <h3 class="location-name">${escapeHtml(loc.name)}</h3>
          ${loc.rating ? `<div class="location-rating">⭐ ${loc.rating}</div>` : ''}
          ${loc.params ? `
            <div class="location-params">
              ${Object.entries(loc.params).map(([k,v]) => `<span class="param"><span class="param-name">${k}</span><span class="param-value">${v}</span></span>`).join('')}
            </div>
          ` : ''}
          ${loc.desc ? `<p class="location-desc">${escapeHtml(loc.desc)}</p>` : ''}
        </article>
      `).join('');

      const actionsHtml = tc.actions.map(a => `
        <button class="action-btn" data-action="${a.id}" style="--btn-color: ${a.color}">
          <span class="action-icon">${a.icon}</span>
          <span class="action-label">${a.label}</span>
        </button>
      `).join('');

      const formFieldsHtml = tc.formFields.map(f => {
        if (f.type === 'select') {
          return `<div class="form-group"><label for="${f.id}">${f.label}</label><select id="${f.id}" name="${f.id}" ${f.required ? 'required' : ''}>${f.options.map(o => `<option value="${o.toLowerCase().replace(/\\s+/g,'-')}">${o}</option>`).join('')}</select></div>`;
        }
        if (f.type === 'textarea') {
          return `<div class="form-group"><label for="${f.id}">${f.label}</label><textarea id="${f.id}" name="${f.id}" rows="4" ${f.required ? 'required' : ''} placeholder="${f.placeholder || ''}"></textarea></div>`;
        }
        if (f.type === 'file') {
          return `<div class="form-group"><label for="${f.id}">${f.label}</label><input type="file" id="${f.id}" name="${f.id}" accept="${f.accept || ''}"></div>`;
        }
        return `<div class="form-group"><label for="${f.id}">${f.label}${f.required ? ' *' : ''}</label><input type="${f.type || 'text'}" id="${f.id}" name="${f.id}" ${f.required ? 'required' : ''} placeholder="${f.placeholder || ''}"></div>`;
      }).join('');

      html = `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>${getLandingCSS()}</style>
</head>
<body>
  <header class="header">
    <nav class="nav container">
      <a href="#" class="logo">${safeTitle}</a>
      <ul class="nav-links">
        <li><a href="#overview">Огляд</a></li>
        <li><a href="#locations">Локації</a></li>
        <li><a href="#actions">Дії</a></li>
        <li><a href="#contact">Зв'язок</a></li>
      </ul>
    </nav>
  </header>
  <main>
    <section class="hero" id="hero">
      <div class="container hero-grid">
        <div class="hero-content">
          ${context.topic !== 'default' ? `<span class="badge">${context.topic.charAt(0).toUpperCase() + context.topic.slice(1)} • ${context.location || 'Ваш регіон'}</span>` : ''}
          <h1>${tc.heroTitle}</h1>
          <p class="hero-desc">${tc.heroDesc}</p>
          <div class="hero-actions">
            ${actionsHtml}
          </div>
        </div>
        <div class="hero-visual">
          <div class="stats-preview">
            ${statsHtml}
          </div>
        </div>
      </div>
    </section>

    <section class="stats-section" id="overview">
      <div class="container">
        <header class="section-header">
          <h2>Ключові показники</h2>
          <p>Актуальні дані станом на ${new Date().toLocaleDateString('uk-UA')}</p>
        </header>
        <div class="stats-grid">
          ${statsHtml}
        </div>
      </div>
    </section>

    <section class="locations-section" id="locations">
      <div class="container">
        <header class="section-header">
          <h2>Моніторинг локацій</h2>
          <p>${tc.locations.length} об'єктів під спостереженням</p>
        </header>
        <div class="locations-grid">
          ${locationsHtml}
        </div>
      </div>
    </section>

    <section class="actions-section" id="actions">
      <div class="container">
        <header class="section-header">
          <h2>Що можна зробити</h2>
          <p>Оберіть дію для продовження</p>
        </header>
        <div class="actions-grid">
          ${actionsHtml}
        </div>
      </div>
    </section>

    <section class="contact-section" id="contact">
      <div class="container">
        <header class="section-header">
          <h2>Зворотний зв'язок</h2>
          <p>Маєте питання або пропозицію? Напишіть нам</p>
        </header>
        <form class="contact-form" id="contact-form">
          ${formFieldsHtml}
          <button type="submit" class="btn btn-primary btn-block">Надіслати</button>
        </form>
        <div class="form-status" id="form-status" aria-live="polite"></div>
      </div>
    </section>
  </main>
  <footer class="footer">
    <div class="container">
      <div class="footer-grid">
        <div><strong>${safeTitle}</strong><p>${tc.heroDesc}</p></div>
        <nav><h4>Розділи</h4><a href="#overview">Огляд</a><a href="#locations">Локації</a><a href="#actions">Дії</a><a href="#contact">Контакти</a></nav>
        <nav><h4>Дані</h4><a href="#">API</a><a href="#">Експорт</a><a href="#">Методологія</a><a href="#">FAQ</a></nav>
        <nav><h4>Проєкт</h4><a href="#">Про нас</a><a href="#">Партнери</a><a href="#">Кар'єра</a><a href="#">Контакти</a></nav>
      </div>
      <div class="footer-bottom">
        <p>© ${new Date().getFullYear()} ${safeTitle}. Дані оновлюються автоматично.</p>
      </div>
    </div>
  </footer>
  <script>${getLandingJS()}</script>
</body>
</html>`;
    } else if (isCalculator) {
      // Calculator App
      html = `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>${getCalculatorCSS()}</style>
</head>
<body>
  <div class="app-container">
    <header class="app-header">
      <h1>${safeTitle}</h1>
      <p class="subtitle">Швидкі розрахунки без зайвого шуму</p>
    </header>
    <main class="app-main">
      <section class="calc-section">
        <h2>Базовий калькулятор</h2>
        <div class="calc-grid">
          <div class="input-group"><label>Перше число</label><input type="number" id="num1" step="any" placeholder="0"></div>
          <div class="input-group"><label>Операція</label><select id="operator"><option value="+">+ Додавання</option><option value="-">- Віднімання</option><option value="*">× Множення</option><option value="/">÷ Ділення</option><option value="%">% Відсоток</option></select></div>
          <div class="input-group"><label>Друге число</label><input type="number" id="num2" step="any" placeholder="0"></div>
        </div>
        <button class="btn btn-primary btn-block" id="calc-btn">Порахувати</button>
        <div class="result-display" id="result" aria-live="polite"><span class="result-label">Результат:</span><strong class="result-value" id="result-value">—</strong></div>
      </section>

      <section class="calc-section">
        <h2>Відсотковий калькулятор</h2>
        <div class="calc-grid">
          <div class="input-group"><label>Базова сума</label><input type="number" id="base-amount" step="0.01" placeholder="1000"></div>
          <div class="input-group"><label>Відсоток</label><input type="number" id="percent" step="0.01" placeholder="15"></div>
        </div>
        <div class="calc-actions">
          <button class="btn btn-secondary" id="add-percent">Додати %</button>
          <button class="btn btn-secondary" id="sub-percent">Відняти %</button>
          <button class="btn btn-primary" id="calc-total">Розрахувати суму</button>
        </div>
        <div class="result-display" id="percent-result" aria-live="polite"><span class="result-label">Детально:</span><div class="result-details" id="percent-details">—</div></div>
      </section>

      <section class="calc-section">
        <h2>Кредитний калькулятор</h2>
        <div class="calc-grid">
          <div class="input-group"><label>Сума кредиту (₴)</label><input type="number" id="loan-amount" min="1000" step="1000" placeholder="100000"></div>
          <div class="input-group"><label>Річний %</label><input type="number" id="loan-rate" min="0.1" max="50" step="0.1" placeholder="12.5"></div>
          <div class="input-group"><label>Термін (місяців)</label><input type="number" id="loan-term" min="1" max="360" step="1" placeholder="24"></div>
        </div>
        <button class="btn btn-primary btn-block" id="loan-btn">Розрахувати графік</button>
        <div class="result-display" id="loan-result" aria-live="polite"></div>
      </section>
    </main>
    <footer class="app-footer">
      <p>© ${new Date().getFullYear()} ${safeTitle} — працює офлайн, без відстеження</p>
    </footer>
  </div>
  <script>${getCalculatorJS()}</script>
</body>
</html>`;
    } else if (isTodo) {
      // Todo App
      html = `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>${getTodoCSS()}</style>
</head>
<body>
  <div class="app-container">
    <header class="app-header">
      <h1>${safeTitle}</h1>
      <p class="subtitle">Організуй своє життя просто</p>
    </header>
    <main class="app-main">
      <form id="todo-form" class="todo-form">
        <input type="text" id="todo-input" placeholder="Що потрібно зробити?" autocomplete="off" required>
        <select id="todo-priority"><option value="low">🟢 Низький</option><option value="medium" selected>🟡 Середній</option><option value="high">🔴 Високий</option></select>
        <button type="submit" class="btn btn-primary">Додати</button>
      </form>
      <div class="todo-filters">
        <button class="filter-btn active" data-filter="all">Всі</button>
        <button class="filter-btn" data-filter="active">Активні</button>
        <button class="filter-btn" data-filter="completed">Виконані</button>
        <span class="todo-count" id="todo-count">0 задач</span>
      </div>
      <ul id="todo-list" class="todo-list"></ul>
      <div class="todo-actions">
        <button class="btn btn-ghost" id="clear-completed">Очистити виконані</button>
        <button class="btn btn-ghost" id="select-all">Вибрати всі</button>
      </div>
    </main>
    <footer class="app-footer">
      <p>Дані зберігаються в браузері · © ${new Date().getFullYear()} ${safeTitle}</p>
    </footer>
  </div>
  <script>${getTodoJS()}</script>
</body>
</html>`;
    } else if (isDashboard) {
      // Dashboard
      html = `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>${getDashboardCSS()}</style>
</head>
<body>
  <div class="dashboard">
    <aside class="sidebar">
      <div class="sidebar-header"><h2>${safeTitle}</h2></div>
      <nav class="sidebar-nav">
        <a href="#" class="nav-item active" data-view="overview"><span>📊</span> Огляд</a>
        <a href="#" class="nav-item" data-view="analytics"><span>📈</span> Аналітика</a>
        <a href="#" class="nav-item" data-view="users"><span>👥</span> Користувачі</a>
        <a href="#" class="nav-item" data-view="settings"><span>⚙️</span> Налаштування</a>
      </nav>
      <div class="sidebar-footer"><span class="version">v1.0.0</span></div>
    </aside>
    <main class="main-content">
      <header class="top-bar">
        <h1 id="view-title">Огляд</h1>
        <div class="top-actions"><button class="btn btn-primary" id="export-btn">Експорт даних</button></div>
      </header>
      <div class="metrics-grid" id="metrics-grid">
        <article class="metric-card"><header><span class="metric-icon">👥</span><span class="metric-name">Користувачі</span></header><div class="metric-value" id="metric-users">12,345</div><div class="metric-change positive">+12.5%</div></article>
        <article class="metric-card"><header><span class="metric-icon">💰</span><span class="metric-name">Виручка</span></header><div class="metric-value" id="metric-revenue">$89,420</div><div class="metric-change positive">+8.2%</div></article>
        <article class="metric-card"><header><span class="metric-icon">📦</span><span class="metric-name">Замовлення</span></header><div class="metric-value" id="metric-orders">1,234</div><div class="metric-change positive">+5.1%</div></article>
        <article class="metric-card"><header><span class="metric-icon">⚡</span><span class="metric-name">Конверсія</span></header><div class="metric-value" id="metric-conv">3.24%</div><div class="metric-change negative">-0.3%</div></article>
      </div>
      <section class="charts-section">
        <div class="chart-card"><h3>Трафік за тиждень</h3><canvas id="traffic-chart" width="400" height="200"></canvas></div>
        <div class="chart-card"><h3>Продажі за категоріями</h3><canvas id="sales-chart" width="400" height="200"></canvas></div>
      </section>
      <section class="table-section">
        <h3>Останні замовлення</h3>
        <div class="table-wrapper"><table id="orders-table"><thead><tr><th>ID</th><th>Клієнт</th><th>Сума</th><th>Статус</th><th>Дата</th></tr></thead><tbody></tbody></table></div>
      </section>
    </main>
  </div>
  <script>${getDashboardJS()}</script>
</body>
</html>`;
    } else if (isForm) {
      // Contact/Registration Form
      html = `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>${getFormCSS()}</style>
</head>
<body>
  <div class="form-container">
    <div class="form-card">
      <header class="form-header">
        <h1>${safeTitle}</h1>
        <p>Заповни форму нижче — ми зв'яжемось з тобою протягом години</p>
      </header>
      <form id="contact-form" class="form" novalidate>
        <div class="form-row">
          <div class="form-group"><label for="name">Ім'я *</label><input type="text" id="name" name="name" required autocomplete="name" placeholder="Твоє ім'я"></div>
          <div class="form-group"><label for="email">Email *</label><input type="email" id="email" name="email" required autocomplete="email" placeholder="tvoia@email.com"></div>
        </div>
        <div class="form-group"><label for="company">Компанія</label><input type="text" id="company" name="company" autocomplete="organization" placeholder="Назва компанії (опціонально)"></div>
        <div class="form-group"><label for="phone">Телефон</label><input type="tel" id="phone" name="phone" autocomplete="tel" placeholder="+380 XX XXX XX XX"></div>
        <div class="form-group"><label for="subject">Тема *</label><select id="subject" name="subject" required><option value="">Обери тему</option><option value="demo">Замовити демо</option><option value="pricing">Питання по цінах</option><option value="support">Технічна підтримка</option><option value="partnership">Партнерство</option><option value="other">Інше</option></select></div>
        <div class="form-group"><label for="message">Повідомлення *</label><textarea id="message" name="message" rows="5" required placeholder="Опиши своє запитання або задачу..."></textarea></div>
        <div class="form-group checkbox-group"><input type="checkbox" id="consent" name="consent" required><label for="consent">Згоден на обробку персональних даних згідно з <a href="#">Політикою конфіденційності</a> *</label></div>
        <div class="form-group checkbox-group"><input type="checkbox" id="newsletter" name="newsletter"><label for="newsletter">Отримувати корисні матеріали раз на тиждень</label></div>
        <button type="submit" class="btn btn-primary btn-block" id="submit-btn">Відправити</button>
      </form>
      <div class="form-status" id="form-status" aria-live="polite"></div>
      <div class="form-benefits">
        <div class="benefit"><span>🛡️</span> Безпечно</div>
        <div class="benefit"><span>⚡</span> Швидко</div>
        <div class="benefit"><span>🤝</span> Надійно</div>
      </div>
    </div>
  </div>
  <script>${getFormJS()}</script>
</body>
</html>`;
    } else if (isBlog) {
      // Blog/Article Page
      html = `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>${getBlogCSS()}</style>
</head>
<body>
  <a href="#main" class="skip-link">Перейти до контенту</a>
  <header class="site-header">
    <div class="container">
      <a href="/" class="site-logo">${safeTitle}</a>
      <nav class="site-nav"><a href="/">Головна</a><a href="/category/tech">Технології</a><a href="/category/business">Бізнес</a><a href="/about">Про нас</a></nav>
    </div>
  </header>
  <main id="main" class="container">
    <article class="article">
      <header class="article-header">
        <span class="article-category">Технології</span>
        <h1 class="article-title">${safeTitle}: Посібник для початківців</h1>
        <div class="article-meta"><span class="author">Автор: Команда ${safeTitle}</span><time datetime="${new Date().toISOString().split('T')[0]}">${new Date().toLocaleDateString('uk-UA', {year:'numeric',month:'long',day:'numeric'})}</time><span class="read-time">⏱ 8 хв читання</span></div>
      </header>
      <figure class="article-hero"><div class="hero-placeholder">🖼️ Головне зображення статті</div></figure>
      <div class="article-content">
        <p class="lead"><strong>${safeTitle}</strong> — це сучасний підхід до вирішення типових задач. У цій статті ми розберемо ключові концепції, переваги та практичні приклади використання.</p>
        <h2>Чому це важливо?</h2>
        <p>Сучасний світ вимагає швидкості та ефективності. Традиційні методи часто не справляються з обсягами даних та складністю процесів. ${safeTitle} дає інструменти для автоматизації рутини.</p>
        <h2>Основні переваги</h2>
        <ul><li><strong>Швидкість</strong> — розгортання за хвилини, не дні</li><li><strong>Масштабованість</strong> — росте разом з твоїм бізнесом</li><li><strong>Надійність</strong> — 99.9% uptime гарантовано</li><li><strong>Простота</strong> — інтуїтивний інтерфейс без навчання</li></ul>
        <h2>Як почати</h2>
        <ol><li>Зареєструйся безкоштовно</li><li>Створи перший проект</li><li>Налаштуй інтеграції</li><li>Запроси команду</li><li>Почни автоматизувати</li></ol>
        <blockquote>"Найкращі інструменти — це ті, які стають невидимими у роботі. Ти просто робиш свою справу."</blockquote>
        <h2>Поширені помилки</h2>
        <p>Уникай: надмірного ускладнення на старті, ігнорування документації, відкладання тестування.</p>
        <h2>Висновок</h2>
        <p>${safeTitle} — це не просто інструмент, це нова парадигма роботи. Спробуй сьогодні і побачиш різницю завтра.</p>
      </div>
      <footer class="article-footer">
        <div class="tags">Теги: <a href="#">${safeTitle.toLowerCase()}</a>, <a href="#">автоматизація</a>, <a href="#">продуктивність</a>, <a href="#">сааs</a></div>
        <div class="share">Поділитися: <a href="#">Twitter</a> <a href="#">LinkedIn</a> <a href="#">Telegram</a> <a href="#">Email</a></div>
      </footer>
    </article>
    <section class="newsletter">
      <h3>Отримуй найкращі статті раз на тиждень</h3>
      <form id="newsletter-form"><input type="email" placeholder="твій@email.com" required><button type="submit" class="btn btn-primary">Підписатися</button></form>
    </section>
  </main>
  <footer class="site-footer"><div class="container"><p>© ${new Date().getFullYear()} ${safeTitle}. Усі права захищено.</p></div></footer>
  <script>${getBlogJS()}</script>
</body>
</html>`;
    } else if (isShop) {
      // E-commerce Product Page
      html = `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>${getShopCSS()}</style>
</head>
<body>
  <header class="shop-header"><div class="container"><a href="/" class="logo">${safeTitle}</a><nav><a href="/">Каталог</a><a href="/cart">Кошик (<span id="cart-count">0</span>)</a></nav></div></header>
  <main class="container">
    <div class="product-page">
      <div class="product-gallery"><div class="main-image" id="main-image">🖼️ Головне фото товару</div><div class="thumbnails" id="thumbnails"></div></div>
      <div class="product-info">
        <span class="product-category">Категорія: Електроніка</span>
        <h1 id="product-title">${safeTitle} — Преміум версія</h1>
        <div class="rating">⭐⭐⭐⭐⭐ <span>(128 відгуків)</span></div>
        <div class="price-block"><span class="current-price" id="current-price">₴12,999</span><span class="old-price">₴15,999</span><span class="discount">-19%</span></div>
        <div class="description"><p>Сучасний пристрій нового покоління з покращеними характеристиками. Ідеально підходить для професійної роботи та розваг.</p></div>
        <div class="options">
          <div class="option-group"><label>Колір</label><div class="color-options" id="color-options"><button class="color-btn active" data-color="black">⚫ Чорний</button><button class="color-btn" data-color="silver">⚪ Срібний</button><button class="color-btn" data-color="blue">🔵 Синій</button></div></div>
          <div class="option-group"><label>Об'єм пам'яті</label><div class="storage-options" id="storage-options"><button class="storage-btn" data-storage="128">128 ГБ</button><button class="storage-btn active" data-storage="256">256 ГБ</button><button class="storage-btn" data-storage="512">512 ГБ</button></div></div>
        </div>
        <div class="quantity"><label>Кількість</label><div class="qty-selector"><button class="qty-btn" id="qty-minus">-</button><input type="number" id="quantity" value="1" min="1" max="10"><button class="qty-btn" id="qty-plus">+</button></div></div>
        <div class="actions"><button class="btn btn-primary btn-lg" id="buy-now">Купити зараз</button><button class="btn btn-secondary btn-lg" id="add-to-cart">У кошик</button></div>
        <div class="features-list"><div class="feature-item"><span>🚚</span> Безкоштовна доставка</div><div class="feature-item"><span>🔄</span> 14 днів на повернення</div><div class="feature-item"><span>🛡️</span> 2 роки гарантії</div><div class="feature-item"><span>💳</span> Розстрочка 0%</div></div>
      </div>
    </div>
    <section class="related-products"><h2>Також можете сподобатися</h2><div class="products-grid" id="related-grid"></div></section>
  </main>
  <footer class="shop-footer"><div class="container"><p>© ${new Date().getFullYear()} ${safeTitle}. Усі права захищено.</p></div></footer>
  <script>${getShopJS()}</script>
</body>
</html>`;
    } else if (isPortfolio) {
      // Portfolio
      html = `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>${getPortfolioCSS()}</style>
</head>
<body>
  <header class="portfolio-header"><div class="container"><nav><a href="#work">Проекти</a><a href="#about">Про мене</a><a href="#contact">Контакти</a></nav></div></header>
  <main>
    <section class="hero-portfolio" id="home"><div class="container"><h1>${safeTitle}</h1><p class="tagline">Frontend Developer & UI Designer</p><p class="bio">Створюю швидкі, доступні та красиві веб-додатки. 5+ років досвіду. React, TypeScript, Node.js.</p><div class="hero-actions"><a href="#work" class="btn btn-primary">Переглянути проекти</a><a href="#contact" class="btn btn-outline">Зв'язатися</a></div><div class="skills">JavaScript · TypeScript · React · Vue · Node.js · CSS · Figma · Git</div></div></section>
    <section class="portfolio-section" id="work"><div class="container"><h2>Обрані проекти</h2><div class="projects-grid" id="projects-grid"></div></div></section>
    <section class="about-section" id="about"><div class="container"><h2>Про мене</h2><div class="about-grid"><div class="about-text"><p>Привіт! Я розробник з pasaronням до чистого коду та гарного UX. Працював зі стартапами, агентствами та ентерпрайз-компаніями по всьому світу.</p><p>Моя філософія: код має бути читабельним, тестованим та масштабованим. UI — інтуїтивним, доступним та приємним.</p><h3>Досвід</h3><ul><li>Senior Frontend Developer @ TechCorp (2022 — нині)</li><li>Frontend Lead @ StartupXYZ (2020 — 2022)</li><li>Fullstack Developer @ AgencyPro (2018 — 2020)</li></ul></div><div class="about-stats"><div class="stat"><strong>50+</strong><span>Проектів</span></div><div class="stat"><strong>30+</strong><span>Задоволених клієнтів</span></div><div class="stat"><strong>5</strong><span>Років досвіду</span></div><div class="stat"><strong>100%</strong><span>Вчасне доставлення</span></div></div></div></section>
    <section class="contact-section" id="contact"><div class="container"><h2>Давайте співпрацювати</h2><p>Відкритий для нових проектів та цікавих викликів.</p><form id="contact-form"><div class="form-row"><input type="text" placeholder="Твоє ім'я" required><input type="email" placeholder="Email" required></div><textarea placeholder="Деталі проекту..." rows="5" required></textarea><button type="submit" class="btn btn-primary">Надіслати повідомлення</button></form></div></section>
  </main>
  <footer class="portfolio-footer"><div class="container"><p>© ${new Date().getFullYear()} ${safeTitle}. Зроблено з ❤️ та кодом.</p><nav><a href="#">GitHub</a><a href="#">LinkedIn</a><a href="#">Twitter</a><a href="#">Email</a></nav></div></footer>
  <script>${getPortfolioJS()}</script>
</body>
</html>`;
    } else {
      // Generic Modern Web App
      html = `<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${safeTitle}</title>
  <style>${getGenericCSS()}</style>
</head>
<body>
  <div class="app">
    <header class="app-header"><div class="container"><strong class="app-title">${safeTitle}</strong><nav><a href="#features">Можливості</a><a href="#about">Про проєкт</a><a href="#contact">Контакти</a></nav></div></header>
    <main>
      <section class="hero-section" id="hero"><div class="container"><h1>Ласкаво просимо до ${safeTitle}</h1><p class="hero-description">Цей проєкт згенерований автоматично на основі твого опису. Тут працює повноцінний веб-додаток з інтерактивністю.</p><div class="hero-actions"><button class="btn btn-primary" id="demo-btn">Спробувати демо</button><button class="btn btn-secondary" id="code-btn">Показати код</button></div></div></section>
      <section class="features-section" id="features"><div class="container"><h2>Що це вміє</h2><div class="features-grid"><article class="feature"><div class="icon">⚡</div><h3>Інтерактивність</h3><p>Реальні кнопки, форми, стан — все працює в браузері без бекенду.</p></article><article class="feature"><div class="icon">💾</div><h3>LocalStorage</h3><p>Дані зберігаються в браузері і виживають після перезавантаження.</p></article><article class="feature"><div class="icon">🎨</div><h3>Адаптивний дизайн</h3><p>Працює на мобільних, планшетах та десктопах однаково добре.</p></article><article class="feature"><div class="icon">🌙</div><h3>Темна/світла тема</h3><p>Автоматичне переключення за системними налаштуваннями.</p></article></div></div></section>
      <section class="demo-section" id="demo"><div class="container"><h2>Інтерактивна демо</h2><div class="demo-grid"><div class="demo-card"><h3>Лічильник</h3><div class="counter"><span id="count">0</span></div><div class="counter-controls"><button id="inc">+1</button><button id="dec">-1</button><button id="reset">Скинути</button></div></div><div class="demo-card"><h3>Todo список</h3><form id="demo-todo-form"><input type="text" placeholder="Додати задачу..." required><button type="submit">Додати</button></form><ul id="demo-todo-list"></ul></div><div class="demo-card"><h3>Кольорова палітра</h3><div class="palette" id="palette"></div><p class="palette-hint">Клікни на колір, щоб скопіювати HEX</p></div></div></div></section>
      <section class="about-section" id="about"><div class="container"><h2>Про цей проєкт</h2><p>Згенерований ${new Date().toLocaleString('uk-UA')} на основі запиту: <em>${escapeHtml(prompt)}</em></p><div class="tech-stack"><h3>Технології</h3><div class="stack-tags"><span>HTML5</span><span>CSS3 (Custom Properties)</span><span>Vanilla JS (ES6+)</span><span>LocalStorage API</span><span>IntersectionObserver</span><span>CSS Grid/Flexbox</span></div></div></div></section>
    </main>
    <footer class="app-footer"><div class="container"><p>© ${new Date().getFullYear()} ${safeTitle} — Згенеровано AI Architector</p></div></footer>
  </div>
  <script>${getGenericJS()}</script>
</body>
</html>`;
    }

    return html;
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
 * Завдання: ${escapeJavaString(prompt)}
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
        resultLabel.setText("Результат з'явиться тут");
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
      description = "Виводить числа від 1 до N.";
      implementation = `def main() -> None:
    import sys
    values = sys.argv[1:]
    if len(values) < 1:
        values = sys.stdin.read().split()
    if not values:
        print("Вкажіть число: python main.py 10")
        return
    try:
        n = int(values[0])
        if n < 1:
            print("Число має бути додатним")
            return
        print(", ".join(str(i) for i in range(1, n + 1)))
    except ValueError:
        print("Введіть ціле число")`;
    } else if (kind === "game") {
      description = "Міні-гра 2048 в консолі.";
      implementation = `def main() -> None:
    print("Гра 2048 у консолі не реалізована у цьому шаблоні.")
    print("Використовуйте Web-версію для гри.")`;
    } else {
      description = "Базовий шаблон Python-додатку.";
      implementation = `def main() -> None:
    print("Привіт! Це згенерований Python-застосунок.")
    print("Ваше завдання: ${safePrompt}")`;
    }

    return `#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
${escapeHtml(title)}
${description}

Завдання: ${safePrompt}
"""
import sys

${implementation}


if __name__ == "__main__":
    main()
`;
  }

  function detectTaskKind(text) {
    const t = String(text || "").toLowerCase();
    if (/2048|мінігра|mini.?game|гра\b|game/i.test(t)) return "game";
    if (/лендинг|landing|saas|лендінг/i.test(t)) return "landing";
    if (/калькулятор|calculator/i.test(t)) return "calculator";
    if (/telegram|телеграм|бот|bot/i.test(t)) return "telegram";
    if (/прост|primal|prime/i.test(t)) return "prime";
    if (/факторіал|factorial/i.test(t)) return "factorial";
    if (/парн|even/i.test(t)) return "even";
    if (/від 1 до n|послідовн|числа від 1|чисел від 1|count|range|цикл/i.test(t)) return "count";
    if (/сум(а|и)|підсум|sum/i.test(t)) return "sum";
    if (/квадрат|square/i.test(t)) return "square";
    if (/відсот|процент|кредит|interest|compound/i.test(t)) return "percent";
    if (/привіт|hello|greeting/i.test(t)) return "greeting";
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
      .replace(/\\s+/g, " ")
      .trim()
      .slice(0, 60);
    return cleaned || "AI Застосунок";
  }

  function sanitizeComment(value) {
    return String(value || "")
      .replace(/\\*\\//g, "* /")
      .replace(/[\r\n]+/g, " ")
      .trim()
      .slice(0, 280);
  }

  function escapeHtml(value) {
    return String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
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
      .replace(/"""/g, '\\"\\"\\"')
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

  function setupHistory() {
    state.history = readHistory();
    renderHistory();

    safeAddEventListener(elements.clearHistoryButton, "click", () => {
      if (!state.history.length) return;
      if (!window.confirm("Видалити всі збережені проєкти з історії?")) return;
      state.history = [];
      persistHistory();
      renderHistory();
      showToast("Історію проєктів очищено", "success");
      log("[HISTORY] Усі проєкти видалено.");
    });
  }

  function setupConsole() {
    const consoleEl = document.getElementById("console-log");
    if (!consoleEl) return;
    const originalLog = console.log.bind(console);
    const originalError = console.error.bind(console);
    const originalWarn = console.warn.bind(console);
    const originalInfo = console.info.bind(console);

    console.log = (...args) => {
      originalLog(...args);
      try {
        const line = document.createElement("div");
        line.textContent = args.map(a => typeof a === "object" ? JSON.stringify(a) : String(a)).join(" ");
        line.style.color = "var(--muted)";
        consoleEl.appendChild(line);
        consoleEl.scrollTop = consoleEl.scrollHeight;
      } catch (err) {
        console.warn("Console UI log failed:", err);
      }
    };
    console.error = (...args) => {
      originalError(...args);
      try {
        const line = document.createElement("div");
        line.textContent = "[ERROR] " + args.map(a => typeof a === "object" ? JSON.stringify(a) : String(a)).join(" ");
        line.style.color = "var(--accent-red, #ef4444)";
        consoleEl.appendChild(line);
        consoleEl.scrollTop = consoleEl.scrollHeight;
      } catch (err) {
        console.warn("Console UI error failed:", err);
      }
    };
    console.warn = (...args) => {
      originalWarn(...args);
      try {
        const line = document.createElement("div");
        line.textContent = "[WARN] " + args.map(a => typeof a === "object" ? JSON.stringify(a) : String(a)).join(" ");
        line.style.color = "var(--accent-yellow, #f59e0b)";
        consoleEl.appendChild(line);
        consoleEl.scrollTop = consoleEl.scrollHeight;
      } catch (err) {
        console.warn("Console UI warn failed:", err);
      }
    };
    console.info = (...args) => {
      originalInfo(...args);
      try {
        const line = document.createElement("div");
        line.textContent = "[INFO] " + args.map(a => typeof a === "object" ? JSON.stringify(a) : String(a)).join(" ");
        line.style.color = "var(--accent-blue, #3b82f6)";
        consoleEl.appendChild(line);
        consoleEl.scrollTop = consoleEl.scrollHeight;
      } catch (err) {
        console.warn("Console UI info failed:", err);
      }
    };
  }

  function setupNativeApp() {
    if (!window.AndroidInterface) return;
    elements.generateButton.addEventListener("click", () => {
      const prompt = elements.promptInput.value.trim();
      if (!prompt) return;
      window.AndroidInterface.onGenerate(prompt, state.mode, state.appName);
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
      empty.textContent = "Тут поки немає результатів. Останні 10 запитів автоматично з'являться тут після генерації.";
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

  function log(message, type = "info") {
    const consoleEl = document.getElementById("console-log");
    if (!consoleEl) {
      console[type === "error" ? "error" : type === "warn" ? "warn" : "log"](message);
      return;
    }
    const line = document.createElement("div");
    const prefix = type === "error" ? "[ERROR] " : type === "warn" ? "[WARN] " : type === "success" ? "[OK] " : "[LOG] ";
    line.textContent = prefix + message;
    line.style.color = type === "error" ? "var(--accent-red, #ef4444)" : 
                       type === "warn" ? "var(--accent-yellow, #f59e0b)" : 
                       type === "success" ? "var(--accent-green, #22c55e)" : 
                       "var(--muted)";
    consoleEl.appendChild(line);
    consoleEl.scrollTop = consoleEl.scrollHeight;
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
      // Restore local model config first (takes priority)
      const localRaw = sessionStorage.getItem(STORAGE_KEYS.localModel);
      if (localRaw) {
        const parsed = JSON.parse(localRaw);
        if (parsed && typeof parsed.baseUrl === "string" && typeof parsed.model === "string") {
          state.localModelConfig = {
            provider: "custom",
            baseUrl: parsed.baseUrl,
            model: parsed.model,
            apiKey: "local"
          };
        }
      }
    } catch (error) {
      console.warn("Не вдалося відновити локальну AI-конфігурацію:", error);
      sessionStorage.removeItem(STORAGE_KEYS.localModel);
    }

    // Restore Gemini API key from localStorage (persists across sessions)
    // Also check window.AI_AUTHOR_CONFIG as fallback (set at top of index.html)
    try {
      const geminiKey = localStorage.getItem(STORAGE_KEYS.nvidiaNimKey);
      if (geminiKey) {
        state.nvidiaNimKey = geminiKey;
        console.log("[Gemini] Ключ відновлено з localStorage.");
      } else if (window.AI_AUTHOR_CONFIG?.apiKey && window.AI_AUTHOR_CONFIG.apiKey !== "ВСТАВ_КЛЮЧ_GEMINI_СЮДИ") {
        state.nvidiaNimKey = window.AI_AUTHOR_CONFIG.apiKey;
        console.log("[Gemini] Ключ відновлено з конфігурації автора (index.html).");
      }
    } catch (error) {
      console.warn("Не вдалося відновити Gemini ключ:", error);
      localStorage.removeItem(STORAGE_KEYS.nvidiaNimKey);
    }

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

    // Restore Gemini proxy URL from AI_AUTHOR_CONFIG (index.html)
    try {
      if (window.AI_AUTHOR_CONFIG?.proxyUrl && window.AI_AUTHOR_CONFIG?.model && !state.apiConfig) {
        state.apiConfig = {
          provider: window.AI_AUTHOR_CONFIG.provider || "gemini",
          proxyUrl: window.AI_AUTHOR_CONFIG.proxyUrl,
          model: window.AI_AUTHOR_CONFIG.model,
          apiKey: ""
        };
        console.log("[Gemini Proxy] Конфігурацію відновлено з AI_AUTHOR_CONFIG.");
      }
    } catch (error) {
      console.warn("Не вдалося відновити Gemini проксі конфігурацію:", error);
    }
  }

  restoreSessionApiConfig();

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
})();
