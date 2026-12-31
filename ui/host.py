"""Platform details shared by setup and the local server. Standard library only."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time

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

def physical_memory():
    """Physical total and available bytes, including reclaimable memory."""
    try:
        if LINUX:
            values={}
            with open('/proc/meminfo',encoding='ascii') as f:
                for line in f:
                    name,_,value=line.partition(':')
                    if name in ('MemTotal','MemAvailable'):values[name]=int(value.split()[0])*1024
                    if len(values)==2:break
            return values.get('MemTotal',0),values.get('MemAvailable')
        import ctypes
        class Memory(ctypes.Structure):
            _fields_=[('length',ctypes.c_uint32),('load',ctypes.c_uint32),('total',ctypes.c_uint64),
                      ('available',ctypes.c_uint64),('other',ctypes.c_uint64*5)]
        info=Memory()
        info.length=ctypes.sizeof(info)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info)):return info.total,info.available
    except (ValueError,AttributeError,OSError,IndexError):pass
    return 0,None

def memory_gib():
    total,_=physical_memory()
    if not total and LINUX:
        try:total=os.sysconf('SC_PHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')
        except (ValueError,AttributeError,OSError):pass
    return round(total/2**30)

def cpu_times():
    """Total and idle ticks for the whole machine. Sampling must never sleep."""
    try:
        if LINUX:
            with open('/proc/stat',encoding='ascii') as f:
                ticks=list(map(int,f.readline().split()[1:9]))  # guest time is included in user time
            return sum(ticks),ticks[3]+ticks[4]
        import ctypes
        idle,kernel,user=ctypes.c_uint64(),ctypes.c_uint64(),ctypes.c_uint64()
        if ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle),ctypes.byref(kernel),ctypes.byref(user)):
            return kernel.value+user.value,idle.value
    except (ValueError,AttributeError,OSError,IndexError):pass

def system_sample(previous,current):
    total,available=physical_memory()
    data={'at':time.time()}
    if total and available is not None:
        data.update(total=total//2**20,available=available//2**20)
    if current and previous and current[0]>previous[0]:
        busy=1-(current[1]-previous[1])/(current[0]-previous[0])
        data['cpu']=max(0,min(100,round(100*busy)))
    return data

def gpu_sample():
    fields='utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw,power.limit'
    try:
        v=subprocess.check_output(['nvidia-smi','--query-gpu='+fields,'--format=csv,noheader,nounits'],
            text=True,timeout=5,creationflags=NO_WINDOW)
        data={}
        for key,value in zip(('load','used','total','temp','watts','limit'),v.splitlines()[0].split(',')):
            try:data[key]=round(float(value))
            except (ValueError,OverflowError):pass  # N/A on some drivers, especially under WSL
        return data
    except (OSError,ValueError,IndexError,subprocess.SubprocessError):return {}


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
