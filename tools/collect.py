# Computes all metrics once per finished (scene, method) pair -> results/<out>/metrics.json (resumable). usage: collect.py out
import sys,json; sys.path.insert(0,'tools'); import metrics,run
from concurrent.futures import ProcessPoolExecutor
def one(a):
    try: return a,metrics.measure(*a[:2],run.R/'results'/a[2]/a[0])
    except Exception as e: return a,{'error':repr(e)}
if __name__=='__main__':
    o=sys.argv[1]; d=run.R/'results'/o; f=d/'metrics.json'; J=json.loads(f.read_text()) if f.exists() else {}
    todo=[(p.name,q.name[:-len('_long.B.output.0.exr')],o) for p in sorted(d.iterdir()) if p.is_dir() for q in sorted(p.glob('*_long.B.output.0.exr'))]
    todo=[t for t in todo if 'ratio' not in J.get(t[0],{}).get(t[1],{}) or not J[t[0]][t[1]].get('move',0)>0]
    with ProcessPoolExecutor(2) as e:
        for a,m in e.map(one,todo): J.setdefault(a[0],{})[a[1]]=m
    for s in J:
        for me in J[s]:
            if 'ms' in J[s][me]: J[s][me]['ms'],J[s][me]['vb']=metrics.gpu(d/s,me)
    f.write_text(json.dumps(J,indent=1)); print(len(todo),'new')
    for s in J:
        print(s)
        for me,m in J[s].items(): print(f'  {me:7s}',m.get('error') or ' '.join(f'{k}={v:.4g}' for k,v in m.items()))
