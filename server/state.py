"""이벤트 루프에서 관리하는 접속자와 방의 참여 상태."""

from collections.abc import Callable, Hashable
from dataclasses import dataclass, field
import json


@dataclass(eq=False)
class Session:
    send: Callable[[str], None]
    socket: Hashable
    user_id: str | None = None
    room: str | None = None


@dataclass
class ChatState:
    users: dict[str, Session] = field(default_factory=dict)
    rooms: dict[str, dict[Hashable, Session]] = field(default_factory=dict)

    def register(self, session, user_id):
        if session.user_id is not None:
            return "Already_Reg"
        if user_id in self.users:
            return "ID_Taken"
        session.user_id = user_id
        self.users[user_id] = session

    def create(self, name):
        if name in self.rooms:
            return "Room_Exists"
        # 조회 결과도 한 줄 메시지의 크기 제한 안에 유지한다.
        if len(self.rooms) >= 100:
            return "Room_Limit"
        self.rooms[name] = {}

    def list_rooms(self):
        return json.dumps(sorted(self.rooms), ensure_ascii=False)

    def join(self, session, name):
        if session.room is not None:
            return "Already_In_Room"
        if name not in self.rooms:
            return "No_Such_Room"
        self.rooms[name][session.socket] = session
        session.room = name

    def leave(self, session):
        if session.room is None:
            return "Need_Room"
        del self.rooms[session.room][session.socket]
        session.room = None

    def peers(self, session):
        return (peer for socket, peer in self.rooms[session.room].items()
                if socket is not session.socket)

    def disconnect(self, session):
        if session.user_id is not None:
            self.leave(session)
            del self.users[session.user_id]
            session.user_id = None
