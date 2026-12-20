from tkinter import Tk,filedialog
import sys
root=Tk()
root.withdraw()
root.attributes('-topmost',True)
if sys.argv[1]=='file':p=filedialog.askopenfilename(parent=root,filetypes=[('CAD','*.step *.stp *.stl'),('Tables','*.csv *.tsv')])
else:p=filedialog.askdirectory(parent=root,mustexist=True)
print(p or '')
root.destroy()
