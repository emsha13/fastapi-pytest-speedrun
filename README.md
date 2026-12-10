# fastapi-pytest-speedrun

One FastAPI service, one test suite of 3,200 tests, and a test harness put together from
independent choices — each with a slow value and a fast one. The tests never change. What changes
is the harness under them, one choice at a time, and every combination is timed.

The service is a team workspace, built to the size at which the harness starts to matter: 201
tables and 360 routes. Underneath is the part nearly every application has — registration with a
mailed code, sign-in by address or by phone number, refresh tokens, password reset, changes of
password, address and number, sessions, request limits, users as an admin sees them. On top of it
are organisations with roles and invitations, projects and tasks, documents with versions, a
calendar with rooms, a help desk with deadlines, a CRM, invoices and payments, chat and
notifications, integrations, files, and reports. FastAPI, SQLAlchemy 2 (async), asyncpg, Postgres,
Redis, bcrypt, PyJWT. The tests go through the HTTP door against a real Postgres; Redis is a fake
one.

Most of the workspace's routes are the routine five — list, read, create, update, delete — and
come from one builder that reads the model (`app/workspace/crud.py`); the routes with rules of
their own are written by hand. The tests follow the same split: `tests/workspace/test_doors.py`
runs one set of tests over every table the builder made doors for, and a file a section tests
what that section does.

## The choices

| Choice | Slow | Fast | Where |
|---|---|---|---|
| `hash` | bcrypt at production cost | bcrypt at its lowest cost (or `cached`: the fixtures' hash computed once) | `tests/harness/hashing.py` |
| `app` | a new application for every test | one for the run | `tests/harness/application.py` |
| `clean` | a `DELETE` per table through SQLAlchemy | one string of `DELETE`s to the driver, for the tables with a row (or `one_string`: for every table; or `truncate`) | `tests/harness/cleaning.py` |
| `clock` | freezegun | time-machine | `tests/harness/clock.py` |
| `freeze` | the clock stopped for every test | only for the tests marked `freeze_time` | `tests/harness/clock.py` |
| `imports` | the SDKs of the services outside loaded with the application | only where they are called | `tests/harness/imports.py` |
| `commit` | a commit waits for the disk | it returns at once | `tests/harness/database.py` |
| `loop` | an event loop per test, and so a connection pool per test | one of each for the session | `tests/harness/pool.py` |
| `workers` | one process | one per core, a database each | `tests/harness/database.py` |
| `schema` | every process builds its schema | every process copies a template database | `tests/harness/database.py` |

Each module holds both ways side by side, with the reason in a comment.

## Run it

Postgres on `localhost` with user and password `postgres` (or your own in `.env`, see
`.env.example`), and [uv](https://docs.astral.sh/uv/). No Redis is needed.

    uv sync
    uv run pytest                                     # the fast harness, one process
    uv run python speedrun.py slow                    # the slow one, timed
    uv run python speedrun.py slow,hash=cheap fast    # any harnesses, one after another
    uv run python speedrun.py fast -- -x -k login     # what follows `--` goes to pytest

The suite creates the database `speedrun_test` at the start and drops it at the end.

## Where to look

    app/                  the service
    app/workspace/        the workspace: models, the builder of routine doors, the sections
    tests/api/            the tests of accounts and sign-in, through the application to the database
    tests/workspace/      the tests of the workspace, the same way
    tests/units/          the tests that touch neither
    tests/fixtures.py     users, client, tokens — the same under every harness
    tests/harness/        the choices
    tests/conftest.py     puts a harness together by the HARNESS environment variable
    speedrun.py           runs a harness and times it; holds the three series
