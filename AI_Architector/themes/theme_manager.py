class ThemeManager:
    THEMES = {
        "dark": {"bg": "#1e1e2e", "fg": "#cdd6f4", "accent": "#89b4fa"},
        "light": {"bg": "#eff1f5", "fg": "#4c4f69", "accent": "#1e66f5"}
    }

    def get_theme(self, name: str = "dark") -> dict:
        return self.THEMES.get(name, self.THEMES["dark"])


theme_manager = ThemeManager()