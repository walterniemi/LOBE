"""Windows single-processor-group affinity helper; no engine starts on import."""
import ctypes
from ctypes import wintypes
import subprocess
import sys


def kernel():
    if sys.platform != "win32":
        raise RuntimeError("Windows affinity required")
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.GetCurrentProcess.restype=wintypes.HANDLE
    k.GetProcessAffinityMask.argtypes=[wintypes.HANDLE,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    k.GetProcessAffinityMask.restype=wintypes.BOOL
    k.SetProcessAffinityMask.argtypes=[wintypes.HANDLE,ctypes.c_size_t]
    k.SetProcessAffinityMask.restype=wintypes.BOOL
    k.GetActiveProcessorGroupCount.restype=wintypes.WORD
    if k.GetActiveProcessorGroupCount()!=1:
        raise RuntimeError("multi-processor-group system needs a separate placement implementation")
    return k


def available_mask():
    k=kernel()
    p,s=ctypes.c_size_t(),ctypes.c_size_t()
    if not k.GetProcessAffinityMask(k.GetCurrentProcess(),ctypes.byref(p),ctypes.byref(s)):
        raise ctypes.WinError(ctypes.get_last_error())
    return p.value


def pin(mask):
    k=kernel()
    if not mask or mask & ~available_mask():
        raise ValueError("CPU mask outside allowed process CPUs")
    if not k.SetProcessAffinityMask(k.GetCurrentProcess(),mask):
        raise ctypes.WinError(ctypes.get_last_error())
    if available_mask()!=mask:
        raise RuntimeError("CPU affinity verification failed")


if __name__=="__main__":
    if len(sys.argv)<4 or sys.argv[2]!="--":
        raise SystemExit("affinity_exec.py MASK -- COMMAND ...")
    pin(int(sys.argv[1],0))
    raise SystemExit(subprocess.call(sys.argv[3:]))
