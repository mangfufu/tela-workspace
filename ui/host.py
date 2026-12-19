"""Platform details shared by setup and the local server. Standard library only."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

LINUX = sys.platform.startswith('linux')
PORT = int(os.environ.get('TELA_UI_PORT') or 17861)
if not 1 <= PORT <= 65535:
    raise ValueError('TELA_UI_PORT must be between 1 and 65535')
LOCAL_URL = f'http://127.0.0.1:{PORT}'
PROGRAM = Path('bin/tela' if LINUX else 'bin/tela.exe')
LIBRARY = Path('lib/libtela.so' if LINUX else 'bin/tela.dll')
PYTHON = Path('bin/python' if LINUX else 'Scripts/python.exe')
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
command_line = shlex.join if LINUX else subprocess.list2cmdline

def desktop():
    if os.environ.get('TELA_UI_HEADLESS') == '1':
        return False
    return not LINUX or bool(os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY'))

def memory_gib():
    try:
        if LINUX:
            return round(os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') / 2**30)
        import ctypes
        class Memory(ctypes.Structure):
            _fields_=[('length',ctypes.c_uint32),('load',ctypes.c_uint32),('total',ctypes.c_uint64),('other',ctypes.c_uint64*6)]
        info=Memory()
        info.length=ctypes.sizeof(info)
        return round(info.total/2**30) if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info)) else 0
    except (ValueError,AttributeError,OSError):
        return 0


def show_folder(folder):
    if not desktop():return False
    if LINUX:
        if not shutil.which('xdg-open'):return False
        try:
            result=subprocess.run(['xdg-open',str(folder)],stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5)
            if result.returncode:return False
        except (OSError,subprocess.TimeoutExpired):return False
    else:os.startfile(folder)
    return True
