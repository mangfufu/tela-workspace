"""Move validated local output files to the Windows Recycle Bin, without an unlink fallback."""
import ctypes as c
from uuid import UUID

def _guid(value):
    return c.create_string_buffer(UUID(value).bytes_le,16)

def _method(obj,index,*arguments):
    address=c.cast(obj,c.POINTER(c.POINTER(c.c_void_p)))[0][index]
    return c.WINFUNCTYPE(c.HRESULT,c.c_void_p,*arguments)(address)

def recycle_outputs(paths):
    if not paths:return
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
