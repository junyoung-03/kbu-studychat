"""수업 예제의 UTF-8 줄 단위 메시지 형식."""

PORT = 5000
MAX_LINE = 65536
REQUEST_FIELDS = {"ID": 1, "CREATE": 1, "LIST": 0, "JOIN": 1, "BR": 2,
                  "LEAVE": 0, "QUIT": 0}


def encode_line(line):
    if "\n" in line or "\r" in line:
        raise ValueError("메시지 한 줄에 줄바꿈을 넣을 수 없습니다.")
    encoded = (line + "\n").encode("utf-8")
    if len(encoded) > MAX_LINE:
        raise ValueError("메시지가 너무 깁니다.")
    return encoded


def read_lines(sock):
    """TCP 조각을 바이트로 모은 뒤 완성된 줄만 디코딩한다."""
    buffer = bytearray()
    while chunk := sock.recv(4096):
        buffer.extend(chunk)
        while (end := buffer.find(b"\n")) >= 0:
            if end + 1 > MAX_LINE:
                raise ValueError("메시지가 너무 깁니다.")
            line = bytes(buffer[:end]).removesuffix(b"\r")
            del buffer[:end + 1]
            yield line.decode("utf-8")
        if len(buffer) >= MAX_LINE:
            raise ValueError("메시지가 너무 깁니다.")


def parse_request(line):
    command = line.partition(":")[0].upper()
    if command not in REQUEST_FIELDS:
        raise ValueError("Unknown_Command" if command else "Bad_Format")
    count = REQUEST_FIELDS[command]
    parts = line.split(":", count) if count else line.split(":")
    args = parts[1:]
    if len(args) != count or any(not arg.strip() or "\r" in arg for arg in args):
        raise ValueError("Bad_Format")
    return command, args
