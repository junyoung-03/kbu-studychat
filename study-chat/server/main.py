"""서버를 실행하고, 접속마다 수신 담당 스레드를 시작한다."""

import argparse
import socket
from threading import Thread

from common.protocol import PORT
from server.connection import handle_client
from server.state import ChatState


def serve(listener):
    state = ChatState()
    while True:
        conn, _ = listener.accept()
        Thread(target=handle_client, args=(conn, state), daemon=True).start()


def main():
    parser = argparse.ArgumentParser(description="스터디 채팅 서버")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((args.host, args.port))
        listener.listen()
        print(f"스터디 채팅 서버 {args.host}:{args.port}", flush=True)
        try:
            serve(listener)
        except KeyboardInterrupt:
            print("\n서버를 종료합니다.")


if __name__ == "__main__":
    main()
