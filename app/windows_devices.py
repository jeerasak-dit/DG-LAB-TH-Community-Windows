"""Read remembered COYOTE devices without pairing or changing Windows settings."""
import asyncio

async def remembered_coyotes():
    from winrt.windows.devices.bluetooth import BluetoothLEDevice
    from winrt.windows.devices.enumeration import DeviceInformation
    from bleak.backends.device import BLEDevice
    infos = await asyncio.wait_for(DeviceInformation.find_all_async_aqs_filter(BluetoothLEDevice.get_device_selector()), 8)
    result = []
    for info in infos:
        if not info.name.startswith('47L121000'):
            continue
        device = await asyncio.wait_for(BluetoothLEDevice.from_id_async(info.id), 5)
        if device is None:
            continue
        try:
            address = ':'.join(f'{b:02X}' for b in device.bluetooth_address.to_bytes(6, 'big'))
            result.append((BLEDevice(address, info.name, None), info.name + ' • Windows จำไว้ (ยังไม่ยืนยันว่าออนไลน์)'))
        finally:
            device.close()
    return result
