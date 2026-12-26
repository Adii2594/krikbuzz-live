"""Keeps at most one simulator loop running in this server process."""
import asyncio
import logging
import random

from app.core.config import settings
from app.db.session import SessionLocal
from app.models import Match
from app.simulator.engine import DEMO_ID, bowl_next_ball
from app.ws.hub import hub

logger = logging.getLogger("krikbuzz")
MAX_INTERVAL = 2.5  # leaves headroom for "a ball at least every 3 seconds"


class Simulator:
    def __init__(self) -> None:
        self.task: asyncio.Task | None = None
        self.stop_event = asyncio.Event()
        self.lock = asyncio.Lock()
        self.rng = random.Random()

    @property
    def running(self) -> bool:
        return self.task is not None and not self.task.done()

    async def start(self) -> bool:
        async with self.lock:
            if self.running:
                return False
            self.stop_event = asyncio.Event()
            self.task = asyncio.create_task(self._loop())
            return True

    async def stop(self, pause: bool = True) -> bool:
        async with self.lock:
            if not self.running:
                return False
            self.stop_event.set()
            await self.task  # lets a ball that is being saved finish first
            if pause:
                with SessionLocal.begin() as db:
                    match = db.get(Match, DEMO_ID)
                    if match.status == "live":
                        match.status = "paused"
            return True

    async def _loop(self) -> None:
        interval = min(settings.ball_interval_seconds, MAX_INTERVAL)
        clock = asyncio.get_running_loop()
        while not self.stop_event.is_set():
            started = clock.time()
            try:
                await asyncio.to_thread(bowl_next_ball, self.rng)
                hub.notify(DEMO_ID)  # the ball is already committed
            except Exception:
                logger.exception("Simulator could not bowl a ball; will retry")
            wait = max(0, interval - (clock.time() - started))
            try:
                await asyncio.wait_for(self.stop_event.wait(), wait)
            except TimeoutError:
                pass


simulator = Simulator()
