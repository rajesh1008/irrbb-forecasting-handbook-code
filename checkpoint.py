from pathlib import Path
import hashlib,json,sys,zipfile
root=Path(__file__).resolve().parent
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def files():
    return sorted(x for x in root.rglob('*') if x.is_file() and not any(y.startswith('.') or y=='__pycache__' for y in x.relative_to(root).parts) and x.name!='SHA256SUMS')
def verify():
    records=(root/'SHA256SUMS').read_text().splitlines()
    for line in records:
        digest,name=line.split('  ',1)
        if sha(root/name)!=digest:raise ValueError(name)
    print('Verified',len(records),'recorded files')
def seal():
    (root/'SHA256SUMS').write_text(''.join(sha(x)+'  '+x.relative_to(root).as_posix()+'\n' for x in files()))
    verify()
    dest=root.parent/'delivery';dest.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest/'IRRBB_Project.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in files()+[root/'SHA256SUMS']:
            z.write(p,'IRRBB/'+p.relative_to(root).as_posix())
    with zipfile.ZipFile(dest/'IRRBB_Project.zip') as z:
        assert z.testzip() is None
        print(len(z.namelist()),'archive entries')
if __name__=='__main__':{'verify':verify,'seal':seal}[sys.argv[1]]()
