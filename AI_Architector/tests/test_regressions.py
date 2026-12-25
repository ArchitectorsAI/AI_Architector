# -*- coding: utf-8 -*-
"""Regression tests for the reliability fixes in AI Architector."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from ai.local_model_client import LocalModelClient
from ai.offline_fallback import generate_python_fallback
from ai.web_generator import extract_html_code, is_valid_html
from ai.web_fallback import generate_web_fallback
from cache.cache_manager import CacheManager
from core.json_store import JsonStore
from core.presets import QUICK_PRESETS
from core.session_history import SessionHistory
from database.db_manager import DatabaseManager
from security.code_executor import code_executor
from security.python_sandbox import python_sandbox


def test_database_migration_preserves_existing_projects(tmp_path: Path) -> None:
    db_path = tmp_path / "legacy.db"
    connection = sqlite3.connect(db_path)
    connection.execute(
        """
        CREATE TABLE projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id TEXT,
            name TEXT,
            prompt TEXT,
            version TEXT,
            status TEXT,
            proj_type TEXT,
            code_content TEXT,
            path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    connection.execute(
        """
        INSERT INTO projects
            (project_id, name, prompt, version, status, proj_type, code_content, path)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "legacy-project",
            "Legacy",
            "Keep me",
            "1.0.0",
            "completed",
            "python",
            "print('legacy')",
            "workspace/legacy",
        ),
    )
    connection.commit()
    connection.close()

    manager = DatabaseManager(db_path)
    project = manager.get_project("legacy-project")

    assert project is not None
    assert project["name"] == "Legacy"
    assert project["code_content"] == "print('legacy')"
    assert project["description"] == "Keep me"


def test_json_store_recovers_from_corrupt_file(tmp_path: Path) -> None:
    path = tmp_path / "cache.json"
    path.write_text("{not valid json", encoding="utf-8")
    store = JsonStore(path, {"count": 0})

    assert store.read() == {"count": 0}
    assert path.with_suffix(".json.corrupt").exists()

    store.update(lambda data: {**data, "enabled": True})
    assert store.read()["enabled"] is True


def test_cache_manager_uses_atomic_json_storage(tmp_path: Path) -> None:
    manager = CacheManager(tmp_path / "app_cache.json")
    manager.set("theme", "Dark")
    manager.set("theme", "Light")

    assert manager.get("theme") == "Light"
    assert manager.delete("theme") is True
    assert manager.get("theme") is None


def test_sandbox_rejects_dangerous_code() -> None:
    assert not python_sandbox.validate_safety("import os\nos.system('whoami')")
    assert not python_sandbox.validate_safety("eval('1 + 1')")
    assert python_sandbox.validate_safety("print(sum(range(10)))")


def test_executor_enforces_timeout() -> None:
    output = code_executor.execute_code(
        "while True:\n    pass",
        timeout=0.25,
        validate=False,
    )

    assert "[TIMEOUT]" in output


def test_availability_probe_does_not_autostart_ollama(monkeypatch) -> None:
    import ai.local_model_client as local_module
    import ai.mobile_model_client as mobile_module

    class Response:
        status_code = 200

    def unexpected_start():
        raise AssertionError("availability probe must not start the local runtime")

    monkeypatch.setattr(local_module.requests, "get", lambda *args, **kwargs: Response())
    monkeypatch.setattr(mobile_module.requests, "get", lambda *args, **kwargs: Response())
    monkeypatch.setattr(local_module.ollama_manager, "start_background", unexpected_start)
    monkeypatch.setattr(mobile_module.ollama_manager, "start_background", unexpected_start)

    assert local_module.LocalModelClient().check_availability() is True
    assert mobile_module.MobileModelClient().check_availability() is True


def test_offline_python_fallback_is_written_to_workspace(tmp_path: Path, monkeypatch) -> None:
    client = LocalModelClient()
    monkeypatch.setattr(client, "_ensure_server", lambda: False)
    monkeypatch.setattr("ai.local_model_client.PYTHON_WORKSPACE", str(tmp_path))

    path, code = client.generate_and_save(
        "Напиши код, який виводить числа від 1 до n",
        filename="offline_main.py",
    )

    assert path is not None
    assert code and "def main" in code
    assert Path(path).is_file()


def test_session_history_is_bounded_and_restorable(tmp_path: Path) -> None:
    history = SessionHistory(tmp_path / "session_history.json", limit=10)
    for index in range(12):
        history.add(
            mode="python",
            prompt=f"request {index}",
            code=f"print({index})",
            app_name=f"Project {index}",
        )

    items = history.list()
    assert len(items) == 10
    assert items[0]["prompt"] == "request 11"
    assert items[-1]["prompt"] == "request 2"

    restored = history.get(items[0]["id"])
    assert restored is not None
    assert restored["code"] == "print(11)"


def test_session_history_recovers_from_corrupt_file(tmp_path: Path) -> None:
    path = tmp_path / "session_history.json"
    path.write_text("{broken json", encoding="utf-8")
    history = SessionHistory(path)

    assert history.list() == []
    assert path.with_suffix(".json.corrupt").exists()

    history.add(mode="web", prompt="recovered", code="<!doctype html>")
    assert history.list()[0]["prompt"] == "recovered"


def test_web_generator_extracts_and_validates_complete_html() -> None:
    source = (
        "```html\n<!doctype html><html><head><title>Demo</title></head>"
        "<body><main>Complete preview document with enough meaningful content.</main></body></html>\n```"
    )

    extracted = extract_html_code(source)

    assert extracted.startswith("<!doctype html>")
    assert is_valid_html(extracted)
    assert not is_valid_html("<div>not a document</div>")


def test_web_fallback_templates_are_self_contained() -> None:
    landing = generate_web_fallback("Створи SaaS лендінг")
    game = generate_web_fallback("Створи мінігру 2048")
    calculator = generate_web_fallback("Створи калькулятор відсотків")

    for document in (landing, game, calculator):
        assert "<!doctype html>" in document.lower()
        assert "</html>" in document.lower()
        assert "<style>" in document.lower()
        assert "<script>" in document.lower()
        assert "http://" not in document
        assert "https://" not in document


def test_offline_presets_generate_relevant_runnable_python() -> None:
    calculator = generate_python_fallback("Python-калькулятор відсотків", "1250 15")
    telegram = generate_python_fallback("Telegram-бот на Python", "/start")

    assert "calculate_total" in calculator
    assert "handle_message" in telegram
    assert code_executor.execute_code(calculator, user_input="1250 15").strip().endswith("1437.50")
    assert "Вітаю" in code_executor.execute_code(telegram, user_input="/start")


def test_quick_presets_cover_all_desktop_modes() -> None:
    assert len(QUICK_PRESETS) == 5
    assert {preset.mode for preset in QUICK_PRESETS} == {"android", "python", "web"}
    assert len({preset.key for preset in QUICK_PRESETS}) == len(QUICK_PRESETS)


def test_browser_generation_requires_explicit_generate_button_click() -> None:
    project_root = Path(__file__).resolve().parents[2]
    script = (project_root / "script.js").read_text(encoding="utf-8")

    # generateProject function exists and is called by generate button click
    assert "async function generateProject()" in script
    assert 'elements.generateButton.addEventListener("click"' in script
    assert "generateProject" in script

    # preset buttons do NOT auto-generate (they only fill the form)
    preset_handler = script.split("function setupQuickPresets()", 1)[1].split(
        "function setupLivePreview()", 1
    )[0]
    assert "generateProject" not in preset_handler


def test_desktop_workspace_ui_features() -> None:
    from ui.app_ui import AIArchitectorApp

    # Python 3.14 can fail when several Tk interpreters are created in one
    # process, so all desktop UI checks intentionally share one root window.
    app = AIArchitectorApp()
    try:
        app._start_status_polling = lambda: None
        app._launch_main_workspace()
        assert app.winfo_exists()
        assert app.tab_web.winfo_exists()
        assert len(app._preset_buttons) == 5

        app.input_web.delete("1.0", "end")
        app.input_web.insert("1.0", "Web state that must survive a theme rebuild")
        app.code_editor_web.insert("1.0", "<!doctype html><html></html>")
        app._update_code_metrics("web")
        assert "1" in app.lbl_web_metrics.cget("text")
        assert str(app.btn_copy_web.cget("state")) == "normal"

        app.toggle_theme()
        assert "Web state that must survive" in app.input_web.get("1.0", "end")
        assert "<!doctype html>" in app.code_editor_web.get("1.0", "end")

        python_default = app.btn_copy_code.cget("text")
        web_default = app.btn_copy_web.cget("text")
        copied_text = app._tr("copy_success", "Скопійовано!", "Copied!")

        app._set_copy_feedback(app.btn_copy_web, True)
        app._set_copy_feedback(app.btn_copy_code, True)
        assert app.btn_copy_web.cget("text") == copied_text
        assert app.btn_copy_code.cget("text") == copied_text

        app._restore_copy_feedback(app.btn_copy_web)
        assert app.btn_copy_web.cget("text") == web_default
        assert app.btn_copy_code.cget("text") == copied_text

        app._restore_copy_feedback(app.btn_copy_code)
        assert app.btn_copy_code.cget("text") == python_default
    finally:
        app._cancel_copy_feedbacks()
        app.destroy()


def test_desktop_preview_document_keeps_doctype_and_adds_csp() -> None:
    from ui.app_ui import AIArchitectorApp

    document = AIArchitectorApp._build_preview_document(
        "<!doctype html><html><head><title>Demo</title></head><body>ok</body></html>"
    )

    assert document.lower().startswith("<!doctype html>")
    assert "Content-Security-Policy" in document
    assert document.lower().index("<head>") < document.lower().index("content-security-policy")
    assert "connect-src 'none'" in document
