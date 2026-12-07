"""Real Uvicorn HTTP parser regression; no sockets, deployed server or external DB."""

import asyncio

from uvicorn import Config
from uvicorn.protocols.http.h11_impl import H11Protocol
from uvicorn.server import ServerState

from app.core.config import Settings


class MemoryTransport(asyncio.Transport):
    def __init__(self):
        self.output = bytearray()
        self.closed = False

    def get_extra_info(self, name, default=None):
        return {"peername": ("127.0.0.1", 12345), "sockname": ("127.0.0.1", 8000)}.get(name, default)

    def write(self, data):
        self.output.extend(data)

    def is_closing(self):
        return self.closed

    def close(self):
        self.closed = True

    def pause_reading(self):
        pass

    def resume_reading(self):
        pass


async def burst(limit):
    gate = asyncio.Event()
    reached_app = []

    async def application(scope, receive, send):
        await gate.wait()
        reached_app.append(scope["method"])
        await send({"type": "http.response.start", "status": 201 if scope["method"] == "POST" else 200,
                    "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    config = Config(application, interface="asgi3", http="h11", lifespan="off",
                    limit_concurrency=limit, log_config=None, access_log=False)
    config.load()
    state = ServerState()
    clients = []
    # Proxy keep-alive connections plus image requests are counted together by Uvicorn.
    for _ in range(24):
        protocol = H11Protocol(config, state, {}, asyncio.get_running_loop())
        transport = MemoryTransport()
        protocol.connection_made(transport)
        clients.append((protocol, transport))
    try:
        for index, (protocol, _) in enumerate(clients):
            request = (b"POST /api/v1/custom-foods HTTP/1.1\r\nHost: test\r\nContent-Length: 0\r\n\r\n"
                       if index == 23 else
                       b"GET /api/v1/foods/1/image HTTP/1.1\r\nHost: test\r\n\r\n")
            protocol.data_received(request)
        gate.set()
        await asyncio.gather(*list(state.tasks))
        return [bytes(transport.output) for _, transport in clients], reached_app
    finally:
        for protocol, _ in clients:
            protocol.connection_lost(None)


def test_image_burst_and_food_write_pass_the_default_gate_that_rejected_them_before():
    old, old_calls = asyncio.run(burst(8))
    assert any(response.startswith(b"HTTP/1.1 503") for response in old)
    assert "POST" not in old_calls
    current, calls = asyncio.run(burst(Settings(_env_file=None).api_concurrency_limit))
    assert all(response.startswith(b"HTTP/1.1 200") for response in current[:-1])
    assert current[-1].startswith(b"HTTP/1.1 201")
    assert len(calls) == 24 and calls.count("POST") == 1
