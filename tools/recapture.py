"""Reopen saved, unmodified command transcripts for readable screen captures."""
import ctypes
import tkinter as tk
from pathlib import Path
from PIL import ImageGrab

ctypes.windll.user32.SetProcessDPIAware()
for path in sorted(Path('artifacts/screenshots').glob('*.txt')):
    text = path.read_text(encoding='utf-8').replace('\r', '')
    root = tk.Tk()
    root.attributes('-topmost', True)
    root.title('Sasha · Laboratory 5 · Saved terminal transcript ' + path.stem)
    width = min(1500, max(800, max(map(len, text.splitlines())) * 11 + 26))
    # Text is wrapped based on the actual monospace width.
    import math
    lines = sum(max(1, math.ceil(len(line) / ((width - 26) // 11))) for line in text.splitlines())
    height = min(970, lines * 24 + 24)
    root.geometry(f'{width}x{height}+30+30')
    widget = tk.Text(root, bg='#102033', fg='#f1f5f9', font=('Consolas', 14),
                     wrap='word', borderwidth=0, padx=10, pady=8)
    widget.pack(fill='both', expand=True)
    widget.insert('1.0', text)
    root.lift()
    root.update()

    def save():
        x, y = root.winfo_rootx(), root.winfo_rooty()
        ImageGrab.grab((x, y, x + width, y + height)).save(path.with_suffix('.png'))
        root.destroy()

    root.after(1200, save)
    root.mainloop()
print('Captured original terminal transcripts without changing their contents.')
