"""The stopped clock: the `freezer` fixture and the `freeze_time` mark.

Both libraries give a test the same two things — `freezer.tick(seconds)` and
`freezer.move_to(moment)` — so no test knows which one is underneath.

freezegun stops the clock by finding every loaded module that holds `datetime`, `date` or `time`
and swapping the reference, at every start and every stop. time-machine patches the C functions
once, and stopping the clock costs a fraction of a millisecond.

They differ in one more thing. freezegun stops `time.monotonic` too, and that is the event loop's
own clock: under it a timeout never fires, and a test that should fail hangs instead. time-machine
with `tick=False` stops the calendar and leaves the monotonic clock running.
"""
from datetime import UTC, datetime

import pytest

from tests.harness import options


def in_utc(moment) -> datetime:
    """Turns what a test passes (an ISO string or a datetime, aware or naive) into an aware UTC
    datetime. Naive values are taken as UTC."""
    if isinstance(moment, str):
        moment = datetime.fromisoformat(moment)
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


class _TimeMachineFreezer:
    """freezegun's `tick` and `move_to`, done with time-machine, so tests need not know which."""

    def __init__(self, travel):
        self.travel = travel

    def tick(self, delta=1) -> None:
        """Seconds, or a `timedelta`, forward."""
        self.travel.shift(delta)

    def move_to(self, moment) -> None:
        self.travel.move_to(in_utc(moment))


@pytest.fixture
def freezer(request):
    """Stops the clock for the test: at the time given to `@pytest.mark.freeze_time`, else now."""
    mark = request.node.get_closest_marker('freeze_time')
    moment = datetime.now(UTC)
    if mark and mark.args:
        moment = in_utc(mark.args[0])
    if options.clock == 'freezegun':
        import freezegun

        with freezegun.freeze_time(moment) as frozen:
            yield frozen
    else:
        import time_machine

        with time_machine.travel(moment, tick=False) as travel:
            yield _TimeMachineFreezer(travel)


def stop_the_clock_for(items) -> None:
    """Called at collection. The clock stops before any other fixture of the test is set up: the
    rows they write are dated by it."""
    for item in items:
        # `all` is how a suite ends up when the mark is put on whole modules to be safe.
        # The cases of one parametrized test share one list of fixture names: put first once.
        if options.freeze == 'all' or item.get_closest_marker('freeze_time'):
            if item.fixturenames[:1] != ['freezer']:
                item.fixturenames.insert(0, 'freezer')
