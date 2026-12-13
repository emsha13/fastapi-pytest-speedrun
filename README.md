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
| + the database emptied in one round trip<br>`slow,hash=cheap,app=shared,clean=one_string` | 515.8 | 250.6 | 5 | ×2.06 | ×13.7 |
| + commits that do not wait for the disk<br>`slow,hash=cheap,app=shared,clean=one_string,commit=async` | 397.5 | 393.9 | 5 | ×1.01 | ×13.8 |
| + only the tables with a row emptied<br>`slow,hash=cheap,app=shared,clean=exists,commit=async` | 289.6 | 294.0 | 5 | ×0.99 | ×13.6 |
| + time-machine instead of freezegun<br>`fast,freeze=all,loop=function,imports=eager` | 327.5 | 245.9 | 5 | ×1.33 | ×18.2 |
| + the SDKs loaded only where they are called<br>`fast,freeze=all,loop=function` | 228.9 | 219.7 | 5 | ×1.04 | ×18.9 |
| + the clock stopped only where a test reads it<br>`fast,loop=function` | 203.7 | 204.4 | 5 | ×1.00 | ×18.9 |
| + one event loop, one connection pool<br>`fast` | 212.2 | 84.8 | 5 | ×2.50 | ×47.2 |
| + a process per core<br>`fast,workers=auto` | 110.3 | 59.7 | 5 | ×1.85 | ×87.2 |
| + the schema copied from a template<br>`fast,workers=auto,schema=template` | 50.1 | 49.2 | 5 | ×1.02 | ×88.8 |

### The slow harness with one brake taken off

| Change | the slow harness, s | With the change, s | Runs of each | Faster by |
|---|---:|---:|---:|---:|
| bcrypt at its lowest cost<br>`slow,hash=cheap` | 4157.6 | 1122.4 | 2 | ×3.70 |
| the fixtures' hash computed once<br>`slow,hash=cached` | 3942.0 | 1180.1 | 2 | ×3.34 |
| one application for the run<br>`slow,app=shared` | 4917.4 | 4295.0 | 2 | ×1.14 |
| the database emptied in one round trip<br>`slow,clean=one_string` | 4186.0 | 3841.4 | 2 | ×1.09 |
| the database emptied by TRUNCATE<br>`slow,clean=truncate` | 4228.6 | 4410.5 | 2 | ×0.96 |
| only the tables with a row emptied<br>`slow,clean=exists` | 3943.6 | 3681.2 | 2 | ×1.07 |
| commits that do not wait for the disk<br>`slow,commit=async` | 3882.4 | 3866.4 | 2 | ×1.00 |
| time-machine instead of freezegun<br>`slow,clock=time_machine` | 3948.6 | 3850.5 | 2 | ×1.03 |
| the clock stopped only where a test reads it<br>`slow,freeze=marked` | 3958.6 | 3842.7 | 2 | ×1.03 |
| time-machine and one event loop<br>`slow,clock=time_machine,loop=session` | 4596.0 | 4321.1 | 2 | ×1.06 |
| the SDKs loaded only where they are called<br>`slow,imports=lazy` | 3943.3 | 3873.2 | 2 | ×1.02 |
| a process per core<br>`slow,workers=auto` | 4984.9 | 1508.5 | 2 | ×3.30 |

### The fast harness with one brake put back

| Change | the fast harness, s | With the change, s | Runs of each | Slower by |
|---|---:|---:|---:|---:|
| bcrypt as in production<br>`fast,hash=prod` | 82.7 | 3036.6 | 2 | ×36.71 |
| bcrypt as in production, the fixtures' hash computed once<br>`fast,hash=cached` | 70.6 | 248.9 | 2 | ×3.53 |
| an application per test<br>`fast,app=per_test` | 80.7 | 477.6 | 5 | ×5.92 |
| the database emptied table by table<br>`fast,clean=per_table` | 104.9 | 527.3 | 5 | ×5.03 |
| every table emptied, in one round trip<br>`fast,clean=one_string` | 84.4 | 86.7 | 5 | ×1.03 |
| the database emptied by TRUNCATE<br>`fast,clean=truncate` | 72.2 | 730.2 | 5 | ×10.12 |
| commits that wait for the disk<br>`fast,commit=sync` | 85.7 | 85.1 | 5 | ×0.99 |
| freezegun<br>`fast,clock=freezegun` | 85.7 | 87.4 | 5 | ×1.02 |
| the clock stopped for every test<br>`fast,freeze=all` | 86.7 | 87.6 | 5 | ×1.01 |
| the SDKs loaded with the application<br>`fast,imports=eager` | 87.1 | 90.5 | 5 | ×1.04 |
| an event loop per test<br>`fast,loop=function` | 84.8 | 212.2 | 5 | ×2.50 |
<!-- /numbers -->

