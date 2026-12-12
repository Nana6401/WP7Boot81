"""Read-only process existence check; never send a Windows process signal."""
import os,ctypes
def process_alive(pid):
 if type(pid) is not int or pid<=0:return False
 if os.name!='nt':
  try:os.kill(pid,0);return True
  except ProcessLookupError:return False
  except PermissionError:return None
 k=ctypes.WinDLL('kernel32',use_last_error=True)
 k.OpenProcess.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32];k.OpenProcess.restype=ctypes.c_void_p
 k.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)];k.GetExitCodeProcess.restype=ctypes.c_int
 k.CloseHandle.argtypes=[ctypes.c_void_p];k.CloseHandle.restype=ctypes.c_int
 handle=k.OpenProcess(0x1000,False,pid)
 if not handle:return False if ctypes.get_last_error()==87 else None
 try:
  code=ctypes.c_uint32()
  return code.value==259 if k.GetExitCodeProcess(handle,ctypes.byref(code)) else None
 finally:k.CloseHandle(handle)
