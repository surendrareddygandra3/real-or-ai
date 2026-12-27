"""Passwords, recovery codes and login keys: how they are made, scrambled and compared."""

import hashlib
import secrets
import unicodedata
from threading import Semaphore

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

SHORTEST_PASSWORD = 8
LONGEST_PASSWORD = 128

# The first passwords that somebody would try
COMMON_PASSWORDS = {
    *("password", "password1", "password12", "password123", "password1234", "passw0rd"),
    *("p@ssw0rd", "p@ssword", "pass@123", "pass1234", "admin123", "admin1234", "admin@123"),
    *("12345678", "123456789", "1234567890", "0123456789", "87654321", "987654321", "0987654321"),
    *("11111111", "00000000", "88888888", "12341234", "11223344", "123123123", "12344321"),
    *("qwertyui", "qwertyuiop", "qwerty12", "qwerty123", "qwerty1234", "1q2w3e4r", "1qaz2wsx"),
    *("asdfghjk", "asdfghjkl", "zxcvbnm1", "abcd1234", "abc12345", "abcdefgh", "a1b2c3d4"),
    *("iloveyou", "sunshine", "princess", "football", "baseball", "superman", "computer"),
    *("welcome1", "welcome123", "welcome@123", "letmein1", "trustno1", "changeme", "india123"),
    *("india@123", "krishna123", "cricket123", "test1234", "test@123", "user1234", "student123"),
}

# Without letters and digits that look alike: I, L, O and U
CODE_LETTERS = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
CODE_LENGTH, GROUP_LENGTH = 20, 5

# Argon2id with the settings that its makers advise. One password takes about 0.1 s and 64 MB on
# purpose, so that guessing is slow. Only two at a time, so that the memory cannot run full
_hasher = PasswordHasher()
_two_at_a_time = Semaphore(2)


def find_password_problem(password: str, email: str) -> str | None:
    """Return why a new password is not good enough, or None if it is fine."""
    if len(password) < SHORTEST_PASSWORD:
        return f"The password is too short. Use at least {SHORTEST_PASSWORD} characters."
    if len(password) > LONGEST_PASSWORD:
        return f"The password is too long. Use at most {LONGEST_PASSWORD} characters."
    simple = password.lower().strip()
    if simple in COMMON_PASSWORDS or len(set(simple)) < 3:
        return "Many people use this password, so it is easy to guess. Choose another one."
    if simple in (email, email.split("@")[0]):
        return "The password must not be the same as your email. Choose another one."
    return None


def _same_form(password: str) -> str:
    # The same letter can be stored in different ways on a phone and on a laptop
    return unicodedata.normalize("NFKC", password)


def scramble_password(password: str) -> str:
    """Scramble a password so that nobody can turn it back."""
    with _two_at_a_time:
        return _hasher.hash(_same_form(password))


def is_password(password: str, password_hash: str) -> bool:
    """Return True if this is the password that was scrambled."""
    if len(password) > LONGEST_PASSWORD:
        return False
    with _two_at_a_time:
        try:
            return _hasher.verify(password_hash, _same_form(password))
        except (VerificationError, InvalidHashError):
            return False


# Compared when an email has no account. The answer then takes as long as for a real account, so
# nobody can find out from the time which emails have one
NO_ACCOUNT_HASH = scramble_password(secrets.token_urlsafe())


def scramble_key(key: str) -> str:
    """Scramble a long random key or code. A fast way is safe here, because nobody can guess it."""
    return hashlib.sha256(key.encode()).hexdigest()


def make_login_key() -> str:
    """Return a new random key for one login."""
    return secrets.token_urlsafe(32)


def make_recovery_code() -> str:
    """Return a new random code, such as 7KQ2M-XV90B-3TRHD-W5JZ8."""
    code = "".join(secrets.choice(CODE_LETTERS) for _ in range(CODE_LENGTH))
    return "-".join(code[i : i + GROUP_LENGTH] for i in range(0, CODE_LENGTH, GROUP_LENGTH))


def scramble_recovery_code(code: str) -> str:
    """Scramble a recovery code. Small letters, spaces and look-alike letters are fine."""
    simple = "".join(letter for letter in code.upper() if letter.isalnum())
    return scramble_key(simple.translate(str.maketrans("OIL", "011")))


def is_recovery_code(code: str, recovery_hash: str) -> bool:
    """Return True if this is the recovery code of the user."""
    return secrets.compare_digest(scramble_recovery_code(code), recovery_hash)
