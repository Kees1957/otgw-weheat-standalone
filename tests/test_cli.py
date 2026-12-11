import argparse,asyncio,contextlib,io,unittest
from unittest.mock import patch
from otgw_weheat.gateway import GatewayLink
from otgw_weheat.__main__ import run,main

class CliTests(unittest.IsolatedAsyncioTestCase):
    async def test_complete_demo_cleans_up_its_ids(self):
        commands=[];ids=[]
        async def server(reader,writer):
            try:
                while line:=await reader.readline():
                    cmd,arg=line.decode().strip().split("=",1)
                    commands.append((cmd,arg))
                    answer=arg
                    if cmd=="AA":ids.append(arg)
                    if cmd=="DA":
                        if arg in ids:ids.remove(arg)
                        else:answer="NF"
                    writer.write(b"B40191850\r\n")
                    writer.write(f"{cmd}: {answer}\r\n".encode())
                    await writer.drain()
            finally:writer.close()
        tcp=await asyncio.start_server(server,"127.0.0.1",0)
        args=argparse.Namespace(host="127.0.0.1",port=tcp.sockets[0].getsockname()[1],
             room_temperature=19,room_setpoint=19,flow_setpoint=10,heating=False,duration=1)
        def fast_link(host,port):return GatewayLink(host,port,gap=.001,timeout=.2,retries=0)
        try:
            with patch("otgw_weheat.__main__.GatewayLink",side_effect=fast_link):
                with contextlib.redirect_stdout(io.StringIO()):
                    await run(args)
            self.assertEqual(ids,[])
            self.assertIn(("BS","19.00"),commands)
            self.assertIn(("RT","19.00"),commands)
            self.assertIn(("CS","10.00"),commands)
            self.assertIn(("CS","0"),commands)
            self.assertFalse(any(cmd in ("SW","HW","RR") for cmd,_ in commands))
        finally:tcp.close();await tcp.wait_closed()

    def test_heating_requires_explicit_opt_in(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as exc:
                main(["--host","otgw.local","--room-temperature","19","--room-setpoint","19",
                      "--flow-setpoint","25"])
        self.assertEqual(exc.exception.code,2)
