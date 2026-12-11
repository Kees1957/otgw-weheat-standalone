"""Bounded demonstration; Python standard library only."""
import argparse
import asyncio
import sys
import time
from .gateway import GatewayLink
from .controller import StandaloneThermostat,validate_values

def parser():
    p=argparse.ArgumentParser(description="OTGW as a standalone Weheat thermostat")
    p.add_argument("--host",required=True,help="OTGW hostname or address")
    p.add_argument("--port",type=int,default=6638)
    p.add_argument("--room-temperature",type=float,required=True)
    p.add_argument("--room-setpoint",type=float,required=True)
    p.add_argument("--flow-setpoint",type=float,default=10)
    p.add_argument("--heating",action="store_true",help="Explicitly enable the requested CV water temperature")
    p.add_argument("--duration",type=float,default=60,help="Seconds after initial setup (1..3600); cleanup takes additional time")
    return p

async def run(args):
    validate_values(args.room_temperature,args.room_setpoint,args.flow_setpoint)
    if not 1<=args.duration<=3600 or not 1<=args.port<=65535:
        raise ValueError("Invalid duration or TCP port")
    if not args.heating and args.flow_setpoint!=10:
        raise ValueError("A flow setpoint above 10 °C requires --heating")
    gateway=GatewayLink(args.host,args.port)
    thermostat=StandaloneThermostat(gateway)
    errors=[]
    try:
        await thermostat.configure()
        await thermostat.refresh(args.room_temperature,args.room_setpoint,args.flow_setpoint,args.heating)
        print("Thermostat values are active. You may now select OpenTherm in the Weheat app.",flush=True)
        print("This is a fixed-value demonstration, not a room-temperature control algorithm.",flush=True)
        deadline=time.monotonic()+args.duration
        while time.monotonic()<deadline:
            await asyncio.sleep(min(30,max(0,deadline-time.monotonic())))
            if time.monotonic()>=deadline:
                break
            await thermostat.refresh(args.room_temperature,args.room_setpoint,args.flow_setpoint,args.heating)
            print(f"Weheat acknowledgements: {gateway.boiler_frames}; retries: {gateway.retry_count}",flush=True)
    finally:
        try:
            errors=await thermostat.cleanup()
        finally:
            await gateway.disconnect()
        if errors:
            print("Cleanup was NOT fully acknowledged: "+"; ".join(errors),file=sys.stderr,flush=True)
        else:
            print("Temporary thermostat values removed; connection closed.",flush=True)
        if errors:
            raise RuntimeError("Cleanup could not be fully confirmed")

def main(argv=None):
    p=parser()
    args=p.parse_args(argv)
    try:
        validate_values(args.room_temperature,args.room_setpoint,args.flow_setpoint)
        if not 1<=args.duration<=3600 or not 1<=args.port<=65535:
            p.error("duration must be 1..3600 and port 1..65535")
        if not args.heating and args.flow_setpoint!=10:
            p.error("--flow-setpoint above 10 requires --heating")
    except ValueError as exc:
        p.error(str(exc))
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"{type(exc).__name__}: {exc}",file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    raise SystemExit(main())
