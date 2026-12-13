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

## The numbers

<!-- numbers -->
Measured by the [speedrun workflow](.github/workflows/speedrun.yml) on GitHub's standard runners,
3,206 tests, wall time of the whole `pytest` process. Every row is two harnesses run in turns on
one machine — the medians of each there and their ratio. Seconds from two different rows come
from two different machines and are not to be compared: the same harness on two machines differs
by more than most of these changes are worth. The ratios are what to read.

### One change after another

| Change | Before, s | After, s | Runs of each | This change | All so far |
|---|---:|---:|---:|---:|---:|
| + bcrypt at its lowest cost<br>`slow,hash=cheap` | 4157.6 | 1122.4 | 2 | ×3.70 | ×3.7 |
| + one application for the run<br>`slow,hash=cheap,app=shared` | 967.7 | 537.6 | 5 | ×1.80 | ×6.7 |

### The slow harness with one brake taken off

| Change | the slow harness, s | With the change, s | Runs of each | Faster by |
|---|---:|---:|---:|---:|
| bcrypt at its lowest cost<br>`slow,hash=cheap` | 4157.6 | 1122.4 | 2 | ×3.70 |
| the fixtures' hash computed once<br>`slow,hash=cached` | 3942.0 | 1180.1 | 2 | ×3.34 |
| one application for the run<br>`slow,app=shared` | 4917.4 | 4295.0 | 2 | ×1.14 |

### The fast harness with one brake put back

| Change | the fast harness, s | With the change, s | Runs of each | Slower by |
|---|---:|---:|---:|---:|
| bcrypt as in production<br>`fast,hash=prod` | 82.7 | 3036.6 | 2 | ×36.71 |
| bcrypt as in production, the fixtures' hash computed once<br>`fast,hash=cached` | 70.6 | 248.9 | 2 | ×3.53 |
| an application per test<br>`fast,app=per_test` | 80.7 | 477.6 | 5 | ×5.92 |
<!-- /numbers -->

Runs: [48608383061](https://github.com/emsha13/fastapi-pytest-speedrun/actions/runs/48608383061),
[48610952130](https://github.com/emsha13/fastapi-pytest-speedrun/actions/runs/48610952130).

Three series, because the changes do not add up. Each brake hides the others: with all of them on,
taking one off gives little, and with all of them off, putting one back costs a lot. bcrypt at
production cost is worth ×3.7 in the slow harness and ×37 in the fast one; an application per test,
×1.1 and ×6. So there is the usual walk — one change after another — and two more: the slow harness
with one brake taken off, and the fast harness with one brake put back.

The biggest brake is bcrypt. It is paid per user made and per sign-in, and a test of the
workspace makes the six people of an organisation, each with a hash of their own, as such
fixtures usually do. Taken off the slow harness it makes it ×3.7 faster; put back into the fast
one, ×37 slower. Computing the fixtures' hash once takes most of it away, and what is left is the
sign-ins.

An application per test makes the fast harness ×6 slower, and that is not the size of the
application by itself. The first request to a fresh application builds what FastAPI needs to
validate a route for every route of every router mounted up to the one the request reaches. The
routers of accounts are mounted first, so a test of accounts pays for 8 to 23 routes and a test of
the workspace for up to 361. On the same 1,325 tests of accounts an application per test is ×1.55
slower on the small application and ×1.66 on the large one (runs
[48799540239](https://github.com/emsha13/fastapi-pytest-speedrun/actions/runs/48799540239) and
[48799555115](https://github.com/emsha13/fastapi-pytest-speedrun/actions/runs/48799555115), five
rounds each); on the whole suite it is some 0.12 s a test, nearly all of it in the tests of the
workspace.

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

## What each choice is

**`hash`.** A password hash is slow on purpose: a quarter of a second at the default cost. A test
of accounts creates a user or two and signs in; a test of the workspace creates six people, each
with a hash of their own. Inside the suite
`bcrypt.gensalt` defaults to four rounds. The hashes are as real — salted, and checked by the same
`checkpw`, which reads the cost out of the hash — and the application's code is not touched.
`cached` is the half-measure for those who would rather not touch the cost: the hash the fixtures
store is computed once a process, and every sign-in still pays in full.

**`app`.** `create_app()` registers every route, and the first request FastAPI serves builds what
it needs to validate them. The harness builds the application once; the lifespan still runs
around every test. What a fresh application costs a test grows with how far down the list of
routers its requests go: FastAPI 0.165 builds a router's routes on the first request that passes
through it, and a request passes through every router mounted before the one that answers it.
