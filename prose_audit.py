"""Flag candidate repeated 15-word narrative spans for human inspection."""
import re, json
from pathlib import Path
from count import eligible
seen={}; matches=[]
for f in sorted(Path('book').glob('ch[0-9][0-9].md')):
    body=re.sub(r'(?ms)^```.*?^```\s*$','',f.read_text())
    for j,block in enumerate(re.split(r'\n\s*\n',body),1):
        if block.startswith('## '): section=block.split()[1]
        if block.startswith(('#','!','|','>','- ','<',':::')): continue
        words=re.findall(r"[^\W_]+",eligible(block).lower())
        for n in range(len(words)-14):
            span=' '.join(words[n:n+15]);where=[section,j]
            if span in seen and seen[span]!=where:matches.append([seen[span],where,span])
            seen[span]=where
Path('evidence/overlap.json').write_text(json.dumps(dict(span_length=15,unique_spans=len(seen),candidates=matches),indent=2))
print('Repeated 15-word spans across paragraphs:',len(matches))
