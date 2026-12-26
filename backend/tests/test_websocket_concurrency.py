import asyncio
import json
import socket
import time

import pytest
import uvicorn
import websockets

from app.services.simulator import simulator_manager


def _get_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.mark.asyncio
async def test_50_concurrent_websocket_clients_receive_all_balls_in_order(app_instance):
    app, TestingSession = app_instance
    port = _get_free_port()

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    server_task = asyncio.create_task(server.serve())

    # Wait until uvicorn is listening
    for _ in range(50):
        if server.started:
            break
        await asyncio.sleep(0.05)
    assert server.started, "Test uvicorn server failed to start"

    try:
        # Emit 2 initial balls so clients test replay (`since=0`) + live transition!
        db = TestingSession()
        try:
            await simulator_manager.emit_single_delivery(
                db, "demo", outcome={"runs": 4, "is_legal": True}, trigger_ai_commentary=False
            )
            await simulator_manager.emit_single_delivery(
                db, "demo", outcome={"runs": 1, "is_legal": True}, trigger_ai_commentary=False
            )
        finally:
            db.close()

        num_clients = 50
        expected_seqs = [1, 2, 3, 4, 5]
        received_by_client = {i: [] for i in range(num_clients)}
        ready_events = [asyncio.Event() for _ in range(num_clients)]
        done_events = [asyncio.Event() for _ in range(num_clients)]

        async def client_worker(idx: int):
            uri = f"ws://127.0.0.1:{port}/ws?matchId=demo&since=0"
            async with websockets.connect(uri, ping_interval=None, proxy=None) as ws:
                while True:
                    raw = await asyncio.wait_for(ws.recv(), timeout=10.0)
                    msg = json.loads(raw)
                    if msg.get("type") == "ready":
                        ready_events[idx].set()
                    elif msg.get("type") == "ball":
                        received_by_client[idx].append(msg["seq"])
                        if len(received_by_client[idx]) >= len(expected_seqs):
                            done_events[idx].set()
                            return

        tasks = [asyncio.create_task(client_worker(i)) for i in range(num_clients)]

        # Wait for all 50 clients to finish initial replay and enter live mode
        await asyncio.wait_for(asyncio.gather(*(e.wait() for e in ready_events)), timeout=10.0)

        # Now emit 3 live balls and measure fan-out latency (< 1 second target!)
        start_ts = time.perf_counter()
        db = TestingSession()
        try:
            for r in [6, 2, 0]:
                await simulator_manager.emit_single_delivery(
                    db, "demo", outcome={"runs": r, "is_legal": True}, trigger_ai_commentary=False
                )
        finally:
            db.close()

        await asyncio.wait_for(asyncio.gather(*(e.wait() for e in done_events)), timeout=5.0)
        elapsed = time.perf_counter() - start_ts

        await asyncio.gather(*tasks)

        # Every single one of the 50 clients must receive [1, 2, 3, 4, 5] with zero gaps/duplicates!
        for i in range(num_clients):
            assert received_by_client[i] == expected_seqs, (
                f"Client {i} got {received_by_client[i]}, expected {expected_seqs}"
            )
        assert elapsed < 3.0, f"Fan-out took too long: {elapsed:.2f}s"

        # Verify reconnect replay (`since=3`) returns strictly [4, 5]
        async with websockets.connect(
            f"ws://127.0.0.1:{port}/ws?matchId=demo&since=3",
            ping_interval=None,
            proxy=None,
        ) as ws_rec:
            replayed = []
            while True:
                msg = json.loads(await asyncio.wait_for(ws_rec.recv(), timeout=5.0))
                if msg.get("type") == "ball":
                    replayed.append(msg["seq"])
                elif msg.get("type") == "ready":
                    break
            assert replayed == [4, 5]
    finally:
        server.should_exit = True
        await asyncio.wait_for(server_task, timeout=5.0)
