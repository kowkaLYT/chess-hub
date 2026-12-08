"""Допоміжні функції нормалізації та валідації облікових даних."""

import re

# Дозволені символи імені користувача: латинські літери, цифри, підкреслення та дефіс
_USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{3,32}$")


def normalize_email(email: str) -> str:
    """Очищує пробіли та приводить email до нижнього регістру."""
    return email.strip().lower()


def normalize_username(username: str) -> str:
    """Очищує зайві пробіли навколо імені користувача."""
    return username.strip()


def normalize_identifier(identifier: str) -> str:
    """Нормалізує ідентифікатор входу (email у нижній регістр або обрізаний username)."""
    cleaned = identifier.strip()
    if "@" in cleaned:
        return cleaned.lower()
    return cleaned


def validate_username(username: str) -> str:
    """Перевіряє довжину (3-32) та допустимі символи імені користувача."""
    if not _USERNAME_PATTERN.match(username):
        raise ValueError(
            "Ім'я користувача має містити від 3 до 32 символів: "
            "латинські літери, цифри, '_' або '-'."
        )
    return username


def validate_password_strength(password: str) -> str:
    """Перевіряє мінімальні вимоги до складності пароля."""
    if len(password) < 8 or len(password) > 128:
        raise ValueError("Пароль має містити від 8 до 128 символів.")
    has_letter = any(char.isalpha() for char in password)
    has_digit = any(char.isdigit() for char in password)
    if not (has_letter and has_digit):
        raise ValueError("Пароль має містити щонайменше одну літеру та одну цифру.")
    return password
