# -*- coding: utf-8 -*-
"""Deterministic, offline Python templates used when the local model is absent."""
from __future__ import annotations

import re


def _has(text: str, *terms: str) -> bool:
    return any(term in text for term in terms)


def generate_python_fallback(prompt: str, sample_input: str = "") -> str:
    """Return a runnable, safe Python draft for common offline tasks."""
    text = (prompt or "").lower()

    if _has(text, "середн", "average", "mean") and _has(text, "сум", "sum"):
        return '''import sys

def main():
    values = list(map(int, sys.stdin.buffer.read().split()))
    if not values:
        return
    print(sum(values))
    print(f"{sum(values) / len(values):.6f}")

if __name__ == "__main__":
    main()
'''
    if _has(text, "калькулятор", "calculator") and _has(text, "відсот", "процент", "percent"):
        return '''import sys


def calculate_total(base: float, percent: float) -> float:
    """Return the amount after adding the requested percentage."""
    if base < 0 or percent < 0:
        raise ValueError("Сума та відсоток не можуть бути від'ємними")
    return base + base * percent / 100


def main() -> None:
    values = sys.argv[1:]
    if len(values) < 2:
        values = sys.stdin.read().split()
    if len(values) < 2:
        print("Вкажіть суму та відсоток: python main.py 1250 15")
        return
    try:
        base = float(values[0].replace(",", "."))
        percent = float(values[1].replace(",", "."))
        total = calculate_total(base, percent)
    except ValueError as error:
        print(f"Помилка введення: {error}")
        return
    print(f"Результат: {total:.2f}")


if __name__ == "__main__":
    main()
'''
    if _has(text, "telegram", "телеграм", "bot"):
        return '''import sys


def handle_message(text: str) -> str:
    """Map Telegram command text to a deterministic bot response."""
    command = text.strip().lower()
    if command == "/start":
        return "Вітаю! Я готовий допомогти. Напишіть /help."
    if command == "/help":
        return "Доступні команди: /start, /help. Надішліть текст — я повторю його."
    return f"Ви сказали: {text.strip()}"


def main() -> None:
    sample = sys.stdin.read().strip() or "/start"
    print(handle_message(sample))


if __name__ == "__main__":
    main()
'''
    if _has(text, "сум", "sum"):
        return '''import sys

def main():
    values = list(map(int, sys.stdin.buffer.read().split()))
    print(sum(values))

if __name__ == "__main__":
    main()
'''
    if _has(text, "прост", "prime"):
        return '''import sys

def is_prime(number):
    if number < 2:
        return False
    if number % 2 == 0:
        return number == 2
    divisor = 3
    while divisor * divisor <= number:
        if number % divisor == 0:
            return False
        divisor += 2
    return True

def main():
    number = int(sys.stdin.buffer.readline())
    print("YES" if is_prime(number) else "NO")

if __name__ == "__main__":
    main()
'''
    if _has(text, "фібонач", "fibonacci"):
        return '''import sys

def main():
    count = int(sys.stdin.buffer.readline())
    if count <= 0:
        return
    first, second = 0, 1
    result = []
    for _ in range(count):
        result.append(str(first))
        first, second = second, first + second
    print(" ".join(result))

if __name__ == "__main__":
    main()
'''
    if _has(text, "факторі", "factorial"):
        return '''import sys

def main():
    number = int(sys.stdin.buffer.readline())
    if number < 0:
        print(0)
        return
    result = 1
    for value in range(2, number + 1):
        result *= value
    print(result)

if __name__ == "__main__":
    main()
'''
    if _has(text, "паліндром", "palindrome"):
        return '''import sys

def main():
    text = "".join(sys.stdin.read().lower().split())
    print("YES" if text == text[::-1] else "NO")

if __name__ == "__main__":
    main()
'''
    if _has(text, "реверс", "reverse", "переворот"):
        return '''import sys

def main():
    text = sys.stdin.readline().rstrip("\\n")
    print(text[::-1])

if __name__ == "__main__":
    main()
'''
    if _has(text, "максим", "maximum", "max") or _has(text, "мінім", "minimum", "min"):
        use_max = _has(text, "максим", "maximum", "max")
        function = "max" if use_max else "min"
        return f'''import sys

def main():
    values = list(map(int, sys.stdin.buffer.read().split()))
    print({function}(values) if values else 0)

if __name__ == "__main__":
    main()
'''
    if _has(text, "парн", "even") and _has(text, "непарн", "odd"):
        return '''import sys

def main():
    values = list(map(int, sys.stdin.buffer.read().split()))
    print(sum(value % 2 == 0 for value in values))
    print(sum(value % 2 != 0 for value in values))

if __name__ == "__main__":
    main()
'''
    if _has(text, "квадратн", "quadratic"):
        return '''import math
import sys

def main():
    a, b, c = map(float, sys.stdin.buffer.read().split())
    discriminant = b * b - 4 * a * c
    if discriminant < 0:
        print("NO REAL ROOTS")
        return
    root = math.sqrt(discriminant)
    print(f"{(-b - root) / (2 * a):.10f}")
    print(f"{(-b + root) / (2 * a):.10f}")

if __name__ == "__main__":
    main()
'''
    if _has(text, "температур", "temperature", "celsius", "fahrenheit"):
        return '''import sys

def main():
    value = float(sys.stdin.buffer.readline().strip())
    print(f"{value * 9 / 5 + 32:.2f}")

if __name__ == "__main__":
    main()
'''

    safe_prompt = re.sub(r"[\r\n]+", " ", prompt or "offline task").strip()
    safe_prompt = safe_prompt.replace('"""', "'''")[:180]
    return f'''import sys

def main():
    data = sys.stdin.read().strip()
    if not data:
        print("")
        return
    tokens = data.split()
    numbers = []
    for token in tokens:
        try:
            numbers.append(float(token))
        except ValueError:
            pass
    if numbers:
        print(f"count={{len(numbers)}}")
        print(f"sum={{sum(numbers):.6f}}")
        print(f"min={{min(numbers):.6f}}")
        print(f"max={{max(numbers):.6f}}")
    else:
        print(data)

# Offline draft for: {safe_prompt}
if __name__ == "__main__":
    main()
'''