Runs: [48608383061](https://github.com/emsha13/fastapi-pytest-speedrun/actions/runs/48608383061),
[48610952130](https://github.com/emsha13/fastapi-pytest-speedrun/actions/runs/48610952130),
[48767087605](https://github.com/emsha13/fastapi-pytest-speedrun/actions/runs/48767087605) (four of
the pairs run again).

Three series, because the changes do not add up. Each brake hides the others: with all of them on,
taking one off gives little, and with all of them off, putting one back costs a lot. bcrypt at
production cost is worth ×3.7 in the slow harness and ×37 in the fast one; an application per test,
×1.1 and ×6; emptying the database table by table, ×1.1 and ×3.6–5. So there is the usual walk —
one change after another — and two more: the slow harness with one brake taken off, and the fast
harness with one brake put back.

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

Emptying the database grows with the application. At 201 tables, the database emptied in one round
trip is among the biggest of the changes: emptied table by table, the fast harness is ×3.6 to ×5
slower, by the run. On the same 1,325 tests of accounts, emptied table by table is ×1.08 slower on
the small application, with six tables, and ×5.4 on the large one (runs
[48799547939](https://github.com/emsha13/fastapi-pytest-speedrun/actions/runs/48799547939) and
[48799561359](https://github.com/emsha13/fastapi-pytest-speedrun/actions/runs/48799561359), five
rounds each). `TRUNCATE` gets worse with every table: it is the slowest way to empty two hundred
tables of three rows each, ×6 to ×10 slower than the fast way.

Some choices are here although they give next to nothing, because they are what gets suggested,
and the numbers say why:

- **Commits that do not wait for the disk**, ×0.99–1.01 either way. A test commits a few times,
  and on the runners a wait for the disk is short; it adds up to less than one runner differs from
  another.
- **Only the tables with a row emptied**, ×0.99–1.07. A `DELETE` over an empty table is already
  cheap once all of them go in one round trip; asking which tables have a row costs nearly what
  it saves.
- **time-machine, the clock stopped only where it is read, the SDKs loaded only where they are
  called** — each ×1.00–1.04 by itself. freezegun's cost is the number of modules loaded times
  the number of times the clock is stopped and let go, so it takes all three to make it big: with
  the SDKs loaded (4,430 modules against 963) and the clock stopped for every test, going over to
  time-machine is ×1.3. Take away any one of the three and the other two are cheap.
- **The schema copied from a template**, ×1.02. A process builds its schema once, in a few
  seconds; there is little to save until the schema has many migrations. That is with four
  processes, as many as the runner has cores. With more, the template is what keeps the run from
  failing at the start — see the next section.

## More processes than the lock table has room for

A table made in a transaction stays locked until the transaction ends, and so do its indexes,
sequences and types. `create_all` builds the whole schema in one transaction, so at its end it
holds a lock on every object of the schema: one build of this one holds **3,369 locks** at the
peak (`scripts/locks.py`). Postgres keeps the locks of every connection in one table in shared
memory, sized when the server starts: `max_locks_per_transaction` for each connection the server
can have, not for each transaction. As it comes, that is 64 × some 136 — room for about 8,700.
One transaction may take far more than 64 while the others leave room, so a single build passes,
and two at their peak together do; three do not fit.

Under pytest-xdist every process builds its schema at the start, all of them at about the same
time; a build holds all its locks only at its end, so the run fails when enough of the builds end
together. Measured by the [locks workflow](.github/workflows/locks.yml), run
[48799567587](https://github.com/emsha13/fastapi-pytest-speedrun/actions/runs/48799567587):
Postgres as it comes, only `tests/units` — whatever fails, fails before the first test — five runs
of each harness, in turns. The runner has four cores, so the processes here are more than it has;
the lock table is the server's, whatever the cores.

| Processes | Each builds its schema<br>`fast,workers=N` | Each copies a template<br>`fast,workers=N,schema=template` |
|---:|---|---|
| 4 | 5 passed of 5 | 5 passed of 5 |
| 8 | 3 passed of 5 | 5 passed of 5 |
| 16 | 0 passed of 5 | 5 passed of 5 |
| 24 | 0 passed of 5 | 5 passed of 5 |

A process that fails says it in Postgres's words — `out of shared memory`, `You might need to
increase "max_locks_per_transaction"` — though no memory has run out. At eight processes it fails
only when enough of the builds meet, which makes it look like chance. The template is built once,
by the process that starts the run, before any worker; `CREATE DATABASE … TEMPLATE` copies it a
table at a time and never holds a lock on all of them at once. The other ways out are to raise
`max_locks_per_transaction`, which needs a restart of the server, or to run fewer processes.

The limit is not the cores but the server the processes share: a machine with sixteen cores and
`-n auto` meets it with no change to the tests.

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

**`clean`.** Before each test every table is emptied. Through SQLAlchemy that is a statement and a
round trip per table; asyncpg takes one string of all the statements and runs it in one. This
grows with the number of tables. A test writes to a handful of the tables, so the fast way first
asks, in one query, which tables have a row, and empties only those; `one_string` empties every
table. `TRUNCATE` is there because it is the first thing everybody suggests.

**`clock`.** freezegun stops the clock by finding every loaded module that holds `datetime`, `date`
or `time` and swapping the reference, at every start and every stop; the more is imported, the
longer it takes. time-machine patches the C functions once. The tests are the same under both: the
fixture gives them `freezer.tick()` and `freezer.move_to()`. There is a second difference:
freezegun also stops `time.monotonic`, the event loop's own clock, so under it a timeout never
fires and a test that should fail hangs instead.

**`freeze`.** A suite ends up with the clock stopped for every test when the mark is put on whole
modules to be safe. Under `marked` only the tests that read the clock have it stopped.

**`imports`.** The application imports the SDKs of the services outside — anthropic, boto3,
stripe — inside the functions that call them (`app/workspace/outside.py`), and the tests call none
of them. The usual way is to import them at the top of the module, and then every test process
loads some 3,500 modules more, and freezegun goes through every one of them each time it stops the
clock or lets it go. Under `eager` the harness loads them before the first test, as such an
application would.

**`loop`.** pytest-asyncio gives every test a new event loop by default, and an asyncpg connection
belongs to the loop that opened it — so the pool is thrown away after every test and each test
opens its own connections. With one loop for the session the pool lives as long as the run. Two
things come with it: the application's shutdown must not dispose of the engine, and a task a test
forgot must be cancelled before the next test.

**`workers`.** pytest-xdist, with a database per worker: the worker's id goes on the end of the
database's name before the engine is built. It multiplies whatever the other choices left, and it
is the one choice that costs memory. Besides `1` and `auto` it takes a number, `workers=16`.

**`schema`.** With a process per core every worker builds the schema for itself. A template
database is built once, and `CREATE DATABASE … TEMPLATE` copies it. This grows with the size of
the schema and the number of migrations — and decides whether more than a few processes start at
all (see above). Postgres will not copy a template somebody is connected to: a database browser
left open on it breaks the copy.

## How to find where the time goes

What worked: timing every fixture's setup with a `pytest_fixture_setup` hook wrapper, and
comparing the first request to a fresh application with the second. What did not: `--durations`
and the cumulative times of coroutines out of cProfile. One trap: under freezegun
`time.perf_counter` is stopped too, so a fixture timed with it takes no time at all — measure
with `time.clock_gettime(time.CLOCK_MONOTONIC)`.
