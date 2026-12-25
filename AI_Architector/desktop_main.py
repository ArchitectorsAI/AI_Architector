# -*- coding: utf-8 -*-
"""Application entry point for source and PyInstaller builds."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> int:
    try:
        from ui.app_ui import AIArchitectorApp

        app = AIArchitectorApp()
        app.mainloop()
        return 0
    except Exception as exc:
        try:
            from core.logger import logger

            logger.exception("Fatal application error: %s", exc)
        except Exception:
            pass
        try:
            import tkinter.messagebox as messagebox

            messagebox.showerror(
                "AI Architector",
                f"The application could not start:\n\n{exc}\n\n"
                "See the logs folder for details.",
            )
        except Exception:
            print(f"[FATAL] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
