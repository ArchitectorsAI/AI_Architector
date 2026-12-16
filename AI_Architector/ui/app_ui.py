# -*- coding: utf-8 -*-
import queue
import re
import shutil
import threading
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image

from ai.local_model_client import local_model
from ai.ollama_manager import ollama_manager
from ai.web_generator import generate_web_code
from analytics.metrics import analytics
from backup.backup_manager import backup_manager
from cache.cache_manager import cache_manager
from core.paths import WEB_WORKSPACE
from core.presets import QUICK_PRESETS
from core.session_history import session_history
from database.db_manager import db
from generators.apk_generator import apk_generator
from generators.name_generator import name_generator
from language.lang_manager import lang_manager
from security.code_executor import code_executor
from ui.enhancements import Tooltip, install_hover_animations


class AIArchitectorApp(ctk.CTk):

    def __init__(self, master=None):
        # ``CTk`` is a top-level Tk window. CustomTkinter 6.x rejects the
        # ``master`` keyword, so keep the optional argument only for backwards
        # compatibility with older integrations and never forward it.
        super().__init__()
        self._external_master = master

        # Tk may ignore ``state('zoomed')`` while the window is still withdrawn.
        # Apply it on the first event-loop tick and keep a deterministic fallback.
        self.after(0, self._maximize_window)

        # Завантажуємо збережену тему з кешу або ставимо Light за замовчуванням
        self.current_theme = cache_manager.get("current_theme") or "Light"
        self.active_tab_index = 0
        self.showing_history = False
        self.showing_languages = False  # Стан для висувного меню мов
        self.last_generated_path = None
        self.current_action_state = "ready"

        # Параметри APK, які задає користувач (зберігаються при перебудові інтерфейсу)
        self.selected_icon_path = None   # файл іконки, який обрав користувач
        self.saved_app_name = ""         # введена назва додатка
        self.building_apk = False        # іде збірка APK у фоновому потоці
        self._mit_queue = queue.Queue()  # повідомлення від фонового потоку до інтерфейсу
        self.building_py = False         # іде генерація Python-коду у фоновому потоці
        self._py_queue = queue.Queue()   # повідомлення від потоку генерації Python
        self.building_web = False        # іде генерація Web-проєкту у фоновому потоці
        self._web_queue = queue.Queue()  # повідомлення від потоку генерації Web
        self._copy_feedback_jobs = {}    # короткий стан "Скопійовано!" для кожної кнопки
        self._copy_feedback_defaults = {}
        self._python_editor_has_code = False
        self._web_editor_has_code = False
        self._icon_refresh_job = None    # відкладене оновлення перегляду іконки
        self._icon_preview_img = None

        # Опитування стану ШІ у фоні (сервер Ollama піднімається не миттєво)
        self._status_result = None
        self._status_polling = False
        self._status_stop_event = threading.Event()
        self._closing = False
        self._status_pulse_job = None
        self._tooltips = []

        # Виконання згенерованого Python-коду відбувається поза потоком інтерфейсу.
        self._exec_queue = queue.Queue()
        self._executing_py = False

        ctk.set_appearance_mode(self.current_theme)
        ctk.set_default_color_theme("blue")

        self.title("AI Architector — Professional Workspace")
        self.minsize(960, 680)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_splash_screen()

    def _maximize_window(self):
        try:
            self.state("zoomed")
            self.update_idletasks()
            if self.state() == "zoomed":
                return
        except Exception:
            pass
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        self.geometry(f"{screen_width}x{screen_height}+0+0")

    def _build_splash_screen(self):
        t = lang_manager.get_dict()

        if self.current_theme == "Dark":
            splash_bg = "#0B0F19"
            card_bg = "#1E293B"
            border_col = "#334155"
        else:
            splash_bg = "#F4F7FC"
            card_bg = "#FFFFFF"
            border_col = "#E2E8F0"

        self.configure(fg_color=splash_bg)
        self.splash_frame = ctk.CTkFrame(self, fg_color=splash_bg)
        self.splash_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        center_frame = ctk.CTkFrame(
            self.splash_frame,
            width=480,
            height=320,
            corner_radius=16,
            fg_color=card_bg,
            border_width=1,
            border_color=border_col,
        )
        center_frame.place(relx=0.5, rely=0.5, anchor="center")
        center_frame.grid_propagate(False)

        content = ctk.CTkFrame(center_frame, fg_color="transparent")
        content.place(relx=0.5, rely=0.5, anchor="center")

        assets_dir = Path(__file__).resolve().parent.parent / "assets"
        logo_path = None
        for ext in [".png", ".jpg", ".jpeg"]:
            p = assets_dir / f"logo{ext}"
            if p.exists():
                logo_path = p
                break

        if logo_path and logo_path.exists():
            try:
                pil_img = Image.open(logo_path)
                logo_img = ctk.CTkImage(
                    light_image=pil_img, dark_image=pil_img, size=(52, 52)
                )
                lbl_logo = ctk.CTkLabel(content, image=logo_img, text="")
                lbl_logo.pack(pady=(10, 8))
            except Exception:
                pass

        lbl_title = ctk.CTkLabel(
            content,
            text="AI Architector",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color="#2563EB",
        )
        lbl_title.pack(pady=2)

        lbl_sub = ctk.CTkLabel(
            content,
            text=t["splash_sub"],
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#94A3B8" if self.current_theme == "Dark" else "#64748B",
        )
        lbl_sub.pack(pady=(0, 25))

        self.progressbar = ctk.CTkProgressBar(
            content, width=340, height=6, mode="indeterminate", progress_color="#2563EB"
        )
        self.progressbar.pack(pady=10)
        self.progressbar.start()

        self.after(2500, self._launch_main_workspace)

    def _launch_main_workspace(self):
        if self._closing:
            return
        if hasattr(self, "splash_frame"):
            self.splash_frame.destroy()

        self._apply_theme_colors()
        self._build_ui()
        self._check_model_status()
        self.update_texts()
        self._start_status_polling()
        self._maximize_window()
        self.after(120, self._maximize_window)

    def _apply_theme_colors(self):
        if self.current_theme == "Light":
            self.bg_color = "#F4F7FC"
            self.card_color = "#FFFFFF"
            self.text_primary = "#111827"
            self.text_secondary = "#64748B"
            self.border_color = "#E2E8F0"
            self.console_bg = "#F8FAFC"
            self.console_fg = "#0F172A"
            self.editor_bg = "#FFFFFF"
            self.editor_fg = "#0F172A"
        else:
            self.bg_color = "#0B0F19"
            self.card_color = "#1E293B"
            self.text_primary = "#F8FAFC"
            self.text_secondary = "#94A3B8"
            self.border_color = "#334155"
            self.console_bg = "#020617"
            self.console_fg = "#38BDF8"
            self.editor_bg = "#0F172A"
            self.editor_fg = "#38BDF8"

    def _tr(self, key, uk, en=None):
        """Переклад нових написів: зі словника мов, а якщо там ключа немає — українською/англійською."""
        t = lang_manager.get_dict()
        if t and key in t:
            return t[key]
        if en is not None and getattr(lang_manager, "current_lang", "uk") != "uk":
            return en
        return uk

    def _tr_fmt(self, key, uk, en=None, **kwargs):
        """Як _tr, але з підстановкою {полів}; при помилці у перекладі бере українській шаблон."""
        text = self._tr(key, uk, en)
        try:
            return text.format(**kwargs)
        except Exception:
            try:
                return uk.format(**kwargs)
            except Exception:
                return text

    def _enable_text_paste(self, widget):
        def select_all(event):
            widget.tag_add("sel", "1.0", "end")
            return "break"

        def copy_handler(event):
            try:
                text = widget.get("sel.first", "sel.last")
                self.clipboard_clear()
                self.clipboard_append(text)
            except Exception:
                pass
            return "break"

        def cut_handler(event):
            try:
                text = widget.get("sel.first", "sel.last")
                self.clipboard_clear()
                self.clipboard_append(text)
                widget.delete("sel.first", "sel.last")
            except Exception:
                pass
            return "break"

        def paste_handler(event):
            try:
                text = self.clipboard_get()
                try:
                    widget.delete("sel.first", "sel.last")
                except Exception:
                    pass
                widget.insert("insert", text)
            except Exception:
                pass
            return "break"

        widget.bind("<Control-a>", select_all)
        widget.bind("<Control-A>", select_all)
        widget.bind("<Control-c>", copy_handler)
        widget.bind("<Control-C>", copy_handler)
        widget.bind("<Control-x>", cut_handler)
        widget.bind("<Control-X>", cut_handler)
        widget.bind("<Control-v>", paste_handler)
        widget.bind("<Control-V>", paste_handler)

    def _build_ui(self):
        t = lang_manager.get_dict()
        self.configure(fg_color=self.bg_color)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR ---
        self.sidebar = ctk.CTkFrame(
            self,
            width=300,
            corner_radius=0,
            fg_color=self.card_color,
            border_width=1,
            border_color=self.border_color,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(2, weight=1)

        brand_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand_frame.grid(row=0, column=0, padx=20, pady=20, sticky="ew")

        assets_dir = Path(__file__).resolve().parent.parent / "assets"
        logo_path = None
        for ext in [".png", ".jpg", ".jpeg"]:
            p = assets_dir / f"logo{ext}"
            if p.exists():
                logo_path = p
                break

        if logo_path and logo_path.exists():
            try:
                pil_img = Image.open(logo_path)
                logo_img = ctk.CTkImage(
                    light_image=pil_img, dark_image=pil_img, size=(38, 38)
                )
                self.logo_icon_lbl = ctk.CTkLabel(brand_frame, image=logo_img, text="")
                self.logo_icon_lbl.pack(anchor="w", pady=(0, 5))
            except Exception:
                pass

        self.title_label = ctk.CTkLabel(
            brand_frame,
            text="AI Architector",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color="#2563EB",
        )
        self.title_label.pack(anchor="w")

        self.sub_label = ctk.CTkLabel(
            brand_frame,
            text="Commercial Workspace",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=self.text_secondary,
        )
        self.sub_label.pack(anchor="w")

        self.sidebar_header_lbl = ctk.CTkLabel(
            self.sidebar,
            text=t["assistants_header"],
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=self.text_secondary,
        )
        self.sidebar_header_lbl.grid(row=1, column=0, padx=20, sticky="w", pady=(5, 0))

        self.sidebar_content_frame = ctk.CTkFrame(
            self.sidebar, fg_color="transparent"
        )
        self.sidebar_content_frame.grid(
            row=2, column=0, sticky="nsew", padx=10, pady=5
        )
        self.sidebar_content_frame.grid_columnconfigure(0, weight=1)
        self.sidebar_content_frame.grid_rowconfigure(0, weight=1)

        self._render_sidebar_mode()

        bottom_actions_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom_actions_frame.grid(row=3, column=0, padx=15, pady=10, sticky="ew")
        bottom_actions_frame.grid_columnconfigure(0, weight=1)

        self.btn_toggle_history = ctk.CTkButton(
            bottom_actions_frame,
            text=t["btn_show_history"],
            command=self.toggle_history_sidebar,
            height=38,
            corner_radius=8,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.btn_toggle_history.pack(fill="x", pady=3)

        self.btn_backup_sys = ctk.CTkButton(
            bottom_actions_frame,
            text=t["btn_backup"],
            command=self._create_backup_action,
            height=34,
            corner_radius=8,
            fg_color="#0D9488",
            hover_color="#0F766E",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=11, weight="bold"),
        )
        self.btn_backup_sys.pack(fill="x", pady=3)

        self.theme_toggle_btn = ctk.CTkButton(
            bottom_actions_frame,
            text=t["theme_btn"],
            command=self.toggle_theme,
            height=32,
            fg_color="#334155" if self.current_theme == "Dark" else "#E2E8F0",
            text_color=self.text_primary,
            hover_color="#475569",
            font=ctk.CTkFont(size=11, weight="bold"),
        )
        self.theme_toggle_btn.pack(fill="x", pady=2)

        self.btn_toggle_lang_menu = ctk.CTkButton(
            bottom_actions_frame,
            text=t.get("btn_languages_menu", "Мова / Language"),
            command=self.toggle_languages_sidebar,
            height=32,
            fg_color="#334155" if self.current_theme == "Dark" else "#E2E8F0",
            text_color=self.text_primary,
            hover_color="#475569",
            font=ctk.CTkFont(size=11, weight="bold"),
        )
        self.btn_toggle_lang_menu.pack(fill="x", pady=2)

        # --- MAIN AREA ---
        self.main_area = ctk.CTkFrame(
            self, corner_radius=0, fg_color="transparent"
        )
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=25, pady=25)
        self.main_area.grid_rowconfigure(2, weight=1)
        self.main_area.grid_columnconfigure(0, weight=1)

        status_card = ctk.CTkFrame(
            self.main_area,
            corner_radius=8,
            fg_color=self.card_color,
            border_width=1,
            border_color=self.border_color,
        )
        status_card.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        status_card.grid_columnconfigure(1, weight=1)

        self.model_status_dot = ctk.CTkLabel(
            status_card,
            text="●",
            width=20,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#D97706",
        )
        self.model_status_dot.grid(row=0, column=0, sticky="w", padx=(15, 4), pady=8)

        self.model_status_lbl = ctk.CTkLabel(
            status_card, text="", font=ctk.CTkFont(size=12)
        )
        self.model_status_lbl.grid(row=0, column=1, sticky="w", pady=8)

        self.action_status_lbl = ctk.CTkLabel(
            status_card,
            text=t["status_ready"],
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#059669",
        )
        self.action_status_lbl.grid(row=0, column=2, sticky="e", padx=15, pady=8)

        presets_card = ctk.CTkFrame(
            self.main_area,
            corner_radius=10,
            fg_color=self.card_color,
            border_width=1,
            border_color=self.border_color,
        )
        presets_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        presets_card.grid_columnconfigure((1, 2, 3, 4, 5), weight=1)

        presets_title = ctk.CTkLabel(
            presets_card,
            text=self._tr("quick_presets_title", "QUICK PRESETS", "QUICK PRESETS"),
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=self.text_secondary,
        )
        presets_title.grid(row=0, column=0, rowspan=2, sticky="w", padx=(14, 10), pady=8)

        self._preset_buttons = []
        self._active_preset_key = None
        for column, preset in enumerate(QUICK_PRESETS, start=1):
            preset_button = ctk.CTkButton(
                presets_card,
                text=self._tr(f"preset_{preset.key}", preset.label, preset.label_en),
                command=lambda p=preset: self._apply_quick_preset(p),
                height=32,
                corner_radius=7,
                fg_color="#0F172A",
                hover_color="#0F172A",
                text_color="#FFFFFF",
                border_width=2,
                border_color=self.border_color,
                font=ctk.CTkFont(size=10, weight="bold"),
            )
            # Store preset key for active state tracking
            preset_button._preset_key = preset.key
            preset_button.grid(row=0, column=column, sticky="ew", padx=(0, 5), pady=(7, 2))
            self._preset_buttons.append(preset_button)

        presets_hint = ctk.CTkLabel(
            presets_card,
            text=self._tr(
                "quick_presets_hint",
                "1 клік → підставити шаблон у поле завдання",
                "1 click → fill template into task field",
            ),
            font=ctk.CTkFont(size=9),
            text_color=self.text_secondary,
        )
        presets_hint.grid(row=1, column=1, columnspan=5, sticky="w", padx=(0, 8), pady=(0, 7))

        self.tabview = ctk.CTkTabview(
            self.main_area,
            corner_radius=12,
            fg_color=self.card_color,
            segmented_button_fg_color=self.border_color,
            segmented_button_selected_color="#2563EB",
            segmented_button_unselected_color=self.bg_color,
            # Disable hover visually by making hover colors identical to normal colors
            segmented_button_selected_hover_color="#2563EB",
            segmented_button_unselected_hover_color=self.bg_color,
            command=self._on_tab_changed,
        )
        self.tabview.grid(row=2, column=0, sticky="nsew", pady=(0, 15))

        self.tab_mit = self.tabview.add(t["tab_mit_title"])
        self.tab_py = self.tabview.add(t["tab_py_title"])
        self.tab_web = self.tabview.add(self._tr("tab_web_title", "Web / JavaScript", "Web / JavaScript"))

        if self.active_tab_index == 2:
            self.tabview.set(self._tr("tab_web_title", "Web / JavaScript", "Web / JavaScript"))
        elif self.active_tab_index == 1:
            self.tabview.set(t["tab_py_title"])
        else:
            self.tabview.set(t["tab_mit_title"])

        # ==========================================
        # --- MIT TAB ---
        # ==========================================
        self.tab_mit.grid_columnconfigure(0, weight=1)
        self.tab_mit.grid_rowconfigure(4, weight=1)

        self.lbl_prompt_mit = ctk.CTkLabel(
            self.tab_mit,
            text=t["prompt_title"],
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=self.text_primary,
        )
        self.lbl_prompt_mit.grid(row=0, column=0, sticky="w", padx=15, pady=10)

        self.input_mit = ctk.CTkTextbox(
            self.tab_mit,
            height=90,
            corner_radius=8,
            fg_color=self.bg_color,
            text_color=self.text_primary,
        )
        self.input_mit.grid(row=1, column=0, sticky="ew", padx=15, pady=5)
        self.input_mit.insert("1.0", t["default_mit_prompt"])
        self._enable_text_paste(self.input_mit)
        self.input_mit.bind("<KeyRelease>", self._on_prompt_key)

        # --- Назва додатка та іконка ---
        options_frame = ctk.CTkFrame(self.tab_mit, fg_color="transparent")
        options_frame.grid(row=2, column=0, sticky="ew", padx=15, pady=(5, 0))
        options_frame.grid_columnconfigure(1, weight=1)

        self.icon_preview_lbl = ctk.CTkLabel(
            options_frame,
            text="",
            width=56,
            height=56,
            corner_radius=12,
            fg_color=self.bg_color,
        )
        self.icon_preview_lbl.grid(row=0, column=0, rowspan=3, padx=(0, 12), sticky="n")

        self.lbl_app_name = ctk.CTkLabel(
            options_frame,
            text=self._tr("app_name_label", "Назва додатка (як на телефоні)",
                          "App name (as shown on the phone)"),
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.text_secondary,
        )
        self.lbl_app_name.grid(row=0, column=1, sticky="w")

        self.entry_app_name = ctk.CTkEntry(
            options_frame,
            height=34,
            corner_radius=8,
            fg_color=self.bg_color,
            text_color=self.text_primary,
            border_width=1,
            border_color=self.border_color,
            placeholder_text=self._tr("app_name_placeholder",
                                      "Залиште порожнім — назва вигадається автоматично",
                                      "Leave empty to generate a name automatically"),
        )
        self.entry_app_name.grid(row=1, column=1, sticky="ew", pady=(2, 0))
        if self.saved_app_name:
            self.entry_app_name.insert(0, self.saved_app_name)
        self.entry_app_name.bind("<KeyRelease>", self._on_app_name_key)

        icon_btn_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        icon_btn_frame.grid(row=1, column=2, padx=(10, 0), pady=(2, 0))

        self.btn_pick_icon = ctk.CTkButton(
            icon_btn_frame,
            text=self._tr("btn_pick_icon", "Обрати іконку", "Choose icon"),
            command=self._pick_icon_action,
            height=34,
            corner_radius=8,
            fg_color="#334155",
            hover_color="#475569",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.btn_pick_icon.pack(side="left")

        self.btn_clear_icon = ctk.CTkButton(
            icon_btn_frame,
            text="✕",
            command=self._clear_icon_action,
            width=34,
            height=34,
            corner_radius=8,
            fg_color="transparent",
            border_width=1,
            border_color=self.border_color,
            text_color="#EF4444",
            hover_color=self.border_color,
        )
        self.btn_clear_icon.pack(side="left", padx=(6, 0))

        self.lbl_icon_hint = ctk.CTkLabel(
            options_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=self.text_secondary,
            anchor="w",
        )
        self.lbl_icon_hint.grid(row=2, column=1, columnspan=2, sticky="w", pady=(2, 0))

        self._refresh_icon_preview()

        mit_btn_frame = ctk.CTkFrame(self.tab_mit, fg_color="transparent")
        mit_btn_frame.grid(row=3, column=0, sticky="ew", padx=15, pady=10)
        mit_btn_frame.grid_columnconfigure((0, 1), weight=1)

        self.btn_gen_mit = ctk.CTkButton(
            mit_btn_frame,
            text=t["btn_gen_mit"],
            command=self._generate_mit_app,
            height=40,
            corner_radius=8,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.btn_gen_mit.grid(row=0, column=0, sticky="ew", padx=(0, 5))

        self.btn_download_apk = ctk.CTkButton(
            mit_btn_frame,
            text=t["btn_download_apk"],
            command=self._download_apk_action,
            state="disabled",
            height=40,
            corner_radius=8,
            fg_color="#0D9488",
            hover_color="#0F766E",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.btn_download_apk.grid(row=0, column=1, sticky="ew", padx=(5, 0))

        mit_console_frame = ctk.CTkFrame(
            self.tab_mit,
            corner_radius=8,
            fg_color=self.card_color,
            border_width=1,
            border_color=self.border_color,
        )
        mit_console_frame.grid(
            row=4, column=0, sticky="nsew", padx=15, pady=(5, 15)
        )
        mit_console_frame.grid_rowconfigure(1, weight=1)
        mit_console_frame.grid_columnconfigure(0, weight=1)

        self.lbl_mit_console = ctk.CTkLabel(
            mit_console_frame,
            text=t["terminal_title"],
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=self.text_secondary,
        )
        self.lbl_mit_console.grid(row=0, column=0, sticky="w", padx=10, pady=5)

        self.console_mit = ctk.CTkTextbox(
            mit_console_frame,
            corner_radius=6,
            fg_color=self.console_bg,
            text_color=self.console_fg,
            border_width=1,
            border_color=self.border_color,
            font=ctk.CTkFont(family="Consolas", size=11),
        )
        self.console_mit.grid(
            row=1, column=0, sticky="nsew", padx=10, pady=(0, 10)
        )
        self.console_mit.insert("1.0", t["mit_terminal_ready"])
        self._enable_text_paste(self.console_mit)

        # ==========================================
        # --- PYTHON TAB ---
        # ==========================================
        self.tab_py.grid_columnconfigure(0, weight=1)
        self.tab_py.grid_rowconfigure(6, weight=1)

        self.lbl_prompt_py = ctk.CTkLabel(
            self.tab_py,
            text=t["py_prompt_title"],
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.text_primary,
        )
        self.lbl_prompt_py.grid(row=0, column=0, sticky="w", padx=15, pady=(5, 2))

        self.input_py = ctk.CTkTextbox(
            self.tab_py,
            height=60,
            corner_radius=8,
            fg_color=self.bg_color,
            text_color=self.text_primary,
        )
        self.input_py.grid(row=1, column=0, sticky="ew", padx=15, pady=2)
        self.input_py.insert("1.0", t["default_py_prompt"])
        self._enable_text_paste(self.input_py)

        self.lbl_user_input = ctk.CTkLabel(
            self.tab_py,
            text=t["input_label"],
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.text_secondary,
        )
        self.lbl_user_input.grid(row=2, column=0, sticky="w", padx=15, pady=(5, 2))

        self.input_args = ctk.CTkTextbox(
            self.tab_py,
            height=70,
            corner_radius=8,
            fg_color=self.bg_color,
            text_color=self.text_primary,
            border_width=1,
            border_color=self.border_color,
            font=ctk.CTkFont(family="Consolas", size=11),
        )
        self.input_args.grid(row=3, column=0, sticky="ew", padx=15, pady=2)
        self.input_args.insert("1.0", t["default_py_args"])
        self._enable_text_paste(self.input_args)

        py_btn_frame = ctk.CTkFrame(self.tab_py, fg_color="transparent")
        py_btn_frame.grid(row=4, column=0, sticky="ew", padx=15, pady=5)
        py_btn_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.btn_gen_py = ctk.CTkButton(
            py_btn_frame,
            text=t["btn_gen_py"],
            command=self._generate_python_app,
            height=36,
            corner_radius=8,
            fg_color="#7C3AED",
            hover_color="#6D28D9",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.btn_gen_py.grid(row=0, column=0, sticky="ew", padx=(0, 5))

        self.btn_copy_code = ctk.CTkButton(
            py_btn_frame,
            text=t["btn_copy_code"],
            command=self._copy_code_action,
            state="disabled",
            height=36,
            corner_radius=8,
            fg_color="#334155",
            hover_color="#475569",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.btn_copy_code.grid(row=0, column=1, sticky="ew", padx=5)

        self.btn_run_code = ctk.CTkButton(
            py_btn_frame,
            text=t["btn_run_code"],
            command=self._run_and_test_code,
            state="disabled",
            height=36,
            corner_radius=8,
            fg_color="#059669",
            hover_color="#047857",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.btn_run_code.grid(row=0, column=2, sticky="ew", padx=(5, 0))

        self.lbl_editor = ctk.CTkLabel(
            self.tab_py,
            text=t["editor_title"],
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.text_secondary,
        )
        self.lbl_editor.grid(row=5, column=0, sticky="w", padx=15, pady=(5, 2))

        self.lbl_py_metrics = ctk.CTkLabel(
            self.tab_py,
            text=self._tr("code_metrics_empty", "0 рядків · 0 символів", "0 lines · 0 characters"),
            font=ctk.CTkFont(size=10),
            text_color=self.text_secondary,
        )
        self.lbl_py_metrics.grid(row=5, column=0, sticky="e", padx=15, pady=(5, 2))

        self.code_editor = ctk.CTkTextbox(
            self.tab_py,
            height=140,
            corner_radius=8,
            fg_color=self.editor_bg,
            text_color=self.editor_fg,
            border_width=1,
            border_color=self.border_color,
            font=ctk.CTkFont(family="Consolas", size=12),
        )
        self.code_editor.grid(row=6, column=0, sticky="nsew", padx=15, pady=(0, 10))
        self._enable_text_paste(self.code_editor)
        self.code_editor.bind("<<Modified>>", lambda _event: self._update_code_metrics("python"))

        py_console_frame = ctk.CTkFrame(
            self.tab_py,
            corner_radius=8,
            fg_color=self.card_color,
            border_width=1,
            border_color=self.border_color,
        )
        py_console_frame.grid(
            row=7, column=0, sticky="nsew", padx=15, pady=(0, 10)
        )
        py_console_frame.grid_rowconfigure(1, weight=1)
        py_console_frame.grid_columnconfigure(0, weight=1)

        self.lbl_py_console = ctk.CTkLabel(
            py_console_frame,
            text=t["py_terminal_title"],
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=self.text_secondary,
        )
        self.lbl_py_console.grid(row=0, column=0, sticky="w", padx=10, pady=5)

        self.console_py = ctk.CTkTextbox(
            py_console_frame,
            height=90,
            corner_radius=6,
            fg_color=self.console_bg,
            text_color=self.console_fg,
            border_width=1,
            border_color=self.border_color,
            font=ctk.CTkFont(family="Consolas", size=11),
        )
        self.console_py.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.console_py.insert("1.0", t["terminal_ready"])
        self._enable_text_paste(self.console_py)

        # ==========================================
        # --- WEB TAB ---
        # ==========================================
        self.tab_web.grid_columnconfigure(0, weight=1)
        self.tab_web.grid_rowconfigure(4, weight=1)

        self.lbl_prompt_web = ctk.CTkLabel(
            self.tab_web,
            text=self._tr("web_prompt_title", "Web-проєкт: опис ідеї", "Web project: describe the idea"),
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=self.text_primary,
        )
        self.lbl_prompt_web.grid(row=0, column=0, sticky="w", padx=15, pady=(8, 2))

        self.input_web = ctk.CTkTextbox(
            self.tab_web,
            height=70,
            corner_radius=8,
            fg_color=self.bg_color,
            text_color=self.text_primary,
        )
        self.input_web.grid(row=1, column=0, sticky="ew", padx=15, pady=3)
        self.input_web.insert(
            "1.0",
            self._tr(
                "default_web_prompt",
                "Створи сучасний адаптивний лендінг для SaaS-стартапу з CTA-формою.",
                "Create a modern responsive SaaS landing page with a CTA form.",
            ),
        )
        self._enable_text_paste(self.input_web)

        web_btn_frame = ctk.CTkFrame(self.tab_web, fg_color="transparent")
        web_btn_frame.grid(row=2, column=0, sticky="ew", padx=15, pady=8)
        web_btn_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.btn_gen_web = ctk.CTkButton(
            web_btn_frame,
            text=self._tr("btn_gen_web", "Згенерувати Web", "Generate Web"),
            command=self._generate_web_app,
            height=38,
            corner_radius=8,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.btn_gen_web.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.btn_preview_web = ctk.CTkButton(
            web_btn_frame,
            text=self._tr("btn_preview_web", "Live Preview", "Live Preview"),
            command=self._preview_web_app,
            state="disabled",
            height=38,
            corner_radius=8,
            fg_color="#0D9488",
            hover_color="#0F766E",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.btn_preview_web.grid(row=0, column=1, sticky="ew", padx=4)

        self.btn_copy_web = ctk.CTkButton(
            web_btn_frame,
            text=self._tr("btn_copy_web", "Копіювати", "Copy"),
            command=self._copy_web_code,
            state="disabled",
            height=38,
            corner_radius=8,
            fg_color="#334155",
            hover_color="#475569",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.btn_copy_web.grid(row=0, column=2, sticky="ew", padx=4)

        self.btn_export_web = ctk.CTkButton(
            web_btn_frame,
            text=self._tr("btn_export_web", "Зберегти HTML", "Save HTML"),
            command=self._export_web_code,
            state="disabled",
            height=38,
            corner_radius=8,
            fg_color="#7C3AED",
            hover_color="#6D28D9",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.btn_export_web.grid(row=0, column=3, sticky="ew", padx=(4, 0))

        web_editor_header = ctk.CTkFrame(self.tab_web, fg_color="transparent")
        web_editor_header.grid(row=3, column=0, sticky="ew", padx=15, pady=(2, 0))
        web_editor_header.grid_columnconfigure(0, weight=1)

        self.lbl_editor_web = ctk.CTkLabel(
            web_editor_header,
            text=self._tr("web_editor_title", "index.html", "index.html"),
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.text_secondary,
        )
        self.lbl_editor_web.grid(row=0, column=0, sticky="w")

        self.lbl_web_metrics = ctk.CTkLabel(
            web_editor_header,
            text=self._tr("code_metrics_empty", "0 рядків · 0 символів", "0 lines · 0 characters"),
            font=ctk.CTkFont(size=10),
            text_color=self.text_secondary,
        )
        self.lbl_web_metrics.grid(row=0, column=1, sticky="e")

        self.code_editor_web = ctk.CTkTextbox(
            self.tab_web,
            height=150,
            corner_radius=8,
            fg_color=self.editor_bg,
            text_color=self.editor_fg,
            border_width=1,
            border_color=self.border_color,
            font=ctk.CTkFont(family="Consolas", size=12),
        )
        self.code_editor_web.grid(row=4, column=0, sticky="nsew", padx=15, pady=(4, 10))
        self._enable_text_paste(self.code_editor_web)
        self.code_editor_web.bind("<<Modified>>", lambda _event: self._update_code_metrics("web"))

        web_console_frame = ctk.CTkFrame(
            self.tab_web,
            corner_radius=8,
            fg_color=self.card_color,
            border_width=1,
            border_color=self.border_color,
        )
        web_console_frame.grid(row=5, column=0, sticky="nsew", padx=15, pady=(0, 10))
        web_console_frame.grid_rowconfigure(1, weight=1)
        web_console_frame.grid_columnconfigure(0, weight=1)

        self.lbl_web_console = ctk.CTkLabel(
            web_console_frame,
            text=self._tr("web_terminal_title", "WEB CONSOLE", "WEB CONSOLE"),
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=self.text_secondary,
        )
        self.lbl_web_console.grid(row=0, column=0, sticky="w", padx=10, pady=5)

        self.console_web = ctk.CTkTextbox(
            web_console_frame,
            height=90,
            corner_radius=6,
            fg_color=self.console_bg,
            text_color=self.console_fg,
            border_width=1,
            border_color=self.border_color,
            font=ctk.CTkFont(family="Consolas", size=11),
        )
        self.console_web.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.console_web.insert(
            "1.0",
            self._tr("web_terminal_ready", "[ГОТОВО] Web workspace очікує на запит.", "[READY] Web workspace is waiting for a request."),
        )
        self._enable_text_paste(self.console_web)

        self._tooltips = []
        tooltip_targets = (
            (self.btn_gen_mit, self._tr("tip_gen_mobile", "Створити й собрати Android APK", "Create and build an Android APK")),
            (self.btn_download_apk, self._tr("tip_export_mobile", "Зберегти останній APK у власну папку", "Export the latest APK to your folder")),
            (self.btn_gen_py, self._tr("tip_gen_python", "Згенерувати Python-код за описом задачі", "Generate Python code from the task description")),
            (self.btn_copy_code, self._tr("tip_copy_code", "Скопіювати код у буфер обміну", "Copy code to the clipboard")),
            (self.btn_run_code, self._tr("tip_run_code", "Безпечно перевірити код із тайм-аутом 10 секунд", "Safely test code with a 10-second timeout")),
            (self.btn_pick_icon, self._tr("tip_pick_icon", "Додати власну іконку (PNG, JPG, WEBP або ICO)", "Add a custom icon (PNG, JPG, WEBP or ICO)")),
            (self.theme_toggle_btn, self._tr("tip_theme", "Перемкнути світлу й темну теми", "Switch between light and dark themes")),
        )
        for widget, text in tooltip_targets:
            self._tooltips.append(Tooltip(widget, text))

        self.bind_all("<Control-Return>", self._shortcut_generate)
        self.bind_all("<Control-s>", self._shortcut_copy)
        self.bind_all("<Control-Shift-s>", self._shortcut_copy)
        self.bind_all("<Control-Key-1>", lambda _event: self.select_tab(0))
        self.bind_all("<Control-Key-2>", lambda _event: self.select_tab(1))
        self.bind_all("<F1>", self._shortcut_help)
        install_hover_animations(self)

    def _render_sidebar_mode(self):
        for w in self.sidebar_content_frame.winfo_children():
            w.destroy()

        t = lang_manager.get_dict()

        if self.showing_history:
            self.sidebar_header_lbl.configure(text=t["history_header"])

            hist_scroll = ctk.CTkScrollableFrame(
                self.sidebar_content_frame, fg_color="transparent"
            )
            hist_scroll.pack(fill="both", expand=True)

            sessions = session_history.list()
            sessions_label = ctk.CTkLabel(
                hist_scroll,
                text=self._tr("recent_sessions_title", "Останні сесії · JSON", "Recent sessions · JSON"),
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=self.text_secondary,
            )
            sessions_label.pack(anchor="w", padx=3, pady=(4, 6))

            if not sessions:
                recent_empty = ctk.CTkLabel(
                    hist_scroll,
                    text=self._tr("recent_sessions_empty", "Ще немає збережених сесій", "No saved sessions yet"),
                    font=ctk.CTkFont(size=10),
                    text_color=self.text_secondary,
                )
                recent_empty.pack(anchor="w", padx=3, pady=(0, 9))
            else:
                for session in sessions:
                    session_card = ctk.CTkFrame(
                        hist_scroll,
                        fg_color=self.bg_color,
                        corner_radius=8,
                        border_width=1,
                        border_color=self.border_color,
                    )
                    session_card.pack(fill="x", pady=4, padx=2)
                    session_card.grid_columnconfigure(0, weight=1)

                    mode_label = {
                        "android": "Android",
                        "python": "Python",
                        "web": "Web",
                    }.get(session.get("mode"), "Session")
                    title_text = session.get("app_name") or (session.get("prompt") or mode_label)[:34]
                    btn_session = ctk.CTkButton(
                        session_card,
                        text=f"{mode_label} · {title_text}",
                        anchor="w",
                        fg_color="transparent",
                        text_color=self.text_primary,
                        hover_color=self.border_color,
                        font=ctk.CTkFont(size=10, weight="bold"),
                        command=lambda entry=session: self._restore_recent_session(entry),
                    )
                    btn_session.grid(row=0, column=0, sticky="ew", padx=(5, 2), pady=4)

                    btn_session_del = ctk.CTkButton(
                        session_card,
                        text="✕",
                        width=30,
                        fg_color="transparent",
                        text_color="#EF4444",
                        hover_color="#FEE2E2",
                        command=lambda entry_id=session.get("id", ""): self._delete_recent_session(entry_id),
                    )
                    btn_session_del.grid(row=0, column=1, sticky="e", padx=(2, 5), pady=4)

            archive_label = ctk.CTkLabel(
                hist_scroll,
                text=self._tr("project_archive_title", "Архів проєктів", "Project archive"),
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=self.text_secondary,
            )
            archive_label.pack(anchor="w", padx=3, pady=(12, 5))

            proj_type = {0: "mit", 1: "python", 2: "web"}.get(self.active_tab_index, "python")
            projects = db.get_projects_by_type(proj_type)

            if not projects:
                lbl_empty = ctk.CTkLabel(
                    hist_scroll,
                    text=t["empty_archive"],
                    font=ctk.CTkFont(size=11),
                    text_color=self.text_secondary,
                )
                lbl_empty.pack(pady=15)
            else:
                for p in projects:
                    p_id, p_name, p_prompt, p_code = p[0], p[2], p[3], p[5]

                    card = ctk.CTkFrame(
                        hist_scroll,
                        fg_color=self.bg_color,
                        corner_radius=8,
                        border_width=1,
                        border_color=self.border_color,
                    )
                    card.pack(fill="x", pady=4, padx=2)
                    card.grid_columnconfigure(0, weight=1)
                    card.grid_columnconfigure(1, weight=0)

                    btn_load = ctk.CTkButton(
                        card,
                        text=f"{p_name}",
                        anchor="w",
                        fg_color="transparent",
                        text_color=self.text_primary,
                        hover_color=self.border_color,
                        font=ctk.CTkFont(size=11, weight="bold"),
                        command=lambda prompt=p_prompt, code=p_code: self._load_project_to_view(
                            prompt, code
                        ),
                    )
                    btn_load.grid(row=0, column=0, sticky="ew", padx=(5, 2), pady=4)

                    btn_del = ctk.CTkButton(
                        card,
                        text="✕",
                        width=30,
                        fg_color="transparent",
                        text_color="#EF4444",
                        hover_color="#FEE2E2",
                        command=lambda pid=p_id: self._delete_project_action(pid),
                    )
                    btn_del.grid(row=0, column=1, sticky="e", padx=(2, 5), pady=4)

        elif self.showing_languages:
            self.sidebar_header_lbl.configure(text=t.get("languages_header", "МОВИ"))

            lang_scroll = ctk.CTkScrollableFrame(
                self.sidebar_content_frame, fg_color="transparent"
            )
            lang_scroll.pack(fill="both", expand=True)

            available_langs = (
                lang_manager.get_available_languages()
                if hasattr(lang_manager, "get_available_languages")
                else [{"code": "uk", "name": "Українська"}, {"code": "en", "name": "English"}]
            )

            for lang_item in available_langs:
                code = lang_item["code"]
                name = lang_item["name"]

                is_active = lang_manager.current_lang == code
                btn_color = "#2563EB" if is_active else "transparent"
                text_color = "#FFFFFF" if is_active else self.text_primary

                btn_lang = ctk.CTkButton(
                    lang_scroll,
                    text=name,
                    anchor="w",
                    height=40,
                    corner_radius=8,
                    fg_color=btn_color,
                    text_color=text_color,
                    hover_color="#1D4ED8" if is_active else self.border_color,
                    font=ctk.CTkFont(size=12, weight="bold" if is_active else "normal"),
                    command=lambda c=code: self._select_language_action(c),
                )
                btn_lang.pack(fill="x", pady=4, padx=2)

        else:
            self.sidebar_header_lbl.configure(text=t["assistants_header"])

            assistants_container = ctk.CTkFrame(self.sidebar_content_frame, fg_color="transparent")
            assistants_container.pack(fill="both", expand=True)

            self.btn_mit = ctk.CTkButton(
                assistants_container,
                text=t["btn_mit_assistant"],
                command=lambda: self.select_tab(0),
                corner_radius=10,
                height=50,
                fg_color="#0D9488",
                hover_color="#0F766E",
                text_color="#FFFFFF",
                font=ctk.CTkFont(size=11, weight="bold"),
            )
            self.btn_mit.pack(fill="x", pady=6)

            self.btn_py = ctk.CTkButton(
                assistants_container,
                text=t["btn_py_assistant"],
                command=lambda: self.select_tab(1),
                corner_radius=10,
                height=50,
                fg_color="#7C3AED",
                hover_color="#6D28D9",
                text_color="#FFFFFF",
                font=ctk.CTkFont(size=11, weight="bold"),
            )
            self.btn_py.pack(fill="x", pady=6)

            self.btn_web = ctk.CTkButton(
                assistants_container,
                text=self._tr("btn_web_assistant", "Web / JavaScript", "Web / JavaScript"),
                command=lambda: self.select_tab(2),
                corner_radius=10,
                height=50,
                fg_color="#2563EB",
                hover_color="#1D4ED8",
                text_color="#FFFFFF",
                font=ctk.CTkFont(size=11, weight="bold"),
            )
            self.btn_web.pack(fill="x", pady=6)

    def toggle_history_sidebar(self):
        self.showing_history = not self.showing_history
        if self.showing_history:
            self.showing_languages = False

        t = lang_manager.get_dict()
        if self.showing_history:
            self.btn_toggle_history.configure(
                text=t["btn_back_assistants"], fg_color="#334155"
            )
            self.btn_toggle_lang_menu.configure(
                text=t.get("btn_languages_menu", "Мова"),
                fg_color="#334155" if self.current_theme == "Dark" else "#E2E8F0"
            )
        else:
            self.btn_toggle_history.configure(
                text=t["btn_show_history"], fg_color="#2563EB"
            )
        self._render_sidebar_mode()

    def toggle_languages_sidebar(self):
        self.showing_languages = not self.showing_languages
        if self.showing_languages:
            self.showing_history = False

        t = lang_manager.get_dict()
        if self.showing_languages:
            self.btn_toggle_lang_menu.configure(
                text=t["btn_back_assistants"], fg_color="#334155"
            )
            self.btn_toggle_history.configure(
                text=t["btn_show_history"], fg_color="#2563EB"
            )
        else:
            self.btn_toggle_lang_menu.configure(
                text=t.get("btn_languages_menu", "Мова"),
                fg_color="#334155" if self.current_theme == "Dark" else "#E2E8F0"
            )

        self._render_sidebar_mode()

    def _capture_ui_state(self):
        if not hasattr(self, "input_mit"):
            return
        self.ui_state = {
            "prompt_mit": self.input_mit.get("1.0", "end-1c"),
            "prompt_py": self.input_py.get("1.0", "end-1c"),
            "prompt_web": self.input_web.get("1.0", "end-1c"),
            "args": self.input_args.get("1.0", "end-1c"),
            "app_name": self.entry_app_name.get(),
            "code_python": self.code_editor.get("1.0", "end-1c"),
            "code_web": self.code_editor_web.get("1.0", "end-1c"),
            "icon_path": self.selected_icon_path,
            "last_generated_path": self.last_generated_path,
        }

    def _restore_ui_state(self):
        state = getattr(self, "ui_state", None)
        if not state:
            return
        self.input_mit.delete("1.0", "end")
        self.input_mit.insert("1.0", state.get("prompt_mit", ""))
        self.input_py.delete("1.0", "end")
        self.input_py.insert("1.0", state.get("prompt_py", ""))
        self.input_web.delete("1.0", "end")
        self.input_web.insert("1.0", state.get("prompt_web", ""))
        self.input_args.delete("1.0", "end")
        self.input_args.insert("1.0", state.get("args", ""))
        self.entry_app_name.delete(0, "end")
        self.entry_app_name.insert(0, state.get("app_name", ""))
        self.saved_app_name = state.get("app_name", "")
        self.code_editor.delete("1.0", "end")
        self.code_editor.insert("1.0", state.get("code_python", ""))
        self.code_editor_web.delete("1.0", "end")
        self.code_editor_web.insert("1.0", state.get("code_web", ""))
        self.selected_icon_path = state.get("icon_path")
        self.last_generated_path = state.get("last_generated_path")
        if self.last_generated_path and Path(self.last_generated_path).exists():
            self.btn_download_apk.configure(state="normal")
        else:
            self.last_generated_path = None
            self.btn_download_apk.configure(state="disabled")
        self._update_code_metrics("python")
        self._update_code_metrics("web")
        self._refresh_icon_preview()

    def _select_language_action(self, lang_code):
        self._cancel_copy_feedbacks()
        self._capture_ui_state()
        lang_manager.set_language(lang_code)
        self.showing_languages = False

        for widget in self.winfo_children():
            widget.destroy()
        self._build_ui()
        self._check_model_status()
        self.update_texts()
        self._restore_ui_state()

    def _on_tab_changed(self):
        selected_tab = self.tabview.get()
        t = lang_manager.get_dict()
        web_title = self._tr("tab_web_title", "Web / JavaScript", "Web / JavaScript")
        if selected_tab == web_title:
            self.active_tab_index = 2
        elif selected_tab == t["tab_mit_title"] or "Мобільні" in selected_tab or "Mobile" in selected_tab:
            self.active_tab_index = 0
        else:
            self.active_tab_index = 1

        if self.showing_history or self.showing_languages:
            self._render_sidebar_mode()

    def select_tab(self, index):
        t = lang_manager.get_dict()
        self.active_tab_index = index
        if index == 0:
            self.tabview.set(t["tab_mit_title"])
        elif index == 2:
            self.tabview.set(self._tr("tab_web_title", "Web / JavaScript", "Web / JavaScript"))
        else:
            self.tabview.set(t["tab_py_title"])

        if self.showing_history or self.showing_languages:
            self._render_sidebar_mode()

    def toggle_theme(self):
        self._cancel_copy_feedbacks()
        self._capture_ui_state()
        if self.current_theme == "Light":
            self.current_theme = "Dark"
        else:
            self.current_theme = "Light"

        cache_manager.set("current_theme", self.current_theme)

        ctk.set_appearance_mode(self.current_theme)
        self._apply_theme_colors()

        for widget in self.winfo_children():
            widget.destroy()
        self._build_ui()
        self._check_model_status()
        self.update_texts()
        self._restore_ui_state()

    def update_texts(self):
        t = lang_manager.get_dict()
        self.lbl_prompt_mit.configure(text=t["prompt_title"])
        self.lbl_prompt_py.configure(text=t["py_prompt_title"])
        self.lbl_user_input.configure(text=t["input_label"])
        self.lbl_editor.configure(text=t["editor_title"])
        self.btn_gen_mit.configure(text=t["btn_gen_mit"])
        self.btn_download_apk.configure(text=t["btn_download_apk"])
        self.btn_gen_py.configure(text=t["btn_gen_py"])
        self.btn_copy_code.configure(text=t["btn_copy_code"])
        self.btn_run_code.configure(text=t["btn_run_code"])
        self.btn_backup_sys.configure(text=t["btn_backup"])
        self.theme_toggle_btn.configure(text=t["theme_btn"])
        self.btn_toggle_lang_menu.configure(text=t.get("btn_languages_menu", "Мова"))
        self.lbl_mit_console.configure(text=t["terminal_title"])
        self.lbl_py_console.configure(text=t["py_terminal_title"])
        self.lbl_prompt_web.configure(text=self._tr("web_prompt_title", "Web-проєкт: опис ідеї", "Web project: describe the idea"))
        self.lbl_editor_web.configure(text=self._tr("web_editor_title", "index.html", "index.html"))
        self.lbl_web_console.configure(text=self._tr("web_terminal_title", "WEB CONSOLE", "WEB CONSOLE"))
        self.btn_gen_web.configure(text=self._tr("btn_gen_web", "Згенерувати Web", "Generate Web"))
        self.btn_preview_web.configure(text=self._tr("btn_preview_web", "Live Preview", "Live Preview"))
        self.btn_copy_web.configure(text=self._tr("btn_copy_web", "Копіювати", "Copy"))
        self.btn_export_web.configure(text=self._tr("btn_export_web", "Зберегти HTML", "Save HTML"))

        self._check_model_status()
        self._set_status(self.current_action_state)

        if self.showing_history:
            self.btn_toggle_history.configure(text=t["btn_back_assistants"])
        else:
            self.btn_toggle_history.configure(text=t["btn_show_history"])

        if self.showing_languages:
            self.btn_toggle_lang_menu.configure(text=t["btn_back_assistants"])

        self._render_sidebar_mode()

    # ------------------------------------------------------------------
    # Статус ШІ (сервер Ollama піднімається у фоні, тому стан оновлюється сам)
    # ------------------------------------------------------------------

    def _apply_model_status(self, online):
        if online:
            text = self._tr("model_status_online", "● Штучний інтелект запущено",
                            "● Artificial intelligence is running")
            color = "#0D9488"
            dot_color = "#14B8A6"
        else:
            text = self._tr("model_status_offline", "● Увага: Рушій очікує підключення",
                            "● Warning: AI engine offline")
            color = "#D97706"
            dot_color = "#F59E0B"

        clean_text = text.replace("●", "", 1).strip()
        self.model_status_lbl.configure(text=clean_text, text_color=color)
        self.model_status_dot.configure(text_color=dot_color)
        self._start_status_pulse(dot_color)

    def _start_status_pulse(self, base_color):
        if self._status_pulse_job is not None:
            try:
                self.after_cancel(self._status_pulse_job)
            except Exception:
                pass
            self._status_pulse_job = None

        highlight = "#5EEAD4" if base_color == "#14B8A6" else "#FCD34D"
        state = {"phase": 0}

        def tick():
            if self._closing or not self.model_status_dot.winfo_exists():
                self._status_pulse_job = None
                return
            state["phase"] = (state["phase"] + 1) % 2
            try:
                self.model_status_dot.configure(
                    text_color=highlight if state["phase"] else base_color
                )
            except Exception:
                return
            self._status_pulse_job = self.after(720, tick)

        self._status_pulse_job = self.after(720, tick)

    def _check_model_status(self):
        # The polling worker owns network checks; the UI thread never waits for
        # the local model endpoint.
        if self._status_result is not None:
            self._apply_model_status(bool(self._status_result))

    def _start_status_polling(self):
        """Раз на кілька секунд перевіряє сервер у фоні й оновлює рядок стану."""
        if self._status_polling:
            return
        self._status_polling = True
        threading.Thread(target=self._status_worker, daemon=True, name="AIStatusPoll").start()
        self.after(1000, self._status_tick)

    def _status_worker(self):
        while not self._status_stop_event.is_set():
            try:
                self._status_result = bool(local_model.check_availability())
            except Exception:
                self._status_result = False
            self._status_stop_event.wait(3)

    def _status_tick(self):
        if self._closing:
            return
        try:
            if self._status_result is not None:
                self._apply_model_status(self._status_result)
        except Exception:
            pass
        self.after(1000, self._status_tick)

    def _set_status(self, state="ready"):
        self.current_action_state = state
        t = lang_manager.get_dict()
        if state == "generating":
            self.action_status_lbl.configure(
                text=t["status_generating"], text_color="#D97706"
            )
        elif state == "success":
            self.action_status_lbl.configure(
                text=t["status_success"], text_color="#059669"
            )
        elif state == "error":
            self.action_status_lbl.configure(
                text=t["status_error"], text_color="#EF4444"
            )
        else:
            self.action_status_lbl.configure(
                text=t["status_ready"], text_color="#059669"
            )
        self.update_idletasks()

    def _apply_quick_preset(self, preset):
        if self.building_apk or self.building_py or self.building_web:
            return

        mode_index = {"android": 0, "python": 1, "web": 2}.get(preset.mode, 0)
        self.select_tab(mode_index)

        if preset.mode == "android":
            self.input_mit.delete("1.0", "end")
            self.input_mit.insert("1.0", preset.prompt)
            self.entry_app_name.delete(0, "end")
            self.entry_app_name.insert(0, preset.app_name)
            self.saved_app_name = preset.app_name
            generator = self._generate_mit_app
        elif preset.mode == "python":
            self.input_py.delete("1.0", "end")
            self.input_py.insert("1.0", preset.prompt)
            self.input_args.delete(0, "end")
            self.input_args.insert(0, preset.sample_input)
            generator = self._generate_python_app
        else:
            self.input_web.delete("1.0", "end")
            self.input_web.insert("1.0", preset.prompt)
            generator = self._generate_web_app

        # Update active preset visual state (border only)
        self._active_preset_key = preset.key
        for btn in self._preset_buttons:
            if getattr(btn, "_preset_key", None) == preset.key:
                btn.configure(border_color="#2563EB", border_width=2)
            else:
                btn.configure(border_color=self.border_color, border_width=2)

        self.console_mit.insert("end", f"[PRESET] {preset.label}: запуск генерації.\n")
        self.console_py.insert("end", f"[PRESET] {preset.label}: запуск генерації.\n")
        self.console_web.insert("end", f"[PRESET] {preset.label}: запуск генерації.\n")
        
        # Remove focus from button after click
        self.focus_set()
        
        self.after(80, generator)

    def _shortcut_generate(self, _event=None):
        if self.active_tab_index == 0:
            self._generate_mit_app()
        elif self.active_tab_index == 2:
            self._generate_web_app()
        else:
            self._generate_python_app()
        return "break"

    def _shortcut_copy(self, _event=None):
        self._copy_code_action()
        return "break"

    def _shortcut_help(self, _event=None):
        messagebox.showinfo(
            "AI Architector — shortcuts",
            self._tr(
                "shortcuts_help",
                "Ctrl+Enter — згенерувати проєкт\n"
                "Ctrl+S — скопіювати код\n"
                "F1 — показати цю довідку\n"
                "Ctrl+1 / Ctrl+2 — перемикання асистентів",
                "Ctrl+Enter — generate project\n"
                "Ctrl+S — copy code\n"
                "F1 — show this help\n"
                "Ctrl+1 / Ctrl+2 — switch assistants",
            ),
        )
        return "break"

    def _load_project_to_view(self, prompt, code):
        if self.active_tab_index == 0:
            self.input_mit.delete("1.0", "end")
            self.input_mit.insert("1.0", prompt)
        elif self.active_tab_index == 2:
            self.input_web.delete("1.0", "end")
            self.input_web.insert("1.0", prompt)
            if code:
                self.code_editor_web.delete("1.0", "end")
                self.code_editor_web.insert("1.0", code)
                self._update_code_metrics("web")
                self.btn_preview_web.configure(state="normal")
                self.btn_copy_web.configure(state="normal")
                self.btn_export_web.configure(state="normal")
        else:
            self.input_py.delete("1.0", "end")
            self.input_py.insert("1.0", prompt)
            if code:
                self.code_editor.delete("1.0", "end")
                self.code_editor.insert("1.0", code)
                self._update_code_metrics("python")
                self.btn_copy_code.configure(state="normal")
                self.btn_run_code.configure(state="normal")

    def _delete_project_action(self, project_id):
        confirmed = messagebox.askyesno(
            self._tr("delete_confirm_title", "Видалити проєкт?", "Delete project?"),
            self._tr(
                "delete_confirm_text",
                "Цю дію не можна буде скасувати.",
                "This action cannot be undone.",
            ),
        )
        if not confirmed:
            return
        db.delete_project(project_id)
        self._render_sidebar_mode()

    def _record_recent_session(self, **entry):
        """Persist a recent session without letting a storage failure break generation."""
        try:
            session_history.add(**entry)
            return True
        except Exception as error:
            try:
                self.console_mit.insert("end", f"[WARNING] Session history: {error}\n")
                self.console_py.insert("end", f"[WARNING] Session history: {error}\n")
                self.console_web.insert("end", f"[WARNING] Session history: {error}\n")
            except Exception:
                pass
            return False

    def _restore_recent_session(self, entry):
        mode = entry.get("mode", "python")
        prompt = str(entry.get("prompt", ""))
        code = str(entry.get("code", ""))
        app_name = str(entry.get("app_name", ""))
        sample_input = str(entry.get("sample_input", ""))
        project_path = str(entry.get("project_path", ""))

        if mode == "android":
            self.select_tab(0)
            self.input_mit.delete("1.0", "end")
            self.input_mit.insert("1.0", prompt)
            self.entry_app_name.delete(0, "end")
            self.entry_app_name.insert(0, app_name)
            self.saved_app_name = app_name
            if project_path and Path(project_path).exists():
                self.last_generated_path = project_path
                self.btn_download_apk.configure(state="normal")
            else:
                self.last_generated_path = None
                self.btn_download_apk.configure(state="disabled")
        elif mode == "web":
            self.select_tab(2)
            self.input_web.delete("1.0", "end")
            self.input_web.insert("1.0", prompt)
            self.code_editor_web.delete("1.0", "end")
            self.code_editor_web.insert("1.0", code)
            self._update_code_metrics("web")
        else:
            self.select_tab(1)
            self.input_py.delete("1.0", "end")
            self.input_py.insert("1.0", prompt)
            self.input_args.delete("1.0", "end")
            self.input_args.insert("1.0", sample_input)
            self.code_editor.delete("1.0", "end")
            self.code_editor.insert("1.0", code)
            self._update_code_metrics("python")

        self._set_status("success")
        self.console_mit.insert("end", f"[HISTORY] Відновлено сесію: {prompt[:80]}\n")
        self.console_py.insert("end", f"[HISTORY] Відновлено сесію: {prompt[:80]}\n")
        self.console_web.insert("end", f"[HISTORY] Відновлено сесію: {prompt[:80]}\n")

    def _delete_recent_session(self, entry_id):
        if not entry_id:
            return
        session_history.delete(entry_id)
        self._render_sidebar_mode()

    @staticmethod
    def _create_backup_action():
        try:
            res_msg = backup_manager.create_workspace_backup()
            messagebox.showinfo("Backup Manager", res_msg)
        except (IOError, OSError, RuntimeError) as e:
            messagebox.showerror("Backup Error", str(e))

    # ------------------------------------------------------------------
    # Назва та іконка додатка
    # ------------------------------------------------------------------

    def _schedule_icon_refresh(self):
        """Оновлює перегляд іконки не після кожної літери, а коли користувач на мить зупинився."""
        if self._icon_refresh_job:
            try:
                self.after_cancel(self._icon_refresh_job)
            except Exception:
                pass
        self._icon_refresh_job = self.after(350, self._refresh_icon_preview)

    def _on_app_name_key(self, event=None):
        self.saved_app_name = self.entry_app_name.get()
        if not self.selected_icon_path:
            self._schedule_icon_refresh()   # автоіконка залежить від назви (колір) і від запиту (символ)

    def _on_prompt_key(self, event=None):
        if not self.selected_icon_path:
            self._schedule_icon_refresh()

    def _update_code_metrics(self, mode="python"):
        try:
            if mode == "web":
                widget = self.code_editor_web
                label = self.lbl_web_metrics
                self._web_editor_has_code = False
            else:
                widget = self.code_editor
                label = self.lbl_py_metrics
                self._python_editor_has_code = False

            code = widget.get("1.0", "end-1c")
            has_code = bool(code.strip())
            lines = len(code.splitlines()) if code else 0
            characters = len(code)
            label.configure(text=f"{lines} {self._tr('lines_word', 'рядків', 'lines')} · {characters} {self._tr('chars_word', 'символів', 'characters')}")

            if mode == "web":
                self._web_editor_has_code = has_code
                state = "normal" if has_code else "disabled"
                self.btn_preview_web.configure(state=state)
                self.btn_copy_web.configure(state=state)
                self.btn_export_web.configure(state=state)
            else:
                self._python_editor_has_code = has_code
                state = "normal" if has_code else "disabled"
                self.btn_copy_code.configure(state=state)
                self.btn_run_code.configure(state=state)

            try:
                widget.edit_modified(False)
            except Exception:
                pass
        except Exception:
            pass

    def _refresh_icon_preview(self):
        """Показує, як виглядатиме значок: обраний файл або автоіконка (градієнт і символ за змістом запиту)."""
        try:
            image = None
            hint = ""
            if self.selected_icon_path:
                try:
                    image = Image.open(self.selected_icon_path).convert("RGBA")
                    width, height = image.size
                    side = min(width, height)
                    left, top = (width - side) // 2, (height - side) // 2
                    image = image.crop((left, top, left + side, top + side))
                    hint = f"{self._tr('icon_selected', 'Іконка', 'Icon')}: {Path(self.selected_icon_path).name}"
                except Exception:
                    # файл не вдалося прочитати як зображення — скидаємо вибір
                    self.selected_icon_path = None
                    image = None

            if image is None:
                seed = apk_generator._seed_for(self.entry_app_name.get().strip())
                image = apk_generator._default_icon_image(seed, self.input_mit.get("1.0", "end-1c"))
                hint = self._tr(
                    "icon_auto_hint2",
                    "Іконка не обрана — буде створена автоматично (стильна, за змістом додатка)",
                    "No icon selected — a stylish one will be created automatically",
                )

            if image is None:
                raise ValueError("no preview")

            image = image.resize((52, 52))
            self._icon_preview_img = ctk.CTkImage(light_image=image, dark_image=image, size=(52, 52))
            self.icon_preview_lbl.configure(image=self._icon_preview_img, text="")
            self.lbl_icon_hint.configure(text=hint)
            self.btn_clear_icon.configure(state="normal" if self.selected_icon_path else "disabled")
        except Exception:
            pass

    def _pick_icon_action(self):
        path = filedialog.askopenfilename(
            title=self._tr("icon_dialog_title", "Іконка додатка", "App icon"),
            filetypes=[
                (self._tr("icon_dialog_images", "Зображення", "Images"), "*.png *.jpg *.jpeg *.webp *.bmp *.gif *.ico"),
                (self._tr("icon_dialog_all", "Усі файли", "All files"), "*.*"),
            ],
        )
        if path:
            self.selected_icon_path = path
            self._refresh_icon_preview()

    def _clear_icon_action(self):
        self.selected_icon_path = None
        self._refresh_icon_preview()

    # ------------------------------------------------------------------
    # Генерація APK (у фоновому потоці, з живим журналом)
    # ------------------------------------------------------------------

    def _mit_log(self, text):
        """Безпечно для потоків: повідомлення потрапляє в чергу, а виводить його головний потік."""
        self._mit_queue.put(("log", str(text)))

    def _poll_mit_queue(self):
        """Виводить повідомлення від фонового потоку; працює, поки триває збірка."""
        if self._closing:
            return
        done_payload = None
        try:
            while True:
                kind, payload = self._mit_queue.get_nowait()
                if kind == "log":
                    try:
                        self.console_mit.insert("end", payload + "\n")
                        self.console_mit.see("end")
                    except Exception:
                        pass
                elif kind == "done":
                    done_payload = payload
                    break
        except queue.Empty:
            pass

        if done_payload is not None:
            self._finish_apk_build(*done_payload)
        elif self.building_apk:
            self.after(150, self._poll_mit_queue)

    def _generate_mit_app(self):
        """Обробник натискання кнопки генерації мобільного додатка."""
        prompt_text = self.input_mit.get("1.0", "end-1c").strip()

        if not prompt_text:
            return
        if self.building_apk or self.building_py or self.building_web:
            return  # інша генерація вже триває

        user_name = self.entry_app_name.get().strip()

        # Перевіряємо: якщо промпт є стандартним шаблоном, передаємо його частину або даємо унікальний контекст
        if prompt_text in ["Створи мобільний додаток", "СтвориApp"]:
            clean_prompt = "CustomCalculatorApp"
        else:
            clean_prompt = prompt_text

        data = {
            "prompt": prompt_text,
            "language": getattr(lang_manager, "current_lang", "uk"),
            "icon_path": self.selected_icon_path,
            "log_callback": self._mit_log,
        }

        self.building_apk = True
        self.current_action_state = "generating"
        self._set_status("generating")
        self.btn_gen_mit.configure(state="disabled")

        self.console_mit.delete("1.0", "end")
        self.console_mit.insert("end", self._tr(
            "apk_bg_started",
            "[ІНФО] Збірка запущена у фоні, вікно не зависне...",
            "[INFO] The build is running in the background, the window will not freeze...") + "\n")

        threading.Thread(
            target=self._build_apk_worker,
            args=(data, user_name, clean_prompt),
            daemon=True,
            name="APKBuild",
        ).start()
        self.after(150, self._poll_mit_queue)

    def _build_apk_worker(self, data, user_name, clean_prompt):
        """Працює у фоновому потоці: інтерфейс чіпати не можна, лише класти повідомлення в чергу."""
        try:
            # Назва: яку ввів користувач, а якщо порожньо — вигадує генератор назв
            name = user_name or name_generator.generate_from_prompt(clean_prompt)
            data["project_name"] = name
            self._mit_log(self._tr_fmt("apk_project_line", "[ІНФО] Генерація проєкту: {name}",
                                       "[INFO] Generating project: {name}", name=name))
            result = apk_generator.generate_apk_project(data)
            self._mit_queue.put(("done", (result, None, data.get("prompt", clean_prompt), name)))
        except Exception as e:
            self._mit_queue.put(("done", (None, e, data.get("prompt", clean_prompt), user_name or "")))

    def _finish_apk_build(self, result, error, prompt="", app_name=""):
        """Викликається в головному потоці, коли фонова збірка завершилась."""
        self.building_apk = False
        try:
            self.btn_gen_mit.configure(state="normal")
        except Exception:
            pass

        if error is not None:
            self.console_mit.insert("end", "\n" + self._tr_fmt(
                "apk_build_exception", "[ПОМИЛКА ЗБІРКИ]: {err}", "[BUILD ERROR]: {err}",
                err=str(error)) + "\n")
            self.console_mit.see("end")
            self.current_action_state = "error"
            self._set_status("error")
            return

        apk_path = result.get("apk_path", "")
        if apk_path and Path(apk_path).exists():
            icon_text = (self._tr("icon_yes", "так", "yes") if result.get("icon_used")
                         else self._tr("icon_no", "ні", "no"))
            self.console_mit.insert(
                "end",
                "\n" + self._tr_fmt(
                    "apk_build_success",
                    "[УСПІХ] APK-файл успішно створено!\nНазва на телефоні: {label}\nІконка: {icon}\nШлях: {path}",
                    "[SUCCESS] APK binary successfully created!\nApp name on the phone: {label}\n"
                    "Icon: {icon}\nPath: {path}",
                    label=result.get("app_label", ""), icon=icon_text, path=apk_path,
                ) + "\n",
            )
            self.last_generated_path = apk_path
            self.btn_download_apk.configure(state="normal")
            source_code = str(result.get("source_code", ""))
            project_id = str(result.get("package_name") or app_name or "android_project")
            db.save_project(
                project_id=project_id,
                name=app_name or result.get("app_label", "Android Project"),
                prompt=prompt,
                version="1.0.0",
                status="completed",
                proj_type="mit",
                code_content=source_code,
                path=apk_path,
            )
            self._record_recent_session(
                mode="android",
                prompt=prompt,
                code=source_code,
                app_name=app_name or result.get("app_label", "Android Project"),
                source="Android Java / APK",
                project_path=apk_path,
            )
            self.current_action_state = "success"
            self._set_status("success")
        else:
            self.console_mit.insert("end", "\n" + self._tr(
                "apk_build_failed",
                "[ПОМИЛКА] APK не створено. Перегляньте повідомлення вище.",
                "[ERROR] The APK was not created. See the messages above.") + "\n")
            self.current_action_state = "error"
            self._set_status("error")
        self.console_mit.see("end")

    def _download_apk_action(self):
        if not self.last_generated_path or not Path(self.last_generated_path).exists():
            messagebox.showwarning("Export", self._tr(
                "export_need_generate", "Спочатку згенеруйте нативний додаток!",
                "Generate a native app first!"))
            return

        t = lang_manager.get_dict()
        project_name = Path(self.last_generated_path).name

        file_path = filedialog.asksaveasfilename(
            title=t["save_dialog_title"],
            defaultextension=".apk",
            filetypes=[("Android APK Package", "*.apk"), ("All Files", "*.*")],
            initialfile=project_name,
        )

        if file_path:
            try:
                self._set_status("generating")
                # Копіюємо готовий скомпільований APK у вибране користувачем місце
                shutil.copy(self.last_generated_path, file_path)

                self.console_mit.insert("end", "\n" + self._tr_fmt(
                    "export_saved_console", "[ЕКСПОРТ] APK-файл успішно збережено: {path}",
                    "[EXPORT] APK file successfully saved: {path}", path=file_path) + "\n")
                self._set_status("success")
                messagebox.showinfo("Export Success", self._tr(
                    "export_success_box",
                    "APK-файл успішно збережено! Тепер його можна встановлювати на телефон.",
                    "The APK file was saved successfully! You can now install it on your phone."))
            except (IOError, OSError, shutil.Error) as e:
                self.console_mit.insert("end", self._tr_fmt(
                    "export_error", "[ПОМИЛКА збереження]: {err}", "[ERROR saving]: {err}", err=str(e)) + "\n")
                self._set_status("error")

    def _py_log(self, text):
        """Безпечно для потоків: повідомлення потрапляє в чергу, а виводить його головний потік."""
        self._py_queue.put(("log", str(text)))

    def _poll_py_queue(self):
        """Виводить повідомлення від фонового потоку; працює, поки триває генерація."""
        if self._closing:
            return
        done_payload = None
        try:
            while True:
                kind, payload = self._py_queue.get_nowait()
                if kind == "log":
                    try:
                        self.console_py.insert("end", payload + "\n")
                        self.console_py.see("end")
                    except Exception:
                        pass
                elif kind == "done":
                    done_payload = payload
                    break
        except queue.Empty:
            pass

        if done_payload is not None:
            self._finish_python_build(*done_payload)
        elif self.building_py:
            self.after(150, self._poll_py_queue)

    def _generate_python_app(self):
        prompt = self.input_py.get("1.0", "end").strip()
        if not prompt:
            return
        if self.building_apk or self.building_py or self.building_web:
            return  # інша генерація вже триває

        user_args = self.input_args.get("1.0", "end").strip()

        self.building_py = True
        self._set_status("generating")
        self.btn_gen_py.configure(state="disabled")
        self.console_py.delete("1.0", "end")

        threading.Thread(
            target=self._python_worker,
            args=(prompt, user_args),
            daemon=True,
            name="PyGenerate",
        ).start()
        self.after(150, self._poll_py_queue)

    def _python_worker(self, prompt, user_args):
        """Працює у фоновому потоці: інтерфейс чіпати не можна, лише класти повідомлення в чергу."""
        try:
            auto_name = name_generator.generate_from_prompt(prompt, "ApiBackendApp")

            self._py_log(self._tr_fmt(
                "py_synthesis_start",
                "[Python AI] Запуск інтелектуального синтезу модуля: {name}...",
                "[Python AI] Starting intelligent module synthesis: {name}...",
                name=auto_name))
            is_offline = not local_model.check_availability()
            mode_text = (self._tr("mode_offline", "Офлайн", "Offline") if is_offline
                         else self._tr("mode_online", "Онлайн", "Online"))
            self._py_log(self._tr_fmt(
                "py_mode_line", "[ІНФО] Режим: {mode}", "[INFO] Mode: {mode}", mode=mode_text))

            def verify(code):
                # Пробний запуск тим самим безпечним виконавцем, що й кнопка «Запустити».
                # Явні помилки в коді (NameError, TypeError...) повертаємо моделі на виправлення.
                output = code_executor.execute_code(code, user_input=user_args)
                return local_model.judge_run_output(output if isinstance(output, str) else str(output))

            file_path, code_content = local_model.generate_and_save(
                prompt,
                mode="python",
                filename=f"{auto_name.lower()}.py",
                sample_input=user_args,
                verify=verify,
                log=self._py_log,
            )
            self._py_queue.put(("done", (auto_name, prompt, code_content, is_offline, None, file_path, user_args)))
        except Exception as e:
            self._py_queue.put(("done", (None, prompt, None, False, e, "", user_args)))

    def _finish_python_build(self, auto_name, prompt, code_content, is_offline, error, file_path="", user_args=""):
        """Викликається в головному потоці, коли фонова генерація завершилась."""
        self.building_py = False
        try:
            self.btn_gen_py.configure(state="normal")
        except Exception:
            pass

        if error is not None:
            self.console_py.insert("end", f"[ERROR] {str(error)}\n")
            self._set_status("error")
            return

        if not code_content or not code_content.strip():
            self.console_py.insert("end", self._tr(
                "py_code_empty",
                "[ПОМИЛКА] Згенерований код порожній. Перевірте роботу ШІ або підключення рушія.",
                "[ERROR] Generated code is empty. Check AI logic or engine connection.") + "\n")
            self._set_status("error")
            return

        self.code_editor.delete("1.0", "end")
        self.code_editor.insert("1.0", code_content)
        self._update_code_metrics("python")

        self.console_py.insert("end", self._tr(
            "py_code_saved",
            "[AI] Код згенеровано та успішно збережено в python_workspace!",
            "[AI] Code generated and saved to python_workspace successfully!") + "\n")
        self.console_py.see("end")

        # База даних, аналітика й кеш — у головному потоці (sqlite не любить інші потоки)
        db.save_project(
            project_id=auto_name.lower(),
            name=auto_name,
            prompt=prompt,
            version="1.0.0",
            status="completed",
            proj_type="python",
            code_content=code_content,
        )

        analytics.log_generation(is_offline=is_offline)
        cache_manager.set(f"last_prompt_{auto_name}", prompt)
        self._record_recent_session(
            mode="python",
            prompt=prompt,
            code=code_content,
            app_name=auto_name,
            sample_input=user_args,
            source="Офлайн-шаблон" if is_offline else "Локальна AI-модель",
            project_path=file_path or "",
        )

        if self.showing_history:
            self._render_sidebar_mode()

        self._set_status("success")

    # ------------------------------------------------------------------
    # Web / HTML-CSS-JS генерація, preview і експорт
    # ------------------------------------------------------------------

    def _web_log(self, text):
        self._web_queue.put(("log", str(text)))

    def _poll_web_queue(self):
        if self._closing:
            return
        done_payload = None
        try:
            while True:
                kind, payload = self._web_queue.get_nowait()
                if kind == "log":
                    try:
                        self.console_web.insert("end", payload + "\n")
                        self.console_web.see("end")
                    except Exception:
                        pass
                elif kind == "done":
                    done_payload = payload
                    break
        except queue.Empty:
            pass

        if done_payload is not None:
            self._finish_web_build(*done_payload)
        elif self.building_web:
            self.after(150, self._poll_web_queue)

    def _generate_web_app(self):
        prompt = self.input_web.get("1.0", "end").strip()
        if not prompt or self.building_apk or self.building_py or self.building_web:
            return

        self.building_web = True
        self._set_status("generating")
        self.btn_gen_web.configure(state="disabled")
        self.console_web.delete("1.0", "end")
        self.console_web.insert("end", "[INFO] Web-проєкт генерується у фоновому потоці…\n")

        threading.Thread(
            target=self._web_worker,
            args=(prompt,),
            daemon=True,
            name="WebGenerate",
        ).start()
        self.after(150, self._poll_web_queue)

    def _web_worker(self, prompt):
        try:
            code, source = generate_web_code(prompt, log=self._web_log)
            self._web_queue.put(("done", (prompt, code, source, None)))
        except Exception as error:
            self._web_queue.put(("done", (prompt, "", "", error)))

    def _finish_web_build(self, prompt, code, source, error):
        self.building_web = False
        try:
            self.btn_gen_web.configure(state="normal")
        except Exception:
            pass

        if error is not None:
            self.console_web.insert("end", f"[ERROR] {error}\n")
            self.console_web.see("end")
            self._set_status("error")
            return
        if not code or not code.strip():
            self.console_web.insert("end", "[ERROR] Web-проєкт порожній.\n")
            self._set_status("error")
            return

        self.code_editor_web.delete("1.0", "end")
        self.code_editor_web.insert("1.0", code)
        self._update_code_metrics("web")

        try:
            WEB_WORKSPACE.mkdir(parents=True, exist_ok=True)
            output_path = WEB_WORKSPACE / "index.html"
            output_path.write_text(code, encoding="utf-8")
            project_path = str(output_path)
        except OSError as error:
            project_path = ""
            self.console_web.insert("end", f"[WARNING] Не вдалося зберегти HTML: {error}\n")

        db.save_project(
            project_id="web_project",
            name="Web Project",
            prompt=prompt,
            version="1.0.0",
            status="completed",
            proj_type="web",
            code_content=code,
            path=project_path,
        )
        self._record_recent_session(
            mode="web",
            prompt=prompt,
            code=code,
            app_name="Web Project",
            source=source,
            project_path=project_path,
        )

        self.console_web.insert(
            "end",
            f"[SUCCESS] Web-проєкт готово ({source}).\n"
            f"[INFO] Збережено: {project_path or 'у редакторі'}\n",
        )
        self.console_web.see("end")
        self._set_status("success")

    def _preview_web_app(self):
        code = self.code_editor_web.get("1.0", "end-1c").strip()
        if not code:
            messagebox.showinfo("Live Preview", self._tr(
                "preview_need_code", "Спершу згенеруйте або вставте Web-код.", "Generate or paste Web code first."))
            return
        try:
            WEB_WORKSPACE.mkdir(parents=True, exist_ok=True)
            preview_path = WEB_WORKSPACE / "preview.html"
            preview_path.write_text(self._build_preview_document(code), encoding="utf-8")
            opened = webbrowser.open_new_tab(preview_path.resolve().as_uri())
            if not opened:
                raise RuntimeError("Не вдалося відкрити браузер")
            self.console_web.insert("end", f"[INFO] Live Preview: {preview_path}\n")
            self.console_web.see("end")
        except Exception as error:
            messagebox.showerror("Live Preview", str(error))
            self.console_web.insert("end", f"[ERROR] Preview: {error}\n")

    @staticmethod
    def _build_preview_document(code):
        policy = (
            "<meta http-equiv=\"Content-Security-Policy\" "
            "content=\"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
            "img-src data: blob:; font-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'\">"
        )
        document = str(code or "")
        head_match = re.search(r"<head(?:\s[^>]*)?>", document, flags=re.IGNORECASE)
        if head_match:
            insert_at = head_match.end()
            return document[:insert_at] + policy + document[insert_at:]
        doctype_match = re.match(r"\s*<!doctype\s+html[^>]*>", document, flags=re.IGNORECASE)
        if doctype_match:
            insert_at = doctype_match.end()
            return document[:insert_at] + "\n<head>" + policy + "</head>" + document[insert_at:]
        return "<!doctype html>\n<html><head>" + policy + "</head><body>" + document + "</body></html>"

    def _export_web_code(self):
        code = self.code_editor_web.get("1.0", "end-1c")
        if not code.strip():
            return
        file_path = filedialog.asksaveasfilename(
            title=self._tr("save_web_dialog", "Зберегти Web-проєкт", "Save Web project"),
            defaultextension=".html",
            filetypes=[("HTML", "*.html"), ("All Files", "*.*")],
            initialfile="index.html",
        )
        if not file_path:
            return
        try:
            Path(file_path).write_text(code, encoding="utf-8")
            self.console_web.insert("end", f"[SUCCESS] Web-проєкт збережено: {file_path}\n")
            self.console_web.see("end")
            self._set_status("success")
        except OSError as error:
            messagebox.showerror("Export Error", str(error))

    def _copy_web_code(self):
        code = self.code_editor_web.get("1.0", "end-1c")
        if not code.strip():
            self._set_copy_feedback(self.btn_copy_web, False, empty=True)
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(code)
            self._set_copy_feedback(self.btn_copy_web, True)
        except Exception:
            self._set_copy_feedback(self.btn_copy_web, False)
            messagebox.showerror(
                "Copy Error",
                self._tr("copy_failed", "Не вдалося скопіювати код.", "Could not copy the code."),
            )

    def _copy_code_action(self):
        current_code = self.code_editor.get("1.0", "end-1c")
        if not current_code.strip():
            self._set_copy_feedback(self.btn_copy_code, False, empty=True)
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(current_code)
            self._set_copy_feedback(self.btn_copy_code, True)
        except Exception:
            self._set_copy_feedback(self.btn_copy_code, False)
            messagebox.showerror(
                "Copy Error",
                self._tr("copy_failed", "Не вдалося скопіювати код.", "Could not copy the code."),
            )

    def _restore_copy_feedback(self, button):
        """Restore one copy button to the state it had before feedback."""
        self._copy_feedback_jobs.pop(button, None)
        defaults = self._copy_feedback_defaults.pop(button, None)
        if not defaults:
            return
        try:
            button.configure(**defaults)
        except Exception:
            pass

    def _cancel_copy_feedbacks(self):
        """Cancel pending copy feedback timers without touching user data."""
        for button, job in list(self._copy_feedback_jobs.items()):
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self._copy_feedback_jobs.clear()
        self._copy_feedback_defaults.clear()

    def _set_copy_feedback(self, button, success, empty=False):
        """Show transient copy feedback on the button that was actually used."""
        previous_job = self._copy_feedback_jobs.pop(button, None)
        if previous_job is not None:
            try:
                self.after_cancel(previous_job)
            except Exception:
                pass

        if button not in self._copy_feedback_defaults:
            try:
                self._copy_feedback_defaults[button] = {
                    "text": button.cget("text"),
                    "fg_color": button.cget("fg_color"),
                    "hover_color": button.cget("hover_color"),
                }
            except Exception:
                self._copy_feedback_defaults[button] = {
                    "text": self._tr("btn_copy_code", "Копіювати", "Copy"),
                    "fg_color": "#334155",
                    "hover_color": "#475569",
                }

        if success:
            button.configure(
                text=self._tr("copy_success", "Скопійовано!", "Copied!"),
                fg_color="#059669",
                hover_color="#047857",
            )
            delay = 1800
        else:
            if empty:
                label = self._tr("copy_empty_short", "Немає коду", "No code")
            else:
                label = self._tr("copy_failed_short", "Помилка копіювання", "Copy failed")
            button.configure(text=label)
            delay = 1200

        self._copy_feedback_jobs[button] = self.after(
            delay,
            lambda target=button: self._restore_copy_feedback(target),
        )

    def _run_and_test_code(self):
        if self._executing_py:
            return

        current_code = self.code_editor.get("1.0", "end").strip()
        user_args = self.input_args.get("1.0", "end").strip()

        if not current_code or "def main_logic" in current_code:
            self.console_py.insert("end", self._tr(
                "py_need_code", "[ПОМИЛКА] Спочатку згенеруйте справжній код.",
                "[ERROR] Please generate real code first.") + "\n")
            self._set_status("error")
            return

        self._executing_py = True
        self._set_status("generating")
        self.console_py.delete("1.0", "end")
        self.btn_run_code.configure(state="disabled")
        threading.Thread(
            target=self._execute_code_worker,
            args=(current_code, user_args),
            daemon=True,
            name="PyExecute",
        ).start()
        self.after(100, self._poll_exec_queue)

    def _execute_code_worker(self, code, user_args):
        try:
            output = code_executor.execute_code(code, user_input=user_args)
        except Exception as exc:
            output = f"[ERROR] {exc}"
        self._exec_queue.put(output)

    def _poll_exec_queue(self):
        if self._closing:
            return
        try:
            output = self._exec_queue.get_nowait()
        except queue.Empty:
            if self._executing_py:
                self.after(100, self._poll_exec_queue)
            return

        self._executing_py = False
        try:
            self.btn_run_code.configure(state="normal")
        except Exception:
            pass
        self.console_py.insert("end", output.rstrip() + "\n")
        self.console_py.see("end")
        failed = any(marker in output for marker in ("[ERROR]", "[TIMEOUT]", "[SECURITY ERROR]", "[SYNTAX ERROR]"))
        self._set_status("error" if failed else "success")

    def _on_close(self):
        """Stop background services and release UI resources cleanly."""
        self._closing = True
        self._status_stop_event.set()
        self._cancel_copy_feedbacks()
        if self._status_pulse_job is not None:
            try:
                self.after_cancel(self._status_pulse_job)
            except Exception:
                pass
            self._status_pulse_job = None
        try:
            ollama_manager.stop()
        except Exception:
            pass
        self.destroy()


# Backwards-compatible public names used by older integrations and tests.
MITAIArchitectorApp = AIArchitectorApp
try:
    from language.en import TRANSLATIONS as _EN_TRANSLATIONS
    from language.uk import TRANSLATIONS as _UK_TRANSLATIONS
    LOCALIZATION = {"uk": _UK_TRANSLATIONS, "en": _EN_TRANSLATIONS}
except ImportError:
    LOCALIZATION = {"uk": {}, "en": {}}


if __name__ == "__main__":
    app = AIArchitectorApp()
    app.mainloop()