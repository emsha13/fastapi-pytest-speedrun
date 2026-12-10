"""The application a test talks to."""
import pytest

from asgi_lifespan import LifespanManager

from app.db import engine
from app.main import create_app
from tests.harness import options

_cached = None


def shared_app():
    """One application for the whole run. Building one costs twice: `create_app` registers the
    routes, and FastAPI's first request through them prepares their validation. The lifespan
    still starts and stops around each test."""
    global _cached
    if _cached is None:
        _cached = create_app()
    return _cached


class _KeptEngine:
    """Stands in for the engine during a test when the pool is shared by the run. It connects as
    the engine does, and its `dispose` is empty: the lifespan's shutdown would otherwise close
    the pool that the next test needs."""
    connect = engine.connect

    async def dispose(self):
        pass


@pytest.fixture
async def app(monkeypatch):
    if options.loop == 'session':
        monkeypatch.setattr('app.main.engine', _KeptEngine())
    application = shared_app() if options.app == 'shared' else create_app()
    async with LifespanManager(application):
        yield application
