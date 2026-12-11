"""One buffered TCP connection to the ESP Easy OpenTherm serial bridge."""
import asyncio
from collections import deque
from contextlib import suppress
import re
import random
import time

class PacedCommands:
    def __init__(self, issue, gap=.4):
        self.issue=issue
        self.gap=gap
        self.lock=asyncio.Lock()
        self.completed=0.0

    async def issue_cmd(self, cmd, value, retry=0):
        async with self.lock:
            await asyncio.sleep(max(0,self.gap-(time.monotonic()-self.completed)))
            try:
                return await self.issue(cmd,str(value))
            finally:
                self.completed=time.monotonic()

class GatewayLink:
    def __init__(self,host,port=6638,gap=.6,timeout=1.5,retries=2):
        self.host=host
        self.port=port
        self.timeout=timeout
        self.retries=retries
        self.retry_count=0
        self.reader=self.writer=self.reader_task=None
        self.connect_lock=asyncio.Lock()
        self.pending=None
        self.paced=PacedCommands(self._issue,gap)
        self.generation=0
        self.connected_at=self.last_receive=0.0
        self.boiler_flow=None
        self.boiler_time=0.0
        self.boiler_frames=0
        self.reply_ids=set()
        self.wire_history=deque(maxlen=64)
        self.command_trace=deque(maxlen=48)
        self.last_error=None

    @property
    def connected(self):
        return (self.writer is not None and not self.writer.is_closing()
                and self.reader_task is not None and not self.reader_task.done()
                and time.monotonic()-max(self.last_receive,self.connected_at)<30)

    @property
    def boiler_age(self):
        return time.monotonic()-self.boiler_time if self.connected and self.boiler_time else float("inf")

    async def ensure_connected(self):
        if self.connected:
            return
        async with self.connect_lock:
            if self.connected:
                return
            await self.disconnect()
            async with asyncio.timeout(4):
                self.reader,self.writer=await asyncio.open_connection(self.host,self.port)
            self.connected_at=time.monotonic()
            self.last_receive=0
            self.generation+=1
            self.last_error=None
            self.reader_task=asyncio.create_task(self._read())
            # Let the old ESP serial server accept its sole client before writing.
            await asyncio.sleep(.15)

    async def disconnect(self):
        task=self.reader_task
        self.reader_task=None
        if task is not None and task is not asyncio.current_task():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        if self.writer is not None:
            self.writer.close()
            with suppress(OSError,ConnectionError):
                await self.writer.wait_closed()
        self.writer=self.reader=None

    async def command(self,cmd,value):
        # DA is used only to drain our own IDs 16/24 to confirmed NF.
        safe_to_repeat=cmd in {"PR","PS","CH","CS","BS","RT","GW"} or (cmd=="DA" and str(value) in {"16","24"})
        attempts=1+(self.retries if safe_to_repeat else 0)
        for attempt in range(attempts):
            try:
                return await self.paced.issue_cmd(cmd,str(value))
            except (TimeoutError,OSError,ConnectionError):
                if attempt+1==attempts:
                    raise
                self.retry_count+=1
                self.command_trace.append(("retry",cmd,str(value)))
                await asyncio.sleep(.2+.1*attempt+random.random()*.2)

    async def _issue(self,cmd,value):
        if not re.fullmatch(r"[A-Z][A-Z0-9]",cmd) or any(c in value for c in "\r\n"):
            raise ValueError("Ongeldig OTGW-commando")
        await self.ensure_connected()
        future=asyncio.get_running_loop().create_future()
        self.pending=(cmd,value,future)
        self.command_trace.append(("send",cmd,value))
        try:
            self.writer.write((cmd+"="+value+"\r\n").encode("ascii"))
            await self.writer.drain()
            return await asyncio.wait_for(future,self.timeout)
        except (TimeoutError,OSError,ConnectionError):
            # A late reply must never be accepted for a later command.
            self.command_trace.append(("timeout_or_disconnect",cmd,value))
            await self.disconnect()
            raise
        finally:
            self.pending=None

    def _line(self,line):
        line=line.rsplit("\x04",1)[-1].strip()
        match=re.fullmatch(r"([TBRAE])([0-9A-F]{8})",line)
        if match and match.group(1)!=" ":
            self.wire_history.append(line)
            if match.group(1)=="B":
                frame=int(match.group(2),16)
                kind=(frame>>28)&7
                mid=(frame>>16)&255
                if frame.bit_count()%2==0 and kind in (4,5):
                    self.boiler_frames+=1
                    self.reply_ids.add(mid)
                    if mid==25 and kind==4:
                        raw=frame&65535
                        self.boiler_flow=(raw-65536 if raw&32768 else raw)/256
                        self.boiler_time=time.monotonic()
            return
        self.command_trace.append(("line",line))
        if self.pending is None:
            return
        cmd,value,future=self.pending
        if future.done():
            return
        response=re.fullmatch(r"([A-Z][A-Z0-9]):\s*(.*)",line)
        if response and response.group(1)==cmd:
            result=response.group(2)
            if cmd=="PR" and not (result.startswith(value+"=") or result in ("NF","NG","SE","BV")):
                return
            future.set_result(result)
        elif line in ("NF","NG","SE","BV","NS"):
            future.set_result(line)

    async def _read(self):
        buffer=b""
        try:
            while True:
                data=await self.reader.read(4096)
                if not data:
                    raise ConnectionError("OTGW heeft de verbinding gesloten")
                self.last_receive=time.monotonic()
                buffer+=data
                while b"\n" in buffer:
                    line,buffer=buffer.split(b"\n",1)
                    self._line(line.decode("ascii",errors="replace"))
                if len(buffer)>4096:
                    buffer=b""
        except asyncio.CancelledError:
            raise
        except (ConnectionError,OSError) as exc:
            self.last_error=str(exc)
        finally:
            if self.pending is not None and not self.pending[2].done():
                self.pending[2].set_exception(ConnectionError(self.last_error or "OTGW-verbinding onderbroken"))
            if self.writer is not None:
                self.writer.close()
