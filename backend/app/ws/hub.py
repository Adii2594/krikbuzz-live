"""Tells connected sockets that a new ball has been saved. It carries no data."""
import asyncio
from collections import defaultdict


class Hub:
    def __init__(self) -> None:
        self.listeners: defaultdict[str, set[asyncio.Event]] = defaultdict(set)

    def subscribe(self, match_id: str) -> asyncio.Event:
        wake = asyncio.Event()
        self.listeners[match_id].add(wake)
        return wake

    def unsubscribe(self, match_id: str, wake: asyncio.Event) -> None:
        self.listeners[match_id].discard(wake)

    def notify(self, match_id: str) -> None:
        # Never waits on a client, so a slow fan cannot delay the simulator.
        for wake in self.listeners.get(match_id, ()):
            wake.set()


hub = Hub()
