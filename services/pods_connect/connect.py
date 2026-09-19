# connect.py

import os
import sys
import json
import asyncio
from shared.parser import get_args
from dbus_next.aio.message_bus import MessageBus
from dbus_next.constants import BusType

SERVICE_NAME = "pods_connect"
MAC = "34:0E:22:C3:31:79"
BT_TIMEOUT = 10

async def get_device_interface(bus: MessageBus):
    mac_dbus = MAC.replace(":", "_")
    device_path = f"/org/bluez/hci0/dev_{mac_dbus}"

    introspection = await bus.introspect("org.bluez", device_path)
    obj = bus.get_proxy_object("org.bluez", device_path, introspection)
    return obj.get_interface("org.bluez.Device1")

async def connect(device) -> tuple[bool, str]:
    try:
        await asyncio.wait_for(device.call_connect(), timeout=BT_TIMEOUT)
        return True, "connected successfully."
    except asyncio.TimeoutError:
        return False, "error: connection timed out."
    except Exception as e:
        return False, f"error: {getattr(e, 'text', str(e))}"

async def disconnect(device) -> tuple[bool, str]:
    try:
        await asyncio.wait_for(device.call_disconnect(), timeout=BT_TIMEOUT)
        return True, "disconnected."
    except asyncio.TimeoutError:
        return False, "error: connection timed out."
    except Exception as e:
        return False, f"error: {e}"

async def reconnect(device) -> tuple[bool, str]:
    # 1. disconnecting
    try:
        await asyncio.wait_for(device.call_disconnect(), timeout=BT_TIMEOUT)
        await asyncio.sleep(1)
    except Exception:
        # ignoring the errors, in case the pods are already disconnected or something.
        pass
    try:
        # 2. connecting
        await asyncio.wait_for(device.call_connect(), timeout=BT_TIMEOUT)
        return True, "reconnected."
    except asyncio.TimeoutError:
        return False, "error: timed out while reconnecting."
    except Exception as e:
        return False, f"error while reconnecting: {e}"


async def main():
    args = get_args(SERVICE_NAME, "bunker microservice to control bluetooth connection", ["connect", "disconnect", "reconnect"])

    action = args.action

    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()

    try:
        device = await get_device_interface(bus)

        match action:
            case "connect":
                success, msg = await connect(device)
            case "disconnect":
                success, msg = await disconnect(device)
            case "reconnect":
                success, msg = await reconnect(device)
            case _:
                sys.exit(-1)
    finally:
        bus.disconnect()

    print(json.dumps({"message": msg}))
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
