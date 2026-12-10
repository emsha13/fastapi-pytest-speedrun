"""What a password hash costs the suite.

bcrypt is slow on purpose: at the cost the application hashes with, a hash is a quarter of a
second. A test makes a user or two and signs in, so it pays that two or three times over.
"""
import functools

import bcrypt

from tests.harness import options


def set_the_cost() -> None:
    """Called before `app.security` is imported: it hashes a password at import."""
    if options.hash == 'cheap':
        # Four rounds, bcrypt's minimum. The hashes stay real: salted, and verified by the same
        # `checkpw`, which takes the cost from the hash itself. A high cost only slows down
        # someone guessing passwords, which no test does. The application's code is not touched.
        original = bcrypt.gensalt
        bcrypt.gensalt = lambda rounds=4, prefix=b'2b': original(rounds, prefix)


def hash_for_a_fixture(password: str) -> str:
    """The hash a fixture stores for a user it creates."""
    from app.security import hash_password

    if options.hash == 'cached':
        # The half-measure: the fixtures' users nearly all have one password, so its hash is
        # computed once a process. Every sign-in still checks a password at full cost, and so does
        # every hash the application itself makes.
        return _hashed_once(password)
    return hash_password(password)


@functools.cache
def _hashed_once(password: str) -> str:
    from app.security import hash_password

    return hash_password(password)
