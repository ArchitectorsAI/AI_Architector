import unittest
from security.code_executor import code_executor
from generators.name_generator import name_generator


class TestAIArchitector(unittest.TestCase):

  def test_code_execution(self):
    code = "print(2 + 2)"
    result = code_executor.execute_code(code)
    self.assertEqual(result, "4")

  def test_name_generator(self):
    name = name_generator.generate_from_prompt(
        "калькулятор відсотків", "DefaultApp"
    )
    self.assertTrue(len(name) > 0)


if __name__ == "__main__":
  unittest.main()