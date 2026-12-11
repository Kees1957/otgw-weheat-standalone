import asyncio,time,unittest
from otgw_weheat.gateway import PacedCommands,GatewayLink

class LinkTests(unittest.IsolatedAsyncioTestCase):
    async def test_commands_are_serialized_with_a_gap(self):
        times=[];running=0;peak=0
        async def original(cmd,value):
            nonlocal running,peak
            running+=1;peak=max(peak,running);times.append(time.monotonic())
            await asyncio.sleep(.005);running-=1
            return value
        link=PacedCommands(original,gap=.02)
        values=await asyncio.gather(*(link.issue_cmd("PR",str(i)) for i in range(5)))
        self.assertEqual(values,list(map(str,range(5))))
        self.assertEqual(peak,1)
        self.assertTrue(all(b-a>=.024 for a,b in zip(times,times[1:])))

    async def test_fragmented_reply_and_live_bus_frame(self):
        accepted=[]
        async def server(reader,writer):
            accepted.append(True)
            try:
                while line:=await reader.readline():
                    cmd,arg=line.decode().strip().split("=",1)
                    writer.write(b"B40191850\r\n")
                    writer.write((cmd+": ").encode());await writer.drain()
                    await asyncio.sleep(.01)
                    writer.write((arg+"\r\n").encode());await writer.drain()
            finally:writer.close()
        server_obj=await asyncio.start_server(server,"127.0.0.1",0)
        link=GatewayLink("127.0.0.1",server_obj.sockets[0].getsockname()[1],gap=.01)
        try:
            self.assertEqual(await link.command("BS","19.00"),"19.00")
            self.assertEqual(await link.command("RT","19.20"),"19.20")
            self.assertAlmostEqual(link.boiler_flow,24.3125)
            self.assertLess(link.boiler_age,1)
            self.assertEqual(len(accepted),1)
        finally:
            await link.disconnect();server_obj.close();await server_obj.wait_closed()

    async def test_nf_is_returned_once_without_retry(self):
        commands=[]
        async def server(reader,writer):
            try:
                while line:=await reader.readline():
                    commands.append(line);writer.write(b"DA: NF\r\n");await writer.drain()
            finally:writer.close()
        server_obj=await asyncio.start_server(server,"127.0.0.1",0)
        link=GatewayLink("127.0.0.1",server_obj.sockets[0].getsockname()[1],gap=0)
        try:
            self.assertEqual(await link.command("DA","16"),"NF")
            self.assertEqual(len(commands),1)
        finally:
            await link.disconnect();server_obj.close();await server_obj.wait_closed()

    async def test_timeout_disconnects_and_cannot_count_as_nf(self):
        async def server(reader,writer):
            try:await reader.read()
            finally:writer.close()
        server_obj=await asyncio.start_server(server,"127.0.0.1",0)
        link=GatewayLink("127.0.0.1",server_obj.sockets[0].getsockname()[1],gap=0,timeout=.1,retries=0)
        try:
            with self.assertRaises(TimeoutError):await link.command("DA","16")
            self.assertFalse(link.connected)
        finally:
            await link.disconnect();server_obj.close();await server_obj.wait_closed()

    async def test_lost_ack_is_recovered_by_one_new_connection(self):
        accepted=[]
        async def server(reader,writer):
            accepted.append(True);number=len(accepted)
            try:
                while line:=await reader.readline():
                    if number>1:
                        writer.write(b"CS: 0.00\r\n");await writer.drain()
            finally:writer.close()
        server_obj=await asyncio.start_server(server,"127.0.0.1",0)
        link=GatewayLink("127.0.0.1",server_obj.sockets[0].getsockname()[1],
                         gap=0,timeout=.1,retries=1)
        try:
            self.assertEqual(await link.command("CS","0"),"0.00")
            self.assertEqual(len(accepted),2)
            self.assertEqual(link.retry_count,1)
        finally:
            await link.disconnect();server_obj.close();await server_obj.wait_closed()

if __name__=="__main__":unittest.main()
