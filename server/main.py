"""하나의 asyncio 이벤트 루프에서 TCP 연결을 처리한다."""

import argparse
import asyncio
from functools import partial

from common.protocol import MAX_LINE, PORT
from server.connection import handle_client
from server.state import ChatState


async def start_server(host, port):
    handle_connection = partial(handle_client, state=ChatState())
    return await asyncio.start_server(handle_connection, host, port, limit=MAX_LINE - 1)


async def serve(host, port):
    async with await start_server(host, port) as server:
        print(f"스터디 채팅 서버 {host}:{port}", flush=True)
        await server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description="스터디 채팅 서버")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()

    try:
        asyncio.run(serve(args.host, args.port))
    except KeyboardInterrupt:
        print("\n서버를 종료합니다.")


if __name__ == "__main__":
    main()
