"""Exact comparisons of historical statistical receipts."""
import hashlib, json

STATISTICAL_SECTIONS=('protocol','coverage','world_annual_gross_twh','granger_hac','longrun','forecasts','simulation')

def statistical_digest(obj):
    data=json.dumps({k:obj[k] for k in STATISTICAL_SECTIONS},sort_keys=True,separators=(',',':'),allow_nan=False)
    return hashlib.sha256(data.encode('utf-8')).hexdigest()

def compare_with_archive(result,archive):
    result=json.loads(json.dumps(result,allow_nan=False))
    archive=json.loads(json.dumps(archive,allow_nan=False))
    diffs=[]
    def compare(a,b,path):
        if isinstance(a,dict) and isinstance(b,dict):
            for k in sorted(a.keys() | b.keys()):
                if k not in a or k not in b: diffs.append(f'{path}.{k}')
                else: compare(a[k],b[k],f'{path}.{k}')
        elif isinstance(a,list) and isinstance(b,list):
            for i in range(max(len(a),len(b))):
                if i>=len(a) or i>=len(b): diffs.append(f'{path}[{i}]')
                else: compare(a[i],b[i],f'{path}[{i}]')
        elif type(a) is not type(b) or a!=b: diffs.append(path)
    for k in STATISTICAL_SECTIONS:
        if k not in result or k not in archive: diffs.append(k)
        else: compare(result[k],archive[k],k)
    for k in ('coin','ember','eiaapi'):
        path=f'sources.{k}.sha256'
        try: a=result['sources'][k]['sha256']; b=archive['sources'][k]['sha256']
        except (KeyError, TypeError): diffs.append(path); continue
        compare(a,b,path)
    return diffs
