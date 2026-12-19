"""Move validated local output files to the system trash, without an unlink fallback."""
import ctypes as c
import os, shutil, subprocess
from uuid import UUID

def _guid(value):
    return c.create_string_buffer(UUID(value).bytes_le,16)

def _method(obj,index,*arguments):
    address=c.cast(obj,c.POINTER(c.POINTER(c.c_void_p)))[0][index]
    return c.WINFUNCTYPE(c.HRESULT,c.c_void_p,*arguments)(address)

def trash_command():
    if gio:=shutil.which('gio'):return [gio,'trash']
    if trash:=shutil.which('trash-put'):return [trash]
    return None

def recycle_outputs(paths):
    if not paths:return
    if os.name!='nt':
        cmd=trash_command()
        if not cmd:raise OSError('缺少 gio 或 trash-put，无法移入回收站')
        for path in paths:
            if not path.is_absolute():raise OSError('Expected absolute path')
            # No --force, no permanent-delete fallback, even on foreign mounts.
            if subprocess.run([*cmd,str(path)],stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
                raise OSError('回收操作未全部完成')
        return
    ole=c.OleDLL('ole32')
    shell=c.OleDLL('shell32')
    ptr=c.c_void_p
    operation=ptr()
    ole.CoInitializeEx(None,2)  # COINIT_APARTMENTTHREADED
    try:
        clsid=_guid('3ad05575-8857-4850-9277-11b85bdb8e09')
        interface=_guid('947aab5f-0a5c-4c13-b4d6-4bf7836fc9f8')
        item_interface=_guid('43826d1e-e718-42ee-bc55-a1e261c37bfe')
        ole.CoCreateInstance(clsid,None,1,interface,c.byref(operation))
        # IFileOperation::SetOperationFlags. Explicitly request recycle/undo,
        # retain Windows' permanent-delete warning and suppress progress dialogs.
        flags=0x00080000 | 0x20000000 | 0x4000 | 0x0400 | 0x0010 | 0x0004
        _method(operation,5,c.c_uint)(operation,flags)
        for path in paths:
            item=ptr()
            shell.SHCreateItemFromParsingName(c.c_wchar_p(str(path)),None,item_interface,c.byref(item))
            try:
                _method(operation,18,ptr,ptr)(operation,item,None)  # DeleteItem
            finally:
                _method(item,2)(item)
        _method(operation,21)(operation)  # PerformOperations
        aborted=c.c_int()
        _method(operation,22,ptr)(operation,c.byref(aborted))
        if aborted.value:raise OSError('回收操作未全部完成')
    finally:
        if operation:_method(operation,2)(operation)
        c.WinDLL('ole32').CoUninitialize()


def project_busy_hint(root):
    """Best effort after a failed recycle. Open handles may be watchers."""
    if os.name!='nt':return ''
    import time
    from ctypes import wintypes as w
    kernel=c.WinDLL('kernel32')
    query=c.WinDLL('ntdll').NtQueryInformationFile
    create=kernel.CreateFileW
    create.restype=w.HANDLE
    create.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
    proc=kernel.OpenProcess
    proc.restype=w.HANDLE
    proc.argtypes=[w.DWORD,w.BOOL,w.DWORD]
    deadline=time.monotonic()+1.0
    hints=[]
    pending=[root]
    while pending and len(hints)<3:
        folder=pending.pop()
        for child in folder.iterdir():
            if time.monotonic()>deadline or len(hints)>=3:return ' / '.join(hints)
            attrs=child.lstat().st_file_attributes
            if attrs&0x400:continue
            if attrs&0x10:pending.append(child)
            handle=create(str(child),128,7,None,3,0x02200000,None)
            if handle==c.c_void_p(-1).value:continue
            try:
                ids=(c.c_size_t*128)()
                io=(c.c_size_t*2)()
                # FileProcessIdsUsingFileInformation
                if query(w.HANDLE(handle),c.byref(io),c.byref(ids),c.sizeof(ids),47)!=0:continue
                for pid in sorted(set(ids[1:1+ids[0]])-{os.getpid(),0,4}):
                    name='PID '+str(pid)
                    ph=proc(0x1000,False,pid)
                    if ph:
                        try:
                            buf=c.create_unicode_buffer(1024)
                            size=w.DWORD(len(buf))
                            if kernel.QueryFullProcessImageNameW(w.HANDLE(ph),0,buf,c.byref(size)):
                                name=os.path.basename(buf.value)+' ('+name+')'
                        finally:kernel.CloseHandle(w.HANDLE(ph))
                    hints.append(str(child.relative_to(root))+' ['+name+']')
                    if len(hints)>=3:break
            finally:kernel.CloseHandle(w.HANDLE(handle))
    return ' / '.join(hints)
