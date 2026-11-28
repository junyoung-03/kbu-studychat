"""연결별 블로킹 recv와 송신 큐를 처리한다."""

from queue import Queue
from socket import SHUT_RDWR
from threading import Thread

from common.protocol import encode_line, read_lines
from server.commands import process_request
from server.state import Session


def shutdown(sock):
    try:
        sock.shutdown(SHUT_RDWR)
    except OSError:
        pass


def send_pending(sock, outgoing):
    try:
        while (line := outgoing.get()) is not None:
            sock.sendall(encode_line(line))
    except (OSError, ValueError):
        shutdown(sock)


def handle_client(sock, state):
    outgoing = Queue()
    session = Session(outgoing.put)
    sender = Thread(target=send_pending, args=(sock, outgoing), daemon=True)
    sender.start()

    with sock:
        try:
            for line in read_lines(sock):
                if not process_request(state, session, line):
                    break
        except (OSError, ValueError):
            pass
        finally:
            state.disconnect(session)
            outgoing.put(None)
            shutdown(sock)
            sender.join()
