"""Tk 화면은 메인 스레드에서 실행하고 통신 결과에 따라 화면을 바꾼다."""

import argparse
import json
from queue import Empty
import tkinter as tk
from tkinter import ttk

from client.connection import Connection
from client.ui import ChatView, ConnectView, LobbyView
from common.protocol import PORT

ERRORS = {
    "Bad_Format": "입력 형식이 올바르지 않습니다.",
    "ID_Taken": "이미 접속 중인 ID입니다.",
    "Already_Reg": "이미 ID가 등록됐습니다.",
    "Need_ID": "먼저 ID로 접속하세요.",
    "Room_Exists": "같은 이름의 방이 있습니다.",
    "Room_Limit": "방을 더 만들 수 없습니다.",
    "No_Such_Room": "존재하지 않는 방입니다.",
    "Already_In_Room": "현재 방에서 먼저 나오세요.",
    "Need_Room": "먼저 방에 입장하세요.",
    "Invalid_ID": "접속 ID가 일치하지 않습니다.",
}


class ChatApp:
    def __init__(self, root, host, port):
        self.root, self.host, self.port = root, host, port
        self.user_id = self.room = None
        self.connection = self.pending = self.view = None
        self.ready = False
        self.status = tk.StringVar(value="ID를 입력해 접속하세요.")
        root.title("교내 스터디 채팅")
        root.geometry("520x420")
        self.body = ttk.Frame(root)
        self.body.pack(fill="both", expand=True)
        ttk.Label(root, textvariable=self.status, padding=(18, 8)).pack(fill="x")
        self.show(ConnectView)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(30, self.poll)

    def show(self, view_class):
        if self.view is not None:
            self.view.destroy()
        self.view = view_class(self.body, self)
        self.view.pack(fill="both", expand=True)

    def register(self, user_id):
        user_id = user_id.strip()
        if not user_id or ":" in user_id or len(user_id) > 40:
            self.status.set("콜론 없이 1~40자 ID를 입력하세요.")
            return
        if self.connection is None:
            self.connection = Connection()
            self.pending = ("ID", (user_id,))
            self.status.set("서버에 연결하는 중입니다.")
            self.connection.start(self.host, self.port)
        elif self.ready:
            self.request("ID", user_id)

    def request(self, command, *args):
        if not self.ready or self.pending:
            self.status.set("이전 요청의 응답을 기다려 주세요.")
            return False
        if any(not arg.strip() for arg in args):
            self.status.set("내용을 입력하세요.")
            return False
        try:
            self.connection.send(":".join((command, *args)))
        except ValueError as error:
            self.status.set(str(error))
            return False
        self.pending = (command, args)
        return True

    def receive(self, line):
        kind, code, data = (line.split(":", 2) + ["", ""])[:3]
        if kind == "BR":
            if isinstance(self.view, ChatView):
                self.view.append(code, data)
            return
        if kind == "Event":
            if code == "ROOMS" and isinstance(self.view, LobbyView):
                self.view.show_rooms(json.loads(data))
            return
        if self.pending is None:
            return
        command, args = self.pending
        self.pending = None
        if kind == "Fail":
            self.status.set(ERRORS.get(code, f"요청 실패 ({code})"))
            return
        if kind != "Success" or code != ("Reg_ID" if command == "ID" else command):
            self.status.set("요청과 일치하지 않는 응답입니다.")
            return

        self.status.set("")
        if command == "ID":
            self.user_id = args[0]
            self.open_lobby()
        elif command == "LIST":
            self.view.show_rooms(json.loads(data))
        elif command == "CREATE":
            self.status.set(f"{args[0]} 방을 만들었습니다. 목록에서 선택해 입장하세요.")
        elif command == "JOIN":
            self.room = args[0]
            self.show(ChatView)
        elif command == "BR":
            self.view.append(self.user_id, args[1])
        elif command == "LEAVE":
            self.room = None
            self.open_lobby()

    def open_lobby(self):
        self.show(LobbyView)
        self.request("LIST")

    def poll(self):
        if self.connection is not None:
            for _ in range(100):
                try:
                    event, value = self.connection.events.get_nowait()
                except Empty:
                    break
                if event == "connected":
                    self.ready = True
                    command, args = self.pending
                    self.pending = None
                    self.request(command, *args)
                elif event == "line":
                    self.receive(value)
                else:
                    self.connection = self.pending = self.user_id = self.room = None
                    self.ready = False
                    self.show(ConnectView)
                    self.status.set(value)
                    break
        self.root.after(30, self.poll)

    def close(self):
        if self.connection is not None:
            self.connection.close()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description="스터디 채팅 참가자 앱")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    root = tk.Tk()
    ChatApp(root, args.host, args.port)
    root.mainloop()


if __name__ == "__main__":
    main()
