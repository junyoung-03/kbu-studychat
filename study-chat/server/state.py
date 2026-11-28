"""접속자와 방의 참여 상태. 명령과 연결 정리는 같은 잠금으로 보호한다."""

from dataclasses import dataclass, field
import json
from threading import Lock
from typing import Callable


@dataclass(eq=False)
class Session:
    send: Callable[[str], None]
    user_id: str | None = None
    room: str | None = None


@dataclass
class ChatState:
    users: dict[str, Session] = field(default_factory=dict)
    rooms: dict[str, set[str]] = field(default_factory=dict)
    lock: Lock = field(default_factory=Lock)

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
        self.rooms[name] = set()

    def list_rooms(self):
        return json.dumps(sorted(self.rooms), ensure_ascii=False)

    def join(self, session, name):
        if session.room is not None:
            return "Already_In_Room"
        if name not in self.rooms:
            return "No_Such_Room"
        self.rooms[name].add(session.user_id)
        session.room = name

    def leave(self, session):
        if session.room is None:
            return "Need_Room"
        self.rooms[session.room].remove(session.user_id)
        session.room = None

    def peers(self, session):
        return (self.users[user_id] for user_id in self.rooms[session.room]
                if user_id != session.user_id)

    def disconnect(self, session):
        with self.lock:
            if session.user_id is not None:
                self.leave(session)
                del self.users[session.user_id]
                session.user_id = None
