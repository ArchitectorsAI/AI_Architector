class PluginLoader:
    def __init__(self):
        self.plugins = []

    def register_plugin(self, name: str):
        self.plugins.append(name)

plugin_loader = PluginLoader()