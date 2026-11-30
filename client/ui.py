"""접속, 대기실, 채팅방 화면."""

import tkinter as tk
from tkinter import ttk


class ConnectView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=18)
        ttk.Label(self, text="교내 스터디 채팅").pack(anchor="w")
        ttk.Label(self, text="접속 ID").pack(anchor="w", pady=(12, 4))
        field = ttk.Entry(self)
        field.pack(fill="x")
        self.submit = ttk.Button(self, text="접속", command=lambda: app.register(field.get()))
        self.submit.pack(anchor="w", pady=8)
        field.bind("<Return>", lambda _event: self.submit.invoke())
        field.focus_set()


class LobbyView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=18)
        ttk.Label(self, text=f"대기실 · {app.user_id}").pack(anchor="w")
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=8)
        ttk.Label(toolbar, text="새 방 이름").pack(side="left")
        field = ttk.Entry(toolbar)
        field.pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(toolbar, text="방 만들기",
                   command=lambda: app.request("CREATE", field.get().strip())).pack(side="left")
        self.rooms = tk.Listbox(self, exportselection=False)
        self.rooms.pack(fill="both", expand=True)
        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="목록 새로고침", command=lambda: app.request("LIST")).pack(side="left")
        ttk.Button(actions, text="선택한 방 입장", command=lambda: self.join(app)).pack(side="right")
        self.rooms.bind("<Double-Button-1>", lambda _event: self.join(app))

    def join(self, app):
        selected = self.rooms.curselection()
        if selected:
            app.request("JOIN", self.rooms.get(selected[0]))
        else:
            app.status.set("입장할 방을 선택하세요.")

    def show_rooms(self, rooms):
        selected = self.rooms.curselection()
        selected_name = self.rooms.get(selected[0]) if selected else None
        self.rooms.delete(0, tk.END)
        for index, room in enumerate(rooms):
            self.rooms.insert(tk.END, room)
            if room == selected_name:
                self.rooms.selection_set(index)
                self.rooms.see(index)


class ChatView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=18)
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x")
        ttk.Label(toolbar, text=f"채팅방 · {app.room}").pack(side="left")
        ttk.Button(toolbar, text="나가기", command=lambda: app.request("LEAVE")).pack(side="right")
        self.history = tk.Text(self, state="disabled", wrap="word")
        self.history.pack(fill="both", expand=True, pady=8)
        bottom = ttk.Frame(self)
        bottom.pack(fill="x")
        self.field = ttk.Entry(bottom)
        self.field.pack(side="left", fill="x", expand=True, padx=(0, 8))
        send = ttk.Button(bottom, text="전송", command=lambda: self.send(app))
        send.pack(side="right")
        self.field.bind("<Return>", lambda _event: send.invoke())
        self.field.focus_set()

    def send(self, app):
        if app.request("BR", app.user_id, self.field.get()):
            self.field.delete(0, tk.END)

    def append(self, sender, message):
        self.history.configure(state="normal")
        self.history.insert(tk.END, f"{sender}  {message}\n")
        self.history.configure(state="disabled")
        self.history.see(tk.END)
