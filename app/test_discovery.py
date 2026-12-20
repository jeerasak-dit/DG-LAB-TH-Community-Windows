import asyncio
from types import SimpleNamespace
import pytest
from transports import Bluetooth

@pytest.fixture(autouse=True)
def isolated_verified(monkeypatch,tmp_path):
    import verified_devices
    monkeypatch.setattr(verified_devices,'path',lambda:tmp_path/'verified.json')

def test_verified_nameless_device_is_visible(monkeypatch):
    import verified_devices,windows_devices,bleak,sys
    monkeypatch.setattr(sys,'platform','win32')
    verified_devices.remember('AA:BB:CC:DD:EE:FF')
    device=SimpleNamespace(address='AA:BB:CC:DD:EE:FF',name=None)
    stranger=SimpleNamespace(address='00:00:00:00:00:00',name=None)
    async def remembered():return []
    async def discover(**kw):return {'a':(device,SimpleNamespace(local_name=None)),'b':(stranger,SimpleNamespace(local_name=None))}
    monkeypatch.setattr(windows_devices,'remembered_coyotes',remembered)
    monkeypatch.setattr(bleak.BleakScanner,'discover',discover)
    result=asyncio.run(Bluetooth.scan())
    assert len(result)==1 and result[0][0] is device

@pytest.mark.parametrize('scan_fails',[False,True])
def test_remembered_device_survives_missing_advertisement(monkeypatch,scan_fails):
    import windows_devices,bleak,sys
    monkeypatch.setattr(sys,'platform','win32')
    device=SimpleNamespace(address='AA:BB:CC:DD:EE:FF')
    async def remembered():return [(device,'47L121000 remembered')]
    async def discover(**kw):
        if scan_fails:raise RuntimeError('scanner unavailable')
        return {}
    monkeypatch.setattr(windows_devices,'remembered_coyotes',remembered)
    monkeypatch.setattr(bleak.BleakScanner,'discover',discover)
    assert asyncio.run(Bluetooth.scan())[0][0] is device

def test_live_device_preferred_and_unrelated_advertisements_excluded(monkeypatch):
    import windows_devices,bleak,sys
    monkeypatch.setattr(sys,'platform','win32')
    cached=SimpleNamespace(address='AA:BB:CC:DD:EE:FF')
    live=SimpleNamespace(address=cached.address,name='47L121000')
    other=SimpleNamespace(address='00:00:00:00:00:00',name='Other')
    async def remembered():return [(cached,'remembered')]
    async def discover(**kw):return {'a':(live,SimpleNamespace(local_name=live.name)),'b':(other,SimpleNamespace(local_name=other.name))}
    monkeypatch.setattr(windows_devices,'remembered_coyotes',remembered)
    monkeypatch.setattr(bleak.BleakScanner,'discover',discover)
    assert asyncio.run(Bluetooth.scan())==[(live,'47L121000')]
