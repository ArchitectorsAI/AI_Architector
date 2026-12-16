class ExtensionManager:
    def __init__(self):
        self.extensions = {}

    def load_extension(self, name: str, module):
        self.extensions[name] = module

extension_manager = ExtensionManager()