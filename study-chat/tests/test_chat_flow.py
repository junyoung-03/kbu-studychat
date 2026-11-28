import socket
from threading import Thread
import unittest

from common.protocol import encode_line
from server.connection import handle_client
from server.state import ChatState


class ChatFlowTest(unittest.TestCase):
    def setUp(self):
        self.state = ChatState()
        self.listener = socket.socket()
        self.addCleanup(self.listener.close)
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen()
        self.listener.settimeout(2)

    def connect(self):
        sock = socket.create_connection(self.listener.getsockname(), timeout=2)
        self.addCleanup(sock.close)
        accepted, _ = self.listener.accept()
        thread = Thread(target=handle_client, args=(accepted, self.state), daemon=True)
        thread.start()
        reader = sock.makefile("rb")
        self.addCleanup(reader.close)
        return sock, reader, thread

    def receive(self, client):
        return client[1].readline().decode().removesuffix("\n")

    def expect(self, client, command, reply):
        client[0].sendall(encode_line(command))
        self.assertEqual(self.receive(client), reply)

    def test_create_list_join_chat_leave_and_disconnect(self):
        kim, lee, park = (self.connect() for _ in range(3))
        self.expect(kim, "LIST", "Fail:Need_ID")
        self.expect(kim, "ID:kim", "Success:Reg_ID")
        self.expect(lee, "ID:kim", "Fail:ID_Taken")
        self.expect(lee, "ID:lee", "Success:Reg_ID")
        self.expect(park, "ID:park", "Success:Reg_ID")
        self.expect(kim, "CREATE:SQLD", "Success:CREATE")
        self.expect(lee, "CREATE:SQLD", "Fail:Room_Exists")
        self.expect(kim, "BR:kim:hello", "Fail:Need_Room")
        self.expect(lee, "LIST", 'Success:LIST:["SQLD"]')
        self.expect(park, "CREATE:졸업시험", "Success:CREATE")
        self.expect(park, "JOIN:졸업시험", "Success:JOIN")
        self.expect(lee, "JOIN:없는방", "Fail:No_Such_Room")
        self.expect(lee, "JOIN:SQLD", "Success:JOIN")
        self.expect(lee, "JOIN:졸업시험", "Fail:Already_In_Room")
        self.expect(kim, "JOIN:SQLD", "Success:JOIN")
        self.expect(kim, "BR:lee:위조", "Fail:Invalid_ID")
        self.expect(kim, "BR:kim:시험 시간 10:30", "Success:BR")
        self.assertEqual(self.receive(lee), "BR:kim:시험 시간 10:30")
        self.expect(park, "LIST", 'Success:LIST:["SQLD", "졸업시험"]')
        self.expect(lee, "LEAVE", "Success:LEAVE")
        self.expect(kim, "BR:kim:퇴장 이후", "Success:BR")
        self.expect(lee, "LIST", 'Success:LIST:["SQLD", "졸업시험"]')
        self.expect(lee, "JOIN:졸업시험", "Success:JOIN")
        lee[0].shutdown(socket.SHUT_RDWR)
        lee[2].join(timeout=2)
        self.assertFalse(lee[2].is_alive())
        self.assertNotIn("lee", self.state.rooms["졸업시험"])
        self.expect(self.connect(), "ID:lee", "Success:Reg_ID")
