"""Render DOCX with installed Microsoft Word for layout verification."""
from pathlib import Path
import win32com.client

path = Path('artifacts/№13(Высокий).docx').resolve()
word = win32com.client.DispatchEx('Word.Application')
word.Visible = False
word.DisplayAlerts = 0
try:
    doc = word.Documents.Open(str(path))
    doc.Repaginate()
    doc.Save()
    doc.ExportAsFixedFormat(str(path.with_suffix('.pdf')), 17)
    print('Pages:', doc.ComputeStatistics(2))
    doc.Close(False)
finally:
    word.Quit()
