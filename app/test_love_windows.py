import asyncio
from types import SimpleNamespace

import pytest
from winrt.windows.devices.bluetooth import genericattributeprofile as gatt

from love_spouse import FAMILY, WindowsAdvertiser, WindowsBLEError, windows_command_uuid


Status = gatt.GattServiceProviderAdvertisementStatus


class FakeProvider:
    def __init__(self, status=Status.STARTED, error='SUCCESS'):
        self.advertisement_status = Status.CREATED
        self.start_status = status
        self.error = error
        self.stop_count = 0

    def add_advertisement_status_changed(self, handler):
        self.handler = handler
        return 1

    def remove_advertisement_status_changed(self, token):
        self.handler = None

    def start_advertising(self, params):
        assert params.is_connectable and params.is_discoverable
        self.advertisement_status = self.start_status
        self.handler(self, SimpleNamespace(status=self.start_status, error=SimpleNamespace(name=self.error)))

    def stop_advertising(self):
        assert self.advertisement_status != Status.STOPPED
        self.stop_count += 1
        self.advertisement_status = Status.STOPPED


def test_windows_uuid_matches_verified_stop_and_pattern_1():
    assert str(windows_command_uuid(FAMILY, 0)) == '19008b4a-7ac1-a7a5-f5c9-5314fb7a5b67'
    assert str(windows_command_uuid(FAMILY, 1)) == '19008b4a-7ad0-2ea4-f5c9-5314fb7a5b67'


def test_precaches_stop_and_switches_between_active_gatt_providers(monkeypatch):
    providers = {}

    async def create(uuid):
        assert uuid not in providers
        providers[uuid] = FakeProvider()
        return SimpleNamespace(service_provider=providers[uuid])

    monkeypatch.setattr(gatt, 'GattServiceProvider', SimpleNamespace(create_async=create))

    async def run():
        advertiser = WindowsAdvertiser()
        await advertiser.send(FAMILY, 1)
        await advertiser.send(FAMILY, 0)
        await advertiser.stop()
        await advertiser.stop()

    asyncio.run(run())
    assert list(providers) == [windows_command_uuid(FAMILY, n) for n in (0, 1)]
    assert all(provider.stop_count == 1 for provider in providers.values())


def test_reports_gatt_abort_without_stopping_inactive_provider(monkeypatch):
    provider = FakeProvider(Status.ABORTED, 'RESOURCE_IN_USE')

    async def create(uuid):
        return SimpleNamespace(service_provider=provider)

    monkeypatch.setattr(gatt, 'GattServiceProvider', SimpleNamespace(create_async=create))
    with pytest.raises(WindowsBLEError, match='ABORTED / RESOURCE_IN_USE'):
        asyncio.run(WindowsAdvertiser().send(FAMILY, 0))
    assert provider.stop_count == 0 and provider.handler is None
