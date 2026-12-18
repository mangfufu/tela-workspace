"""Run the native directory dialog in its own main thread, separate from the HTTP server."""
import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog

if __name__=='__main__':
    base=Path(sys.argv[1])
    window=tk.Tk()
    window.withdraw()
    window.attributes('-topmost',True)
    try:
        choose=filedialog.askdirectory
        opts=dict(mustexist=True)
        if sys.argv[3:]==['weight']:
            choose=filedialog.askopenfilename
            opts=dict(filetypes=[('Safetensors','*.safetensors')])
        chosen=choose(parent=window,title=sys.argv[2] if len(sys.argv)>2 else '选择视频输出目录',**opts,
            initialdir=str(base if base.is_dir() else Path.home()))
        if chosen:sys.stdout.buffer.write(str(Path(chosen)).encode('utf8'))
    finally:
        window.destroy()
