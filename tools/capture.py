"""Run a real command and capture its terminal output in a cropped window."""
import os
import subprocess
import sys
import tkinter as tk
import ctypes
from pathlib import Path

from PIL import ImageGrab

ctypes.windll.user32.SetProcessDPIAware()
number, title, command = sys.argv[1:4]
env = dict(os.environ, PYTHONIOENCODING='utf-8', TERM='dumb', NO_COLOR='1')
result = subprocess.run(command, shell=True, capture_output=True, env=env)
output = (result.stdout + result.stderr).decode('utf-8', errors='replace').replace('\r', '').strip()
text = f'$ {command}\n{output}\n[exit {result.returncode}]'
folder = Path('artifacts/screenshots')
folder.mkdir(parents=True, exist_ok=True)
(folder / f'{number}.txt').write_text(text, encoding='utf-8')
root = tk.Tk()
root.attributes('-topmost', True)
root.lift()
root.title(title)
root.configure(bg='#102033')
width = min(1450, max(850, max(map(len, text.splitlines())) * 12 + 30))
height = min(940, 50 + len(text.splitlines()) * 27)
root.geometry(f'{width}x{height}+20+20')
label = tk.Label(root, text=title, bg='#203951', fg='#8ce3d0',
                 font=('Consolas', 14), anchor='w', padx=10)
label.pack(fill='x')
widget = tk.Text(root, bg='#102033', fg='#f1f5f9', font=('Consolas', 14),
                 wrap='word', borderwidth=0, padx=10, pady=5)
widget.pack(fill='both', expand=True)
widget.insert('1.0', text)
root.update()


def save():
    x, y = root.winfo_rootx(), root.winfo_rooty()
    ImageGrab.grab((x, y, x + width, y + height)).save(folder / f'{number}.png')
    root.destroy()


root.after(1500, save)
root.mainloop()
print(text)
