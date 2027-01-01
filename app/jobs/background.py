"""The job worker and the timer sweep inside the server process (RUN_WORKER=true), for a one-command local run.

In production the worker stays its own process: python -m app.jobs.runner
"""
import asyncio
import contextlib
import logging

from app.jobs.runner import POLL_SECONDS, enqueue, run_once

log = logging.getLogger(__name__)
TIMER_SECONDS = 60
RETENTION_SECONDS = 86_400  # the retention and learning refresh jobs run once a day


async def _loop(engine, config) -> None:
    clock = asyncio.get_running_loop().time
    swept = kept = refreshed = None
    while True:
        try:
            if kept is None or clock() - kept >= RETENTION_SECONDS:
                await asyncio.to_thread(enqueue, engine, "retention", {})
                kept = clock()
            if refreshed is None or clock() - refreshed >= RETENTION_SECONDS:
                await asyncio.to_thread(enqueue, engine, "learning_refresh", {})
                refreshed = clock()
            if swept is None or clock() - swept >= TIMER_SECONDS:
                await asyncio.to_thread(enqueue, engine, "ticket_timers", {})
                swept = clock()
            if not await asyncio.to_thread(run_once, engine, config):
                await asyncio.sleep(POLL_SECONDS)
        except Exception:  # the database may be briefly away; the loop must go on
            log.exception("background worker")
            await asyncio.sleep(POLL_SECONDS)


@contextlib.asynccontextmanager
async def worker(engine, config):
    task = asyncio.create_task(_loop(engine, config))
    try:
        yield
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
