"""Save a picture of one window by title (needs Pillow). Usage: python grab_window.py <title> <out.png>"""
import ctypes
from ctypes import wintypes
import sys

from PIL import Image

user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
user32.SetProcessDPIAware()
user32.FindWindowW.restype = wintypes.HWND
for fn in (user32.GetWindowDC, gdi32.CreateCompatibleDC, gdi32.CreateCompatibleBitmap, gdi32.SelectObject):
    fn.restype = ctypes.c_void_p
hwnd = int(sys.argv[1]) if sys.argv[1].isdigit() else user32.FindWindowW(None, sys.argv[1])
if not hwnd:
    sys.exit("window not found")
rect = wintypes.RECT()
user32.GetWindowRect(hwnd, ctypes.byref(rect))
w, h = rect.right - rect.left, rect.bottom - rect.top
src = ctypes.c_void_p(user32.GetWindowDC(hwnd))
mem = ctypes.c_void_p(gdi32.CreateCompatibleDC(src))
bmp = ctypes.c_void_p(gdi32.CreateCompatibleBitmap(src, w, h))
gdi32.SelectObject(mem, bmp)
user32.PrintWindow(hwnd, mem, 2)  # PW_RENDERFULLCONTENT, needed for WebView2


class Header(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("w", wintypes.LONG), ("h", wintypes.LONG), ("planes", wintypes.WORD),
                ("bits", wintypes.WORD), ("compression", wintypes.DWORD), ("image", wintypes.DWORD),
                ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


info = Header(ctypes.sizeof(Header), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
pixels = ctypes.create_string_buffer(w * h * 4)
gdi32.GetDIBits(mem, bmp, 0, h, pixels, ctypes.byref(info), 0)
Image.frombuffer("RGB", (w, h), pixels, "raw", "BGRX", 0, 1).save(sys.argv[2])
print(w, h)
