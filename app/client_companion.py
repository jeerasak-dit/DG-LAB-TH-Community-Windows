"""Host the device controls inside the Client over a private local pipe."""

import json
import re

from PySide6.QtCore import QObject, QTimer
from PySide6.QtNetwork import QLocalSocket

from appearance import tr
from client_playback import ClientPlayback
from client_surface import ClientSurface


class ClientCompanion(QObject):
    def __init__(self, window, server, language):
        super().__init__(window)
        self.window = window
        self.last_status = None
        self.surface = ClientSurface(window)
        self.page = ''
        self.surface_error = ''
        self.native = ClientPlayback(window.runner.engine)
        self.native_pending = False
        self.socket = QLocalSocket(self)
        self.socket.setReadBufferSize(800000)
        self.socket.readyRead.connect(self.read_messages)
        self.socket.connected.connect(self.publish)
        self.socket.disconnected.connect(window.request_exit)
        self.socket.errorOccurred.connect(lambda _: window.request_exit())
        window.bus.event.connect(self.engine_event)
        self.timer = QTimer(self, interval=200)
        self.timer.timeout.connect(self.publish)
        self.timer.start()
        self.set_language(language)
        self.socket.connectToServer(server)

    def set_language(self, language):
        index = self.window.language_choice.findData(language)
        if index >= 0:
            self.window.language_choice.setCurrentIndex(index)

    def open_page(self, page):
        window = self.window
        devices = {'devices': 0, 'civet': 1, 'love': 2, 'opossum': 3, 'paw': 4}
        if page in devices:
            window.nav.setCurrentRow(0)
            window.pages.setCurrentIndex(0)
            window.device_tabs.setCurrentIndex(devices[page])
            if page == 'devices':
                window.coyote_tabs.setCurrentIndex(0)
        elif page in ('playback', 'sequence', 'auto', 'funscript', 'audio', 'settings'):
            window.client_playback_tab(('playback', 'sequence', 'auto', 'funscript', 'audio', 'settings').index(page))
        elif page in ('waves', 'editor'):
            window.nav.setCurrentRow(2)
            window.pages.setCurrentIndex(2)
            window.wave_tabs.setCurrentIndex(int(page == 'editor'))
        elif page == 'logs':
            window.pages.setCurrentIndex(3)
        else:
            window.nav.setCurrentRow(0)
        self.page = page
        self.publish()

    def read_messages(self):
        while self.socket.canReadLine():
            try:
                message = json.loads(bytes(self.socket.readLine(800000)))
                if not isinstance(message, dict):
                    continue
            except (ValueError, UnicodeError):
                continue
            command = message.get('command')
            if command == 'language':
                self.set_language(message.get('value'))
            elif command == 'open':
                self.open_page(message.get('page'))
            elif command == 'layout':
                try:
                    self.surface.move(message)
                    self.surface_error = ''
                except (KeyError, ValueError, OSError) as error:
                    self.surface_error = str(error)
                self.publish()
            elif command == 'theme':
                theme = self.window.theme_choice
                index = theme.findData(message.get('value'))
                if index >= 0:
                    theme.setCurrentIndex(index)
            elif command == 'stop':
                self.window.stop()
            elif command == 'floating':
                self.window.show_floating()
            elif command == 'quit':
                self.window.request_exit()
            elif command == 'arm':
                self.set_native(True)
            elif command in ('native-limits', 'native-wave', 'native-clear', 'native-strength'):
                self.run_native(self.native.apply(message))
        if self.socket.bytesAvailable() >= 800000:
            self.socket.abort()

    def engine_event(self, kind, value):
        if self.native.armed and ((kind == 'playing' and not value)
                                  or kind == 'lost' or (kind == 'connected' and not value)):
            self.set_native(False)

    def run_native(self, coroutine):
        from asyncio import run_coroutine_threadsafe
        future = run_coroutine_threadsafe(coroutine, self.window.runner.loop)
        def done(completed):
            try:
                completed.result()
            except Exception as error:
                self.window.bus.event.emit('log', str(error))
        future.add_done_callback(done)
        return future

    def set_native(self, armed):
        window = self.window
        if armed and (window.playing or window.busy or not window.play_button.isEnabled()
                      or self.native.armed or self.native_pending):
            return
        if armed:
            self.native_pending = True
            future = self.run_native(self.native.arm(
                [w.value() for w in window.limits], tuple(w.value() for w in window.balance),
                window.play_duration_ms(), window.ramp.value()))
            future.add_done_callback(lambda _: setattr(self, 'native_pending', False))
        else:
            self.run_native(self.native.disarm())

    def publish(self):
        if self.socket.state() != QLocalSocket.LocalSocketState.ConnectedState:
            return
        window = self.window
        battery = re.search(r'(\d+)%', window.battery_badge.text())
        state = {
            'mode': window.mode,
            'status': tr(window.badge.text()),
            'battery': int(battery[1]) if battery else -1,
            'playing': window.playing,
            'ready': window.play_button.isEnabled() or window.playing,
            'native': self.native.armed and self.native.engine.ready,
            'clock': window.footer_time.text(),
            'a': int(window.command_labels[0].text()),
            'b': int(window.command_labels[1].text()),
            'surface': str(self.surface.handle),
            'attached': bool(self.surface.parent),
            'surfaceVisible': self.surface.visible,
            'surfaceError': self.surface_error,
            'page': self.page,
        }
        if state != self.last_status:
            self.socket.write((json.dumps(state, ensure_ascii=False) + '\n').encode('utf-8'))
            self.last_status = state
