import random


class ProjectNameGenerator:

  def __init__(self):
    self.prefixes = ["AI", "Smart", "Olympiad", "Fast", "Core", "Cyber"]
    self.suffixes = [
        "Algorithm",
        "App",
        "Engine",
        "Workspace",
        "System",
        "Builder",
    ]

  def generate_name(self, base_text: str = "") -> str:
    if base_text.strip():
      cleaned = "".join(c for c in base_text.capitalize() if c.isalnum())
      return f"{cleaned}App"
    return f"{random.choice(self.prefixes)}{random.choice(self.suffixes)}"

  def generate_from_prompt(
      self, prompt: str, default_name: str = "App"
  ) -> str:
    if not prompt.strip():
      return default_name
    words = prompt.strip().split()
    if words:
      cleaned = "".join(
          c for c in words[0].capitalize() if c.isalnum()
      ) or default_name
      return f"{cleaned}App"
    return default_name


name_generator = ProjectNameGenerator()