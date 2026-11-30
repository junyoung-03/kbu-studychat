"""명령 검증, 상태 갱신, 응답 결정."""

from common.protocol import parse_request


def valid_name(name):
    return (name == name.strip() and len(name) <= 40
            and ":" not in name and name.isprintable())


def process_request(state, session, line):
    try:
        command, args = parse_request(line)
    except ValueError as error:
        session.send(f"Fail:{error}")
        return True

    if command == "QUIT":
        return False

    # 상태 갱신과 큐 추가를 끝낸 뒤 이벤트 루프가 다른 요청을 처리한다.
    if command == "ID":
        error = state.register(session, args[0]) if valid_name(args[0]) else "Bad_Format"
        reply = "Success:Reg_ID"
    elif session.user_id is None:
        error, reply = "Need_ID", ""
    elif command in ("CREATE", "JOIN"):
        change = state.create if command == "CREATE" else lambda name: state.join(session, name)
        error = change(args[0]) if valid_name(args[0]) else "Bad_Format"
        reply = f"Success:{command}"
    elif command == "LIST":
        error, reply = None, f"Success:LIST:{state.list_rooms()}"
    elif command == "LEAVE":
        error, reply = state.leave(session), "Success:LEAVE"
    else:  # BR
        error = broadcast(state, session, *args)
        reply = "Success:BR"
    session.send(f"Fail:{error}" if error else reply)
    if command == "CREATE" and not error:
        update = f"Event:ROOMS:{state.list_rooms()}"
        for user in state.users.values():
            if user.room is None:
                user.send(update)
    return True


def broadcast(state, session, sender_id, message):
    if sender_id != session.user_id:
        return "Invalid_ID"
    if session.room is None:
        return "Need_Room"
    for peer in state.peers(session):
        peer.send(f"BR:{session.user_id}:{message}")
