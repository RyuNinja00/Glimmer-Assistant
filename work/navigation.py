import hashlib,re
from pathlib import Path
def outline(path):
    data=Path(path).read_bytes()
    lines=data.decode('utf-8-sig').splitlines()
    labels=[]
    for n,line in enumerate(lines,1):
        for m in re.finditer(r'^\s*(?:async\s+)?function\s+([a-zA-Z_$][\w$]*)\s*\(|^\s*(<script>|<style>|@media)',line):
            labels.append(f'{n} {m[1] or m[2]}')
    return ('## Source map for index.html\nInitial SHA-256 '+hashlib.sha256(data).hexdigest()[:12]+
            '. Use targeted reads by line range where useful. Line numbers drift after edits. Search by symbol to relocate.\n'+
            ' | '.join(labels[:90])+'\n')
def supplement(app,name):
    add=[]
    if 'map' in name:add.append(outline(app/'index.html'))
    if 'memo' in name:add.append(Path(__file__).with_name('project_notes.md').read_text(encoding='utf8'))
    if add:
        with (app/'AGENTS.md').open('a',encoding='utf8') as f:f.write('\n\n'+'\n'.join(add)+'\n')
