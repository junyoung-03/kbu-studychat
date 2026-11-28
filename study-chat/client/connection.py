"""네트워크 스레드에서 받은 데이터를 UI의 이벤트 큐로 전달한다."""

import socket
from queue import Queue
from threading import Thread

from common.protocol import encode_line, read_lines


class Connection:
    def __init__(self):
        self.events = Queue()
        self.outgoing = Queue()

    def start(self, host, port):
        Thread(target=self.run, args=(host, port), daemon=True).start()

    def send(self, line):
        self.outgoing.put(encode_line(line))

    def close(self):
        self.outgoing.put(None)

    def run(self, host, port):
        try:
            with socket.create_connection((host, port), timeout=3) as sock:
                sock.settimeout(None)
                sender = Thread(target=self.write, args=(sock,), daemon=True)
                sender.start()
                self.events.put(("connected", None))
                try:
                    for line in read_lines(sock):
                        self.events.put(("line", line))
                finally:
                    self.close()
        except (OSError, ValueError):
            self.events.put(("closed", "서버에 연결할 수 없거나 연결이 끊겼습니다."))
        else:
            self.events.put(("closed", "서버 연결이 종료되었습니다."))

    def write(self, sock):
        try:
            while (data := self.outgoing.get()) is not None:
                sock.sendall(data)
        except OSError:
            pass
        finally:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
