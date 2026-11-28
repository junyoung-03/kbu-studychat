import unittest

from common.protocol import encode_line, parse_request, read_lines


class ProtocolTest(unittest.TestCase):
    def test_chat_preserves_colon(self):
        self.assertEqual(parse_request("BR:kim:시험 10:30"), ("BR", ["kim", "시험 10:30"]))

    def test_invalid_requests(self):
        for line in ("ID", "JOIN:", "LIST:extra", "BR:kim: ", "TO", ""):
            with self.subTest(line=line), self.assertRaises(ValueError):
                parse_request(line)

    def test_tcp_chunks_and_utf8(self):
        line = encode_line("ID:김")
        frames = read_lines(ChunkedSocket([line[:4], line[4:] + b"LIST\n", b""]))
        self.assertEqual(list(frames), ["ID:김", "LIST"])


class ChunkedSocket:
    def __init__(self, chunks):
        self.chunks = iter(chunks)

    def recv(self, _size):
        return next(self.chunks)
