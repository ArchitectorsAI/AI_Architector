import ast


class CodeParser:

  def __init__(self):
    pass

  def extract_functions(self, code_str: str) -> list:
    try:
      tree = ast.parse(code_str)
      functions = [
          node.name
          for node in ast.walk(tree)
          if isinstance(node, ast.FunctionDef)
      ]
      return functions
    except SyntaxError:
      return []


code_parser = CodeParser()