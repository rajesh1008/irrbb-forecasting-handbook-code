"""Standalone local reader for the synthetic P9.1 cash-flow grid. No requests."""
from pathlib import Path
import csv,json
def build():
    with open('evidence/cube9.csv') as f: raw=list(csv.DictReader(f))
    with open('evidence/ledger9.csv') as f: ledger=list(csv.DictReader(f))
    assert len(raw)==18 and len(ledger)==72
    template=Path('fixtures/workbook9.html').read_text()
    payload=json.dumps([raw,ledger],separators=(',',':')).replace('<','\\u003c')
    out=template.replace('/*DATA*/',payload)
    Path('evidence/workbook9.html').write_text(out)
    return out
if __name__=='__main__':print('Local workbook characters',len(build()))
