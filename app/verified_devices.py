"""Locally remembered addresses whose COYOTE GATT characteristics were verified."""
import json
import re
import sys
import os
from pathlib import Path

def path():
    if getattr(sys,'frozen',False):
        local=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'AppData'/'Local')
        return local/'LocalTools'/'CoyoteThaiPreview'/'verified-devices.json'
    return Path(__file__).with_name('verified-devices.json')

def addresses():
    sources=[Path(__file__).with_name('verified-devices.json'),path()]
    if getattr(sys,'frozen',False):
        sources.append(Path(sys.executable).with_name('verified-devices.json'))
    found=set()
    for source in sources:found.update(read_addresses(source))
    return found

def read_addresses(source):
    try:
        data=json.loads(source.read_text('utf-8'))
        if not isinstance(data,list):return set()
        return {a.upper() for a in data if isinstance(a,str) and re.fullmatch(r'(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}',a)}
    except (OSError,ValueError):return set()

def remember(address):
    current=addresses();current.add(address.upper())
    target=path();temp=target.with_suffix('.tmp')
    target.parent.mkdir(parents=True,exist_ok=True)
    temp.write_text(json.dumps(sorted(current)),'utf-8');temp.replace(target)

def last_connected():
    target=path().with_name('last-coyote.json')
    candidates=read_addresses(target)
    if len(candidates)==1:
        return next(iter(candidates))
    known=addresses()
    return next(iter(known)) if len(known)==1 else None

def remember_connected(address):
    remember(address)
    target=path().with_name('last-coyote.json')
    temp=target.with_suffix('.tmp')
    temp.write_text(json.dumps([address.upper()]),'utf-8')
    temp.replace(target)
