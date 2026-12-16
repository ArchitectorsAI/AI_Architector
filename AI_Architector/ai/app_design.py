# -*- coding: utf-8 -*-
"""
Єдина палітра оформлення для згенерованих Android-додатків.

Покласти в папку ai/ (поруч із mobile_model_client.py).

Одна й та сама назва проєкту завжди дає ту саму кольорову схему, тож іконка, фон і кнопки
додатка виглядають як єдине ціле, а різні додатки не схожі один на одного.
"""
import hashlib

# top/bottom — діагональний градієнт фону й іконки; accent — кнопки; soft — світлий відтінок акценту;
# pastel_* — світлий градієнт для коду від Qwen (темний текст залишається читабельним)
PALETTES = [
    {"name": "indigo",  "top": "#4F46E5", "bottom": "#A855F7", "accent": "#4F46E5", "accent_dark": "#3730A3",
     "soft": "#E0E7FF", "pastel_top": "#EEF2FF", "pastel_bottom": "#F3E8FF"},
    {"name": "ocean",   "top": "#0EA5E9", "bottom": "#2563EB", "accent": "#2563EB", "accent_dark": "#1D4ED8",
     "soft": "#DBEAFE", "pastel_top": "#E0F2FE", "pastel_bottom": "#DBEAFE"},
    {"name": "emerald", "top": "#10B981", "bottom": "#0D9488", "accent": "#059669", "accent_dark": "#047857",
     "soft": "#D1FAE5", "pastel_top": "#D1FAE5", "pastel_bottom": "#CCFBF1"},
    {"name": "sunset",  "top": "#F97316", "bottom": "#EC4899", "accent": "#EA580C", "accent_dark": "#C2410C",
     "soft": "#FFEDD5", "pastel_top": "#FFEDD5", "pastel_bottom": "#FCE7F3"},
    {"name": "rose",    "top": "#FB7185", "bottom": "#E11D48", "accent": "#E11D48", "accent_dark": "#BE123C",
     "soft": "#FFE4E6", "pastel_top": "#FFE4E6", "pastel_bottom": "#FCE7F3"},
    {"name": "amber",   "top": "#F59E0B", "bottom": "#EA580C", "accent": "#D97706", "accent_dark": "#B45309",
     "soft": "#FEF3C7", "pastel_top": "#FEF3C7", "pastel_bottom": "#FFEDD5"},
    {"name": "aurora",  "top": "#06B6D4", "bottom": "#7C3AED", "accent": "#7C3AED", "accent_dark": "#5B21B6",
     "soft": "#EDE9FE", "pastel_top": "#CFFAFE", "pastel_bottom": "#EDE9FE"},
    {"name": "night",   "top": "#334155", "bottom": "#4F46E5", "accent": "#4F46E5", "accent_dark": "#3730A3",
     "soft": "#E0E7FF", "pastel_top": "#E2E8F0", "pastel_bottom": "#E0E7FF"},
]


def pick_palette(seed):
    """Детермінований вибір палітри за назвою проєкту."""
    digest = hashlib.sha256((seed or "app").encode("utf-8")).digest()
    return PALETTES[digest[0] % len(PALETTES)]


def hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def luminance(value):
    """Світлість кольору від 0 (чорний) до 1 (білий)."""
    r, g, b = hex_to_rgb(value)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0


def apply_palette(text, palette):
    """Підставляє кольори палітри замість __TOP__, __BOTTOM__ тощо в тексті шаблону чи промпта."""
    replacements = {
        "__TOP__": palette["top"],
        "__BOTTOM__": palette["bottom"],
        "__ACCENT_DARK__": palette["accent_dark"],
        "__ACCENT_SOFT__": palette["soft"],
        "__ACCENT__": palette["accent"],
        "__PASTEL_TOP__": palette["pastel_top"],
        "__PASTEL_BOTTOM__": palette["pastel_bottom"],
    }
    for token, color in replacements.items():
        text = text.replace(token, color)
    return text