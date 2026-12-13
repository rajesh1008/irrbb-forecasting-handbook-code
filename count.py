"""Count only ordinary narrative paragraphs. No dependencies. Markdown subset for this manuscript."""
import re,json,hashlib
from pathlib import Path
def eligible(text):
    # Remove all marked speech, then exclude complete interrogative sentences.
    text=re.sub(r'“[^”]*”|"[^"]*"','',text)
    return ' '.join(s for s in re.split(r'(?<=[.?!])\s+',text) if '?' not in s)

def count():
    seen=set()
    counts={'chapter_'+str(i):0 for i in range(1,31)}
    sections={};duplicates=[]
    for path in sorted(Path('book').glob('ch[0-9][0-9].md')):
        key='chapter_'+str(int(path.stem[-2:]))
        sec=key
        raw=re.sub(r'(?ms)^```.*?^```\s*$','',path.read_text(encoding='utf-8'))
        for block in re.split(r'\n\s*\n',raw.strip()):
            block=block.strip()
            if block.startswith('## '):sec=block.split()[1]
            if not block or block.startswith(('#','|','!','>','- ','* ','<','$$',':::')):continue
            clean=re.sub(r'`[^`]+`|\[S\d+[^\]]*\]','',block)
            clean=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',clean)
            # A clock reading is one token, including a seconds field if present.
            clean=re.sub(r'(?<=\d):(?=\d)', '.', clean)
            # A numeric fraction such as 20/21 is a single expression.
            clean=re.sub(r'(?<=\d)/(?=\d)', '.', clean)
            tokens=re.findall(r"[^\W_]+(?:[’'\-.,][^\W_]+)*",eligible(clean).lower())
            uid=hashlib.sha256(' '.join(tokens).encode()).hexdigest()
            if uid in seen:duplicates.append([sec,block[:50]]);continue
            seen.add(uid);counts[key]+=len(tokens);sections[sec]=sections.get(sec,0)+len(tokens)
    counts.update(total=sum(counts.values()),sections=sections,duplicate_paragraphs=duplicates)
    Path('evidence/counts.json').write_text(json.dumps(counts,indent=2))
    print(counts['total'],sections,duplicates)
if __name__=='__main__':count()
