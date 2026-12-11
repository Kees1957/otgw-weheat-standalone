"""Provide the OpenTherm values normally supplied by a room thermostat."""
import math

OWNED_IDS = ("16", "24")

def validate_values(room_temperature, room_setpoint, flow_setpoint):
    for name,value,low,high in (
        ("room_temperature",room_temperature,5,35),
        ("room_setpoint",room_setpoint,10,25),
        ("flow_setpoint",flow_setpoint,10,38),
    ):
        if not math.isfinite(value) or not low <= value <= high:
            raise ValueError(f"{name} must be between {low} and {high} °C")

class StandaloneThermostat:
    def __init__(self, gateway):
        self.gateway=gateway
        self.touched=False

    async def set_value(self,command,value):
        result=await self.gateway.command(command,str(value))
        if result is None or str(result) in {"NF","NG","SE","BV","NS"}:
            raise ValueError(f"{command} was not acknowledged: {result}")
        try:
            matches=math.isfinite(float(result)) and abs(float(result)-float(value)) <= .011
        except (ValueError,TypeError):
            matches=str(result)==str(value)
        if not matches:
            raise ValueError(f"{command}: unexpected acknowledgement {result!r}")
        return result

    async def clear_owned_id(self,message_id):
        if str(message_id) not in OWNED_IDS:
            raise ValueError("Only this controller's IDs 16 and 24 may be drained")
        for _ in range(32):
            result=await self.gateway.command("DA",str(message_id))
            if result=="NF":
                return
            if str(result)!=str(message_id):
                raise ValueError(f"DA={message_id}: unexpected acknowledgement {result!r}")
        raise ValueError(f"Too many duplicate entries for ID {message_id}")

    async def configure(self):
        self.touched=True
        for command,value in (("PS","0"),("CH","0"),("CS","0"),("GW","1")):
            await self.set_value(command,value)
        for message_id in OWNED_IDS:
            for attempt in range(3):
                await self.clear_owned_id(message_id)
                try:
                    await self.set_value("AA",message_id)
                    break
                except (TimeoutError,ConnectionError,OSError,ValueError):
                    if attempt==2:
                        raise
                    # AA may have executed even if its acknowledgement was lost.
                    # Normalize first, rather than blindly adding another copy.

    async def refresh(self,room_temperature,room_setpoint,flow_setpoint=10,heating=False):
        validate_values(room_temperature,room_setpoint,flow_setpoint)
        for command,value in (
            ("BS",f"{room_setpoint:.2f}"),
            ("RT",f"{room_temperature:.2f}"),
            ("CH","1" if heating else "0"),
            ("CS",f"{flow_setpoint if heating else 10:.2f}"),
        ):
            await self.set_value(command,value)

    async def cleanup(self):
        if not self.touched:
            return []
        errors=[]
        for command,value in (("CH","0"),("CS","0"),("BS","0"),("RT","0")):
            try:
                await self.set_value(command,value)
            except Exception as exc:
                errors.append(f"{command}: {type(exc).__name__}: {exc}")
        for message_id in OWNED_IDS:
            try:
                await self.clear_owned_id(message_id)
            except Exception as exc:
                errors.append(f"DA={message_id}: {type(exc).__name__}: {exc}")
        self.touched=bool(errors)
        return errors
