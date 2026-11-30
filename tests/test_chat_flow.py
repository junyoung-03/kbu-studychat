import asyncio
import unittest
from unittest.mock import AsyncMock, Mock

from common.protocol import encode_line
from server.commands import process_request
from server.connection import handle_client
from server.main import start_server
from server.state import ChatState, Session


class ChatFlowTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = await start_server("127.0.0.1", 0)
        self.addAsyncCleanup(self.close_server)

    async def close_server(self):
        self.server.close()
        await self.server.wait_closed()

    async def connect(self):
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(*self.server.sockets[0].getsockname()), timeout=2
        )
        self.addAsyncCleanup(self.close_client, writer)
        return reader, writer

    async def close_client(self, writer):
        writer.close()
        await writer.wait_closed()

    async def receive(self, client):
        raw = await asyncio.wait_for(client[0].readline(), timeout=2)
        return raw.decode().removesuffix("\n")

    async def expect(self, client, command, reply):
        client[1].write(encode_line(command))
        await client[1].drain()
        self.assertEqual(await self.receive(client), reply)

    async def test_create_list_join_chat_leave_and_disconnect(self):
        kim, lee, park = [await self.connect() for _ in range(3)]
        await self.expect(kim, "LIST", "Fail:Need_ID")
        await self.expect(kim, "ID:kim", "Success:Reg_ID")
        await self.expect(lee, "ID:kim", "Fail:ID_Taken")
        await self.expect(lee, "ID:lee", "Success:Reg_ID")
        await self.expect(park, "ID:park", "Success:Reg_ID")
        await self.expect(kim, "CREATE:SQLD", "Success:CREATE")
        for client in (kim, lee, park):
            self.assertEqual(await self.receive(client), 'Event:ROOMS:["SQLD"]')
        await self.expect(lee, "CREATE:SQLD", "Fail:Room_Exists")
        await self.expect(kim, "BR:kim:hello", "Fail:Need_Room")
        await self.expect(lee, "LIST", 'Success:LIST:["SQLD"]')
        await self.expect(park, "CREATE:졸업시험", "Success:CREATE")
        for client in (kim, lee, park):
            self.assertEqual(await self.receive(client), 'Event:ROOMS:["SQLD", "졸업시험"]')
        await self.expect(park, "JOIN:졸업시험", "Success:JOIN")
        await self.expect(lee, "JOIN:없는방", "Fail:No_Such_Room")
        await self.expect(lee, "JOIN:SQLD", "Success:JOIN")
        await self.expect(lee, "JOIN:졸업시험", "Fail:Already_In_Room")
        await self.expect(kim, "JOIN:SQLD", "Success:JOIN")
        await self.expect(kim, "BR:lee:위조", "Fail:Invalid_ID")
        await self.expect(kim, "BR:kim:시험 시간 10:30", "Success:BR")
        self.assertEqual(await self.receive(lee), "BR:kim:시험 시간 10:30")
        await self.expect(park, "LIST", 'Success:LIST:["SQLD", "졸업시험"]')
        await self.expect(lee, "LEAVE", "Success:LEAVE")
        await self.expect(kim, "BR:kim:퇴장 이후", "Success:BR")
        await self.expect(lee, "LIST", 'Success:LIST:["SQLD", "졸업시험"]')
        await self.expect(lee, "JOIN:졸업시험", "Success:JOIN")
        lee[1].write_eof()
        self.assertEqual(await self.receive(lee), "")
        await self.expect(await self.connect(), "ID:lee", "Success:Reg_ID")
        await self.expect(park, "QUIT", "")


class SendQueueTest(unittest.IsolatedAsyncioTestCase):
    async def test_full_queue_disconnects_only_slow_recipient(self):
        state = ChatState()
        reader = asyncio.StreamReader()
        draining = asyncio.Event()

        async def stalled_drain():
            draining.set()
            await asyncio.Future()

        writer = Mock()
        writer.is_closing.return_value = False
        writer.drain = stalled_drain
        writer.wait_closed = AsyncMock()
        writer.transport.abort.side_effect = reader.feed_eof
        reader.feed_data(b"ID:lee\n")
        handler = asyncio.create_task(handle_client(reader, writer, state))
        self.addAsyncCleanup(self.stop_handler, handler)
        await asyncio.wait_for(draining.wait(), timeout=2)

        kim_replies, park_replies = [], []
        kim = Session(kim_replies.append, socket=object())
        park = Session(park_replies.append, socket=object())
        for session, commands in (
            (kim, ("ID:kim", "CREATE:SQLD", "JOIN:SQLD")),
            (park, ("ID:park", "JOIN:SQLD")),
            (state.users["lee"], ("JOIN:SQLD",)),
        ):
            for command in commands:
                process_request(state, session, command)

        # Lee's room list event and JOIN response plus 98 chats fill the queue.
        for index in range(98):
            process_request(state, kim, f"BR:kim:{index}")
        writer.transport.abort.assert_not_called()

        process_request(state, kim, "BR:kim:overflow")
        writer.transport.abort.assert_called_once()
        await asyncio.wait_for(handler, timeout=2)
        self.assertNotIn("lee", state.users)
        self.assertEqual(state.rooms["SQLD"], {kim.socket: kim, park.socket: park})

        process_request(state, kim, "BR:kim:still connected")
        self.assertEqual(kim_replies[-2:], ["Success:BR", "Success:BR"])
        self.assertEqual(park_replies[-2:], ["BR:kim:overflow", "BR:kim:still connected"])

    async def stop_handler(self, handler):
        handler.cancel()
        await asyncio.gather(handler, return_exceptions=True)
