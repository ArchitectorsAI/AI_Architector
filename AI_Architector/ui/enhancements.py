# -*- coding: utf-8 -*-
"""Small UI enhancements: delayed tooltips and smooth hover transitions."""
from __future__ import annotations

import tkinter as tk
from typing import Optional

import customtkinter as ctk


def _rgb(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    if len(value) != 6:
        return (37, 99, 235)
    try:
        return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))
    except ValueError:
        return (37, 99, 235)


def _hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def _blend(first: str, second: str, ratio: float) -> str:
    a, b = _rgb(first), _rgb(second)
    ratio = max(0.0, min(1.0, ratio))
    return _hex(tuple(round(x + (y - x) * ratio) for x, y in zip(a, b)))


class Tooltip:
    """Native tooltip that appears after a short, comfortable delay."""

    def __init__(self, widget, text: str, delay_ms: int = 550):
        self.widget = widget
        self.text = text
        self.delay_ms = delay_ms
        self._window: Optional[tk.Toplevel] = None
        self._job = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def set_text(self, text: str) -> None:
        self.text = text
        if self._window and self._window.winfo_exists():
            try:
                self._window.winfo_children()[0].configure(text=text)
            except (IndexError, tk.TclError):
                pass

    def _schedule(self, _event=None) -> None:
        self._cancel()
        self._job = self.widget.after(self.delay_ms, self._show)

    def _cancel(self) -> None:
        if self._job is not None:
            try:
                self.widget.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None

    def _show(self) -> None:
        self._job = None
        if self._window is not None or not self.widget.winfo_exists():
            return
        try:
            x = self.widget.winfo_rootx() + 12
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 8
            window = tk.Toplevel(self.widget)
            window.wm_overrideredirect(True)
            window.attributes("-topmost", True)
            label = tk.Label(
                window,
                text=self.text,
                justify="left",
                bg="#0F172A",
                fg="#F8FAFC",
                padx=10,
                pady=7,
                font=("Segoe UI", 9),
                wraplength=360,
            )
            label.pack()
            window.update_idletasks()
            if x + window.winfo_width() > self.widget.winfo_screenwidth() - 8:
                x = max(8, self.widget.winfo_screenwidth() - window.winfo_width() - 8)
            window.geometry(f"+{x}+{y}")
            self._window = window
        except tk.TclError:
            self._window = None

    def _hide(self, _event=None) -> None:
        self._cancel()
        if self._window is not None:
            try:
                self._window.destroy()
            except tk.TclError:
                pass
            self._window = None


class HoverAnimator:
    """Gradual button colour transition with a small, non-blocking animation."""

    STEPS = 6
    INTERVAL_MS = 18

    def __init__(self, widget):
        self.widget = widget
        self._normal = None
        self._target = None
        self._job = None
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")

    def _read_color(self, option: str) -> str | None:
        try:
            value = self.widget.cget(option)
        except tk.TclError:
            return None
        if isinstance(value, (tuple, list)):
            value = value[0] if value else None
        if not isinstance(value, str) or value in {"transparent", "systemTransparent"}:
            return None
        if not value.startswith("#") or len(value) != 7:
            return None
        return value

    def _enter(self, _event=None) -> None:
        normal = self._read_color("fg_color")
        hover = self._read_color("hover_color")
        if not normal or not hover:
            return
        self._normal = normal
        self._target = hover
        self._animate_to(hover)

    def _leave(self, _event=None) -> None:
        if self._normal:
            self._target = self._normal
            self._animate_to(self._normal)

    def _animate_to(self, target: str) -> None:
        if self._job is not None:
            try:
                self.widget.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        start = self._read_color("fg_color") or target
        steps = max(1, self.STEPS)

        def tick(step: int = 0):
            if not self.widget.winfo_exists():
                return
            ratio = step / steps
            try:
                self.widget.configure(fg_color=_blend(start, target, ratio))
            except tk.TclError:
                return
            if step < steps:
                self._job = self.widget.after(self.INTERVAL_MS, tick, step + 1)
            else:
                self._job = None

        tick()


def install_hover_animations(root) -> list[HoverAnimator]:
    """Install transitions on all button descendants of a widget."""
    animators: list[HoverAnimator] = []

    def is_in_tabview(widget) -> bool:
        """Check if widget is inside a CTkTabview (segmented buttons)."""
        parent = widget.master
        while parent:
            if isinstance(parent, ctk.CTkTabview):
                return True
            parent = parent.master
        return False

    def visit(widget):
        for child in widget.winfo_children():
            if isinstance(child, ctk.CTkButton) and not is_in_tabview(child):
                animators.append(HoverAnimator(child))
            visit(child)

    visit(root)
    return animators
