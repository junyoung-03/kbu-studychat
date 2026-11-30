"""연결별 수신과 송신을 asyncio 작업으로 처리한다."""

import asyncio

from common.protocol import encode_line
from server.commands import process_request
from server.state import Session

MAX_PENDING_MESSAGES = 100


async def send_pending(writer, outgoing):
    try:
        while True:
            line = await outgoing.get()
            writer.write(encode_line(line))
            await writer.drain()
    except (OSError, ValueError):
        writer.transport.abort()


async def handle_client(reader, writer, state):
    outgoing = asyncio.Queue(maxsize=MAX_PENDING_MESSAGES)

    def enqueue(line):
        if writer.is_closing():
            return
        try:
            outgoing.put_nowait(line)
        except asyncio.QueueFull:
            # 이 연결의 버퍼만 버리고 닫는다. 다른 연결은 계속 처리한다.
            writer.transport.abort()

    session = Session(enqueue, socket=writer.get_extra_info("socket"))
    sender = asyncio.create_task(send_pending(writer, outgoing))
    try:
        while not writer.is_closing():
            raw = await reader.readuntil(b"\n")
            line = raw[:-1].removesuffix(b"\r").decode("utf-8")
            if not process_request(state, session, line):
                break
            # 수신 버퍼에 여러 줄이 있어도 송신과 다른 연결에 실행 기회를 준다.
            await asyncio.sleep(0)
    except (OSError, ValueError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
        pass
    finally:
        state.disconnect(session)
        sender.cancel()
        writer.close()
        await asyncio.gather(sender, return_exceptions=True)
        try:
            await asyncio.wait_for(writer.wait_closed(), timeout=2)
        except (OSError, asyncio.TimeoutError):
            writer.transport.abort()
