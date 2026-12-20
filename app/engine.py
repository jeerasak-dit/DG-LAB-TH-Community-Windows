import asyncio
import time
from core import bounded, Wave, SILENT
from transports import Demo, Bluetooth
from channel_settings import ChannelSettings,ChannelRuntime
from intensity_tracks import level, sample
from civet import Civet
from love_spouse import LoveChannel, WindowsBLEError
from love_usb import PhoneRelay
from civet_rules import CivetRules
from auto_play import AutoEnvelope, PROFILES
from axiom import AxiomRuntime
from accessory_control import AccessoryControl

class Engine:
    def __init__(self, emit):
        self.emit_callback = emit
        self.civet = Civet(self.sensor_event)
        self.aux = AccessoryControl(self)
        self.love_usb = PhoneRelay(self.emit_callback)
        self.love = LoveChannel(self.emit_callback,heartbeat=lambda:self.heartbeat)
        self.pressure = None
        self.pressure_time = 0
        self.simulated_pressure = 0
        self.transport = None; self.task = None; self.ready = False
        self.heartbeat = time.monotonic(); self.lock = asyncio.Lock()
        self.limits = (50, 50); self.targets = (0, 0); self.stop_requested = False
        self.muted = False
        self.channel_muted=(False,False)
        self.channel_enabled=(True,True)
        self.manual_waves=None
        self.pending_mode=None
        self.pending_settings={}
        self.hardware_request=None
        self.requested_limits=self.limits

    def sensor_event(self, kind, value):
        if kind == 'civet-pressure':
            self.pressure = value
            self.pressure_time = time.monotonic()
            self.aux.update_stop_rule()
        self.emit_callback(kind, value)

    def emit(self, kind, value):
        self.emit_callback(kind, value)
        if kind == 'lost':
            self.ready = False
            self.stop_requested = True
            asyncio.create_task(self.stop())

    async def connect(self, mode, arg=None):
        async with self.lock:
            await self._disconnect()
            self.emit('status', 'กำลังเชื่อมต่อ…')
            if mode == 'demo':
                transport = Demo()
            elif mode == 'ble':
                transport = Bluetooth(arg, self.emit)
            else:
                raise ValueError('รุ่นออฟไลน์รองรับเฉพาะโหมดทดลองและ Bluetooth โดยตรงเท่านั้น')
            try:
                await transport.connect()
                self.transport = transport
                self.ready = True
                self.emit('connected', mode)
                self.emit('status', 'พร้อมทดลอง • ไม่ส่งไปอุปกรณ์' if mode == 'demo' else
                          'Bluetooth พร้อม • ระดับศูนย์')
            except BaseException:
                self.ready = False
                self.emit('connected', '')
                raise

    async def scan(self):
        self.emit('scan', await Bluetooth.scan(self.emit))

    async def reconnect_latest(self):
        from bleak.backends.device import BLEDevice
        from verified_devices import last_connected
        address = last_connected()
        if address:
            try:
                await asyncio.wait_for(self.connect('ble',BLEDevice(address,'COYOTE 3.0',None)),10)
                return
            except Exception as error:
                self.emit('log', f'เชื่อมเครื่องล่าสุดไม่สำเร็จ กำลังค้นหาใหม่: {error}')
        devices = await Bluetooth.scan(self.emit)
        self.emit('scan', devices)
        for device,_ in devices:
            if address and device.address.upper()==address:
                await self.connect('ble',device)
                return
        self.emit('status','เลือก COYOTE จากผลค้นหาแล้วกดเชื่อมต่อ' if devices else 'ยังไม่พบ COYOTE ที่พร้อมเชื่อมต่อ')

    def set_mute(self, enabled):
        if self.task is not None and not self.stop_requested:
            self.muted = bool(enabled)
            if self.love.settings is not None and self.love.settings.source != 'solo':
                self.love.muted = self.muted

    def set_channel_state(self, enabled, muted):
        if self.task is not None and not self.stop_requested:
            if isinstance(self.transport,Bluetooth):
                for ch,on in enumerate(enabled):
                    if on and not self.channel_enabled[ch] and self.targets[ch]==0:
                        self.transport.wheel_stops[ch]=False
            self.channel_enabled=tuple(enabled)
            self.channel_muted=tuple(muted)

    def change_manual_wave(self,ch,wave):
        if self.pending_mode is not None and self.pending_mode['live_manual']:
            a,b,duration=self.pending_mode['segments'][0]
            self.pending_mode['segments']=[(wave,b,duration) if ch==0 else (a,wave,duration)]
        elif self.task is not None and self.manual_waves is not None:
            self.manual_waves[ch]=wave

    async def accessory(self, action, value=None):
        if action == 'scan':
            await self.civet.scan()
        elif action == 'connect':
            await self.civet.connect(value)
        elif action == 'latest':
            await self.civet.reconnect(value)
        elif action == 'power':
            await self.civet.power_settings(value)
        elif action == 'close':
            await self.civet.close()
        else:
            await self.civet.setting(action)

    async def device_accessory(self, kind, action, value=None):
        await self.aux.action(kind,action,value)

    async def listen_love_usb(self):
        await self.love_usb.listen()

    async def set_up_love_usb(self, adb_path):
        await self.love_usb.listen()
        await self.love_usb.set_up_usb(adb_path)

    async def read_love_radio(self):
        self.emit('love-radio', ('READING', None, None))
        try:
            result = await asyncio.wait_for(self.love.publisher.radio_status(), timeout=4)
        except (ImportError, OSError, RuntimeError, TimeoutError):
            result = ('READ_FAILED', None, None)
        self.emit('love-radio', result)

    async def test_love_ble(self):
        if self.love.task:
            return False
        self.emit('love-ble-result', ('', 'กำลังตรวจการส่ง Bluetooth ของ Windows…'))
        detail = 'STARTED'
        message = 'Windows ส่งแพ็กเก็ตวินิจฉัยครบ 4 รอบ'
        try:
            await self.love.publisher.test_radio(
                lambda line: self.emit('ble-log', f'Love Spouse C {line}'))
        except WindowsBLEError as error:
            detail = str(error).removeprefix('Windows BLE: ')
            message = {
                'RESOURCE_IN_USE': 'คิวส่ง BLE ของ Windows ยังไม่พร้อม ดูรายละเอียดในบันทึก BLE',
                'DISABLED_BY_USER': 'Windows ปฏิเสธสิทธิ์การส่ง BLE ให้เปิดโปรแกรมจาก Windows โดยตรงและตรวจสิทธิ์ Bluetooth',
                'DISABLED_BY_POLICY': 'นโยบาย Windows ปิดการส่ง BLE',
                'RADIO_NOT_AVAILABLE': 'Windows ไม่พบวิทยุ Bluetooth ที่เปิดอยู่',
                'NOT_SUPPORTED': 'อะแดปเตอร์ Windows ไม่รองรับการส่ง BLE แบบนี้',
            }.get(error.error, 'Windows เริ่มส่งแพ็กเก็ตทดสอบไม่สำเร็จ')
        except Exception as error:
            detail = str(error)
            message = 'Windows เริ่มส่งแพ็กเก็ตทดสอบไม่สำเร็จ'
        self.emit('love-ble-result', (detail, message))
        self.emit('ble-log', f'Love Spouse C TX diagnostic: {detail}')
        return detail == 'STARTED'

    def love_publisher(self, via_phone):
        if not via_phone:
            return None
        if not self.love_usb.available:
            raise ValueError('รอแอปตัวส่ง Android เชื่อมผ่าน USB ก่อน')
        return self.love_usb

    async def start_love(self, settings, simulated, probe=False, via_phone=False):
        if settings.source!='solo':
            raise ValueError('เลือกรูปแบบเล่น C เดี่ยวก่อนเริ่มจากหน้า Love Spouse')
        if probe and not simulated and not via_phone and not await self.test_love_ble():
            return
        self.love.start(settings,simulated=simulated,probe=probe,publisher=self.love_publisher(via_phone))

    async def stop_love(self):
        await self.love.stop()

    async def shutdown(self):
        try:
            await self.disconnect()
        finally:
            try:
                await self.civet.close()
            finally:
                try:
                    await self.aux.close()
                finally:
                    await self.love_usb.close()

    async def hardware_options(self,profile,wheel):
        async with self.lock:
            if not self.ready or not isinstance(self.transport,Bluetooth):
                raise RuntimeError('ตัวเลือกนี้ใช้ได้เฉพาะ Bluetooth โดยตรงที่เชื่อมต่อแล้ว')
            if self.task and not self.stop_requested:
                result=asyncio.get_running_loop().create_future()
                self.hardware_request=(profile,wheel,result)
            elif self.task:
                raise RuntimeError('กำลังหยุดการเล่น')
            else:
                await self.transport.stop()
                await self.transport.hardware_options(profile,wheel)
                result=None
        if result is not None:
            await result
        self.emit('status','อุปกรณ์ตอบรับตัวเลือกฮาร์ดแวร์ที่ส่งแล้ว • ระดับศูนย์ขณะส่ง')

    def set_targets(self, values):
        self.targets = tuple(min(bounded(x, 0, 200, 'ระดับเป้าหมาย'), limit)
                             for x,limit in zip(values,self.requested_limits))

    def set_live_limits(self, limits, targets):
        self.requested_limits = tuple(bounded(n, 0, 200, 'ขีดจำกัด') for n in limits)
        self.set_targets(targets)

    def set_live_timing(self, duration_ms, ramp_ms):
        self.duration_ms=bounded(duration_ms,1,3600000,'เวลา (ms)')
        self.ramp_ms=bounded(ramp_ms,1,60000,'เวลาเพิ่มหนึ่งระดับ (ms)')

    def switch_mode(self, source):
        if self.task and not self.stop_requested:
            self.pending_mode=source

    def validate_edge(self, edge):
        if edge is None:
            return
        if edge['high']-edge['low']<edge.get('gap',.3)-1e-9:
            raise ValueError('เส้นกลับมาเล่นต้องต่ำกว่าเส้นพักตามระยะที่กำหนด')
        if edge.get('final_count_max') and not 1<=edge.get('final_count',0)<=edge['final_count_max']:
            raise ValueError('จำนวนรอบสุ่มต้องเริ่มที่อย่างน้อย 1 และค่าสูงสุดต้องไม่น้อยกว่าค่าต่ำสุด')
        if edge['demo'] != isinstance(self.transport,Demo):
            raise ValueError('แรงดันจำลองใช้กับโหมดทดลองเท่านั้น และแรงดันจริงใช้กับอุปกรณ์จริง')
        if not edge['demo'] and (self.pressure is None or time.monotonic()-self.pressure_time>1):
            raise ValueError('เริ่มรับแรงดัน Civet ก่อน')

    def update_playback(self, changes):
        if not self.task or self.stop_requested:
            return
        if 'source' in changes:
            self.pending_mode=changes.pop('source')
        self.pending_settings.update(changes)

    async def start(self, config):
        async with self.lock:
            if not self.ready or not self.transport:
                raise RuntimeError('กรุณาเชื่อมต่อและเลือกอุปกรณ์ให้พร้อมก่อน')
            if self.task:
                return
            self.validate_edge(config.get('edge'))
            love_config=config.get('love')
            if love_config is not None:
                love_settings,love_simulated,via_phone=love_config
                self.love_publisher(via_phone)
                love_settings.validate()
                if love_settings.source=='solo' or self.love.task is not None:
                    raise ValueError('หยุดช่อง C เดิมก่อนเริ่มเล่นพร้อม A/B')
                if not love_simulated and not isinstance(self.transport,Bluetooth):
                    raise ValueError('เล่นสามช่องแบบออฟไลน์ต้องใช้ COYOTE Bluetooth โดยตรง')
            limits = tuple(config['limits'])
            if len(limits) != 2:
                raise ValueError('ต้องกำหนดขีดจำกัดทั้งสองช่อง')
            for n in limits: bounded(n, 0, 200, 'ขีดจำกัด')
            duration_ms=config['duration_ms'] if 'duration_ms' in config else (
                bounded(config['seconds'],1,3600,'เวลาหยุดอัตโนมัติ')*1000)
            ramp_ms=config.get('ramp_ms')
            if ramp_ms is None:
                ramp_ms=round(1000/bounded(config['ramp'],1,10,'ความเร็วเพิ่มระดับ'))
            self.set_live_timing(duration_ms,ramp_ms)
            if not config['segments']:
                raise ValueError('ไม่มีคลื่นในรายการ')
            for wa, wb, seconds in config['segments']:
                if not isinstance(wa, Wave) or not isinstance(wb, Wave):
                    raise ValueError('คลื่นไม่ถูกต้อง')
                bounded(seconds, 1, 3600, 'เวลารายการ')
            self.limits = self.requested_limits = limits
            self.pending_mode=None
            self.pending_settings.clear()
            self.set_targets(config['targets'])
            config=dict(config)
            if 'channel_settings' in config:
                if len(config['channel_settings'])!=2:raise ValueError('ต้องมีการตั้งค่าสองช่อง')
                config['processors']=[ChannelRuntime(ChannelSettings.from_dict(doc),limits[ch]) for ch,doc in enumerate(config['channel_settings'])]
            self.stop_requested = False
            self.muted = False
            self.channel_enabled=tuple(config.get('channel_enabled',(True,True)))
            self.channel_muted=tuple(config.get('channel_muted',(False,False)))
            self.manual_waves=list(config['segments'][0][:2]) if config.get('live_manual') else None
            await self.transport.stop()
            if isinstance(self.transport,Bluetooth):
                self.transport.reset_wheel_stops()
            await self.transport.configure(limits, config['balance'])
            if self.stop_requested:
                await self.transport.stop()
                return
            self.heartbeat = time.monotonic()
            if love_config is not None:
                self.love.start(love_settings,simulated=love_simulated,publisher=self.love_publisher(via_phone))
            self.task = asyncio.create_task(self._play(config))
            self.emit('playing', True)

    async def _play(self, config):
        started = time.monotonic(); previous = started; position = 0
        values = [0., 0.]; segment_index = -1; segment_start = started
        total_segment_time = sum(s[2] for s in config['segments'])
        reason = 'ครบเวลาที่กำหนด'
        audio = config.get('audio')
        edge = config.get('edge')
        funscript=config.get('funscript')
        auto_index=config.get('auto')
        auto=AutoEnvelope(auto_index) if auto_index is not None else None
        axiom=AxiomRuntime(config['axiom']) if config.get('axiom') else None
        source_started=started
        last_commands=(0,0)
        balance=tuple(config['balance'])
        requested_balance=balance
        hardware_inflight=None
        active_waves=list(self.manual_waves) if self.manual_waves is not None else None
        wave_positions=[0,0]
        rules = CivetRules(edge) if edge else None
        try:
            if audio:
                audio.start()
                source_started = started = previous = time.monotonic()
            while not self.stop_requested:
                now = time.monotonic(); elapsed = now - started
                if elapsed >= self.duration_ms/1000:
                    break
                if now - self.heartbeat > 2:
                    raise RuntimeError('หน้าจอไม่ตอบสนองเกิน 2 วินาที')
                if now - previous > max(.7, self.transport.interval * 3):
                    raise RuntimeError('การส่งข้อมูลล่าช้า — หยุดและเริ่มใหม่ด้วยตนเอง')
                changes,self.pending_settings=self.pending_settings,{}
                if 'profiles' in changes:
                    incoming=[ChannelSettings.from_dict(doc) for doc in changes['profiles']]
                    old=config.get('processors',())
                    config['processors']=[
                        old[ch] if ch<len(old) and old[ch].s==settings else ChannelRuntime(settings,self.limits[ch])
                        for ch,settings in enumerate(incoming)]
                if 'edge' in changes:
                    proposed=changes['edge']
                    try:
                        self.validate_edge(proposed)
                    except ValueError as error:
                        self.emit('live-warning',str(error))
                    else:
                        if proposed is None:
                            rules=None
                            self.emit('edge-state','หยุด')
                        elif rules is None:
                            rules=CivetRules(proposed)
                            rules.phase_since=rules.adjusted=rules.compensated_at=elapsed
                        else:
                            rules.reconfigure(proposed,elapsed)
                        edge=proposed
                if 'balance' in changes:
                    requested_balance=tuple(changes['balance'])
                if self.hardware_request is not None:
                    profile,wheel,hardware_inflight=self.hardware_request
                    self.hardware_request=None
                    await self.transport.output((0,0),[[SILENT]*self.transport.count for _ in range(2)])
                    last_commands=(0,0)
                    self.love.follow(last_commands,self.limits,self.muted)
                    if self.stop_requested:
                        break
                    await self.transport.hardware_options(profile,wheel)
                    hardware_inflight.set_result(None)
                    hardware_inflight=None
                    values=[0.,0.]
                    previous=now=time.monotonic()
                    elapsed=now-started
                if self.pending_mode is not None:
                    source,self.pending_mode=self.pending_mode,None
                    replacement=source.get('audio')
                    same_audio=audio is replacement or (audio is not None and replacement is not None
                        and (audio.mode,audio.device,audio.filename)==(replacement.mode,replacement.device,replacement.filename))
                    restart=('mode' not in source or config.get('mode')!=source['mode']
                             or config.get('script_id')!=source.get('script_id') or not same_audio)
                    if restart:
                        silence=[[SILENT]*self.transport.count for _ in range(2)]
                        await self.transport.output((0,0),silence)
                        if self.stop_requested:
                            break
                        last_commands=(0,0)
                        self.love.follow(last_commands,self.limits,self.muted)
                        if audio is not None:
                            audio.close()
                            audio=None
                            self.emit('audio-levels',[0.,0.])
                        audio=replacement
                        if audio is not None:
                            audio.start()
                        values=[0.,0.]
                        position=0
                        segment_index=-1
                        wave_positions=[0,0]
                        source_started=previous=now=time.monotonic()
                        elapsed=now-started
                    elif audio is not None:
                        audio.mappings=replacement.mappings
                        audio.monitor=replacement.monitor
                    if source.get('axiom'):
                        if axiom is None or restart:axiom=AxiomRuntime(source['axiom'],0)
                        else:axiom.update(source['axiom'])
                    else:axiom=None
                    config.update(source)
                    config['audio']=audio
                    funscript=source.get('funscript')
                    next_auto=source.get('auto')
                    if next_auto!=auto_index or restart:
                        auto=AutoEnvelope(next_auto) if next_auto is not None else None
                    auto_index=next_auto
                    self.manual_waves=list(source['segments'][0][:2]) if source['live_manual'] else None
                    if restart:
                        active_waves=list(self.manual_waves) if self.manual_waves is not None else None
                    total_segment_time=sum(segment[2] for segment in config['segments'])
                limits=self.requested_limits
                if limits != self.limits or requested_balance!=balance:
                    capped=tuple(min(command,limit) for command,limit in zip(last_commands,limits))
                    if capped != last_commands:
                        await self.transport.output(capped,[[SILENT]*self.transport.count for _ in range(2)])
                        last_commands=capped
                    if self.stop_requested:
                        break
                    await self.transport.configure(limits,requested_balance)
                    balance=requested_balance
                    self.limits=limits
                    for processor,limit in zip(config.get('processors',()),limits):
                        processor.hard=limit
                    if self.stop_requested or self.requested_limits != limits:
                        previous=time.monotonic()
                        continue
                    now=time.monotonic()
                    elapsed=now-started
                source_elapsed=now-source_started
                remaining=self.duration_ms/1000-elapsed
                if funscript:
                    remaining=min(remaining,funscript.duration-source_elapsed)
                if remaining<=0:
                    if funscript and source_elapsed>=funscript.duration:
                        reason='เล่น Funscript จบแล้ว'
                    break
                phase = source_elapsed % total_segment_time
                index = 0
                for i, (_, _, duration) in enumerate(config['segments']):
                    if phase < duration: index = i; break
                    phase -= duration
                if index != segment_index:
                    segment_index = index; position = 0; segment_start = now
                    self.emit('segment', index)
                wa, wb, _ = config['segments'][index]
                names = [wa.name, wb.name] if auto_index is None else [PROFILES[auto_index][0]]*2
                axiom_factors=None
                if axiom is not None:
                    (wa,wb),axiom_factors,position=axiom.sample(source_elapsed)
                    names=[wa.name,wb.name]
                dt = now - previous
                factor=1
                if auto is not None:
                    low,high,speed=config.get('auto_options',(0,100,100))
                    rate=speed/100
                    factor=(low+(high-low)*auto.at(source_elapsed*rate,self.duration_ms*rate/1000))/100
                for ch in range(2):
                    target = min(self.targets[ch], self.limits[ch])*(axiom_factors[ch] if axiom_factors is not None else factor)
                    values[ch] = min(target, values[ch] + dt*1000/self.ramp_ms) if target > values[ch] else target
                commands = tuple(int(v) for v in values)
                frames = [[wave.sample(position + j) for j in range(self.transport.count)] for wave in (wa, wb)]
                axiom_commands=commands if axiom is not None else None
                if config.get('tracks') is not None:
                    from math import floor
                    commands = list(commands)
                    for ch, track in enumerate(config['tracks']):
                        if not track:
                            names[ch] = '—'
                            commands[ch] = 0
                            frames[ch] = [SILENT] * self.transport.count
                            continue
                        entries = [sample(track, source_elapsed + j * .1) for j in range(self.transport.count)]
                        names[ch] = entries[0][0].name
                        frames[ch] = [wave.sample(floor(phase * 10)) for wave, phase, _ in entries]
                        commands[ch] = min(int(min(level(ramp, phase), commands[ch])) if ramp else commands[ch]
                                           for _, phase, ramp in entries)
                    commands = tuple(commands)
                if self.manual_waves is not None:
                    commands=list(commands)
                    for ch,wave in enumerate(self.manual_waves):
                        if wave is not active_waves[ch]:
                            active_waves[ch]=wave
                            wave_positions[ch]=0
                            values[ch]=0.
                            commands[ch]=0
                        names[ch]=wave.name
                        frames[ch]=[wave.sample(wave_positions[ch]+j) for j in range(self.transport.count)]
                        wave_positions[ch]+=self.transport.count
                    commands=tuple(commands)
                if funscript:
                    frames=funscript.frames(source_elapsed,self.transport.count)
                    names=[funscript.name]*2
                if edge:
                    pressure = self.simulated_pressure if edge['demo'] else self.pressure
                    if pressure is None or (not edge['demo'] and now-self.pressure_time>1):
                        raise RuntimeError('ข้อมูล Civet ขาด เล่นต่อไม่ได้')
                    stamp = now if edge['demo'] else self.pressure_time
                    rules.update(pressure, stamp, elapsed)
                    self.emit('edge-reading', (rules.phase, rules.count, rules.low, rules.high))
                    if rules.finished(elapsed):
                        reason = 'ครบเวลาช่วงสุดท้ายของ Civet'
                        break
                    phase_waves = edge.get('waves', {}).get(rules.phase, ())
                    frame_index = max(0, int((elapsed - rules.phase_since) * 10))
                    for ch, wave in enumerate(phase_waves):
                        if wave is not None and edge['channels'][ch]:
                            frames[ch] = [wave.sample(frame_index+j) for j in range(self.transport.count)]
                            names[ch] = wave.name
                profile_states=[]
                if 'processors' in config:
                    processed_commands=[]
                    for ch,processor in enumerate(config['processors']):
                        chunk=[];strengths=[];state=None
                        for j,frame in enumerate(frames[ch]):
                            strength,frame,state=processor.step(frame,commands[ch],elapsed+j*.1)
                            strengths.append(strength);chunk.append(frame)
                        frames[ch]=chunk;processed_commands.append(min(commands[ch],min(strengths)) if config.get('tracks') is not None or funscript else min(strengths));profile_states.append(state)
                    commands=tuple(processed_commands)
                if audio:
                    from audio_control import map_frame
                    try:levels=audio.read_levels()
                    except EOFError:
                        reason='ไฟล์เสียงจบแล้ว';break
                    frames=[[map_frame(f,levels[ch],audio.mappings[ch]) for f in frames[ch]] for ch in range(2)]
                    self.emit('audio-levels',levels)
                if edge:
                    if rules.phase != 'กำลังเล่น':
                        channels = edge.get('channels', (True, True))
                        prefix = 'cool' if rules.phase == 'พัก' else 'final'
                        phase_commands = list(commands)
                        for ch, selected in enumerate(channels):
                            if not selected:
                                continue
                            percent = edge.get(f'{prefix}_{"ab"[ch]}', 0 if prefix == 'cool' else 100)
                            phase_commands[ch] = commands[ch]*percent//100
                            if not phase_commands[ch]:
                                frames[ch] = [SILENT]*self.transport.count
                        commands = tuple(phase_commands)
                muted=self.muted
                enabled=self.channel_enabled
                wheel=tuple(self.transport.wheel_stops) if isinstance(self.transport,Bluetooth) else (False,False)
                paw=self.aux.coyote_gate()
                gated=tuple(wheel[ch] or muted or self.channel_muted[ch] or not enabled[ch] or paw[ch] for ch in range(2))
                if any(gated):
                    commands=tuple(0 if gated[ch] else commands[ch] for ch in range(2))
                    for ch in range(2):
                        if gated[ch]:
                            values[ch]=0.
                            frames[ch]=[SILENT]*self.transport.count
                if axiom_commands is not None:
                    commands=tuple(min(commands[ch],axiom_commands[ch]) for ch in range(2))
                    for ch in range(2):
                        if not commands[ch]:frames[ch]=[SILENT]*self.transport.count
                sent=await self.transport.output(commands, frames)
                if sent is not None:
                    commands=sent
                last_commands=commands
                if not isinstance(self.transport,Demo):
                    self.aux.coyote=(time.monotonic(),commands,self.limits,frames)
                self.love.follow(commands,self.limits,self.muted)
                self.emit('tick', {'command': commands, 'elapsed': elapsed, 'remaining': remaining,
                                   'frames': frames, 'wave_names': names,
                                   **({'axiom':f'Axiom · {axiom.phase} · round {axiom.round} · {max(0,axiom.end-source_elapsed):.1f} s · '+ ' / '.join(names)} if axiom else {}),'muted':muted,'gated':gated,'enabled':enabled,
                                   **({'script_time':(max(0,funscript.position(source_elapsed)),funscript.end)} if funscript else {}),
                                   **({'profiles':profile_states} if profile_states else {})})
                previous = now; position += self.transport.count
                await asyncio.sleep(max(0, self.transport.interval - (time.monotonic() - now)))
        except asyncio.CancelledError:
            reason = 'หยุดตามคำสั่ง'
        except Exception as e:
            if hardware_inflight is not None and not hardware_inflight.done():
                hardware_inflight.set_exception(e)
            reason = 'หยุด: ' + str(e); self.ready = False
            self.emit('error', reason)
        finally:
            self.aux.coyote = None
            self.love.request_stop(linked_only=True)
            self.targets = (0, 0)
            self.muted = False
            self.manual_waves = None
            self.pending_mode = None
            self.pending_settings.clear()
            pending_hardware=self.hardware_request
            self.hardware_request=None
            for result in (hardware_inflight,pending_hardware[2] if pending_hardware else None):
                if result is not None and not result.done():
                    result.set_exception(RuntimeError('หยุดก่อนส่งค่าฮาร์ดแวร์เสร็จ'))
            try:
                await self.transport.stop()
                self.emit('status', reason + ' • ส่งคำสั่งศูนย์แล้ว')
            except Exception as e:
                self.ready = False
                self.emit('error', 'ยืนยันการหยุดไม่ได้ — กรุณาหยุดที่ตัวเครื่อง: ' + str(e))
                self.emit('status', 'สถานะอุปกรณ์ไม่แน่นอน • กรุณาหยุดที่ตัวเครื่อง')
            self.task = None
            self.emit('playing', False)
            if edge:self.emit('edge-state','หยุด')
            if audio:
                try:audio.close()
                except Exception as e:self.emit('log','ปิดระบบเสียง: '+str(e))
                self.emit('audio-levels',[0.,0.])

    async def _stop(self):
        self.love.request_stop()
        self.aux.stopping = True
        try:
            await self._stop_coyote()
        finally:
            try:
                await self.love.stop()
            finally:
                await self.aux.stop_opossum()

    async def _stop_coyote(self):
        self.stop_requested = True
        if self.task:
            task = self.task
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                # Cancellation may arrive before _play enters its try/finally.
                await self.transport.stop()
                self.task = None
        elif self.transport:
            try:
                await self.transport.stop()
                self.emit('status', 'ส่งคำสั่งหยุดและได้รับการตอบรับแล้ว')
            except Exception:
                self.ready = False
                raise
        self.targets = (0, 0)
        self.emit('playing', False)

    async def stop(self):
        # Raise flag before acquiring lock so an in-progress operation cannot restart playback.
        self.stop_requested = True
        async with self.lock:
            await self._stop()

    async def _disconnect(self):
        try:
            await self._stop()
        finally:
            self.ready = False
            if self.transport:
                transport, self.transport = self.transport, None
                try:
                    await transport.close()
                finally:
                    self.emit('connected', '')

    async def disconnect(self):
        async with self.lock:
            await self._disconnect()
            self.emit('status', 'ยังไม่ได้เชื่อมต่อ')
