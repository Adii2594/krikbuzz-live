"""Run while the server and simulator are running: python tools/ws_replay_demo.py"""
import asyncio
import json

from websockets.asyncio.client import connect

URL = "ws://localhost:8000/ws?matchId=demo"


async def balls(socket, count):
    seqs = []
    while len(seqs) < count:
        message = json.loads(await asyncio.wait_for(socket.recv(), 15))
        if message["type"] == "ball":
            seqs.append(message["seq"])
    return seqs


async def main():
    async with connect(URL) as fan_a:
        async with connect(URL) as fan_b:
            a, b = await asyncio.gather(balls(fan_a, 2), balls(fan_b, 2))
            print("Fan A:", a, "\nFan B:", b)
        last = b[-1]
        print(f"Fan B disconnects at seq {last}")
        missed = await balls(fan_a, 3)
        print("Fan A still receives:", missed)
        async with connect(f"{URL}&since={last}") as fan_b:
            replay = await balls(fan_b, 4)
        print(f"Fan B reconnects with since={last}:", replay)
        ok = replay == list(range(last + 1, last + 5))
        print("PASS: in order, nothing missing or repeated" if ok else "FAIL")


asyncio.run(main())
