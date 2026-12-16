class CodeViewer:
    def format_code(self, code_str: str) -> str:
        return f"=== CODE VIEWER ===\n{code_str}\n===================="

code_viewer = CodeViewer()