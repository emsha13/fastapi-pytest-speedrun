"""Puts the harness together out of `tests/harness/`, by the choices HARNESS names.

The order of the first lines matters: which database the engine is built for, what a password hash
costs and whether the workspace is wired in are all settled when the application's modules are
imported (`app.db`, `app.security`, `app.main`), so all three are decided before that. Only
`app.settings` comes first, because it is what they are decided in.
"""
import asyncio

from app.settings import settings
from tests.harness import options
from tests.harness.database import point_at_the_test_database
from tests.harness.hashing import set_the_cost
from tests.harness.imports import load_the_sdks

point_at_the_test_database()
set_the_cost()
settings.WORKSPACE = options.size == 'large'
load_the_sdks()

from tests.harness import database                                                              # noqa: E402
from tests.harness.application import *                                                         # noqa: E402, F401, F403
from tests.harness.cleaning import *                                                            # noqa: E402, F401, F403
from tests.harness.clock import *                                                               # noqa: E402, F401, F403
from tests.harness.pool import *                                                                # noqa: E402, F401, F403
from tests.fixtures import *                                                                    # noqa: E402, F401, F403


def runs_no_test(config) -> bool:
    """True in the main process of a pytest-xdist run. It only hands out tests; the workers run
    them, and every worker creates and drops its own database."""
    return bool(getattr(config.option, 'numprocesses', None)) and not hasattr(config, 'workerinput')


def is_a_worker(config) -> bool:
    return hasattr(config, 'workerinput')


def pytest_configure(config):
    config.addinivalue_line('markers', 'freeze_time(moment): stop the clock for this test, at `moment` if given, else now')
    assert config.getini('asyncio_default_test_loop_scope') == options.loop, (
        f'HARNESS says loop={options.loop} and pytest was told otherwise: run it with `python speedrun.py`'
    )
    # The template is built by whoever starts the run — the controller, or the one process.
    if options.schema == 'template' and not is_a_worker(config):
        asyncio.run(database.create_template())
    if not runs_no_test(config):
        asyncio.run(database.create_database())


def pytest_unconfigure(config):
    if not runs_no_test(config):
        asyncio.run(database.drop_database())
    if options.schema == 'template' and not is_a_worker(config):
        asyncio.run(database.drop_template())


def pytest_collection_modifyitems(items):
    stop_the_clock_for(items)                                                                   # noqa: F405
