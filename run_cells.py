"""Exercise notebook source sequentially without a Jupyter server."""
import contextlib,json
from pathlib import Path
state={}
with open('evidence/notebook_run.txt','w',encoding='utf-8') as log,contextlib.redirect_stdout(log):
    for cell in json.loads(Path('Lab.ipynb').read_text())['cells']:
        if cell['cell_type']=='code':
            print(cell['id'])
            exec(compile(''.join(cell['source']),cell['id'],'exec'),state)
