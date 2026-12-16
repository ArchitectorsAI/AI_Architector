class DebuggerTool:
    def inspect_state(self, obj) -> str:
        return f"Debug Inspection: Type -> {type(obj)}, Attributes -> {dir(obj)}"

debugger_tool = DebuggerTool()