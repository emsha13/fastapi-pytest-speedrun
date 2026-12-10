"""How long the engine's connections live.

pytest-asyncio gives every test a new event loop unless told otherwise, and an asyncpg connection
belongs to the loop that opened it. So with a loop per test the pool is thrown away after every
test and each test opens its own connections; with one loop for the session the pool lives as
long as the run. What a kept connection saves is more than its opening: a fresh Postgres backend
reads the catalogue of every table it touches anew.
"""
import asyncio

import pytest

from sqlalchemy import event

from app.db import engine
from tests.harness import options

if options.loop == 'function':

    @pytest.fixture(autouse=True)
    async def _fresh_connection_pool_per_test():
        yield
        # A connection carried over from the previous test would fail with "attached to a
        # different loop". Dropping the pool at teardown makes the next test open its own.
        await engine.dispose()

    # `engine.dispose()` swaps in a new pool and closes only the connections idle at that moment.
    # One still in use when it runs is handed back later to the old pool, which no one uses again,
    # and the server keeps it open until garbage collection. That happens every test: the test's
    # session opens before the application and closes after it, and the application's shutdown
    # disposes the engine in between. So each connection remembers its pool, and on check-in one
    # whose pool has been replaced is closed.
    @event.listens_for(engine.sync_engine, 'connect')
    def _remember_the_pool(dbapi_connection, connection_record):
        connection_record.info['pool'] = engine.pool

    @event.listens_for(engine.sync_engine, 'checkin')
    def _close_if_the_pool_was_replaced(dbapi_connection, connection_record):
        if connection_record.info.get('pool') is not engine.pool:
            connection_record.invalidate()

else:

    @pytest.fixture(scope='session', autouse=True)
    async def _one_pool_for_the_run():
        yield
        await engine.dispose()

    @pytest.fixture(autouse=True)
    async def _cancel_leftover_tasks():
        # With one loop for the run, a background task started by one test keeps going into the
        # next, where the database and the clock belong to another test. Cancel whatever is new.
        started = asyncio.all_tasks()
        yield
        me = asyncio.current_task()
        leftovers = [t for t in asyncio.all_tasks() if t not in started and t is not me and not t.done()]
        for t in leftovers:
            t.cancel()
        await asyncio.gather(*leftovers, return_exceptions=True)
