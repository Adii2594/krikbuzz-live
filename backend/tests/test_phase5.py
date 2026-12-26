import random
import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.db.base import Base
from app.db.session import engine
from app.main import app
from app.simulator.engine import bowl_next_ball
from app.simulator.runner import simulator
from app.ws.hub import hub

Base.metadata.create_all(engine)


def bowl(client, count):
    rng = random.Random(5)
    for _ in range(count):
        seq = bowl_next_ball(rng)
        client.portal.call(hub.notify, "demo")
    return seq


def seqs(socket, count):
    return [socket.receive_json()["seq"] for _ in range(count)]


def test_broadcast_and_replay():
    with TestClient(app) as client:
        start = bowl(client, 1)
        url = f"/ws?matchId=demo&since={start}"
        with client.websocket_connect(url) as a:
            a.receive_json()
            with client.websocket_connect(url) as b:
                b.receive_json()
                sent = time.monotonic()
                bowl(client, 1)
                assert seqs(a, 1) == seqs(b, 1) == [start + 1]
                assert time.monotonic() - sent < 1
            bowl(client, 3)  # b is away
            assert seqs(a, 3) == [start + 2, start + 3, start + 4]
            with client.websocket_connect(f"/ws?matchId=demo&since={start + 1}") as b:
                b.receive_json()
                assert seqs(b, 3) == [start + 2, start + 3, start + 4]
                bowl(client, 1)
                assert seqs(a, 1) == seqs(b, 1) == [start + 5]


def test_simulator_pushes_without_being_asked():
    with TestClient(app) as client:
        with client.websocket_connect("/ws?matchId=demo") as socket:
            socket.receive_json()
            client.portal.call(simulator.start)
            first = seqs(socket, 1)[0]
            began = time.monotonic()
            assert seqs(socket, 1) == [first + 1]
            assert time.monotonic() - began < 3.5
        client.portal.call(simulator.stop)


@pytest.mark.parametrize("query,code", [("matchId=none", 4404), ("matchId=demo&since=-1", 4400)])
def test_bad_requests(query, code):
    with TestClient(app) as client:
        with client.websocket_connect(f"/ws?{query}") as socket:
            with pytest.raises(WebSocketDisconnect) as closed:
                socket.receive_json()
            assert closed.value.code == code
