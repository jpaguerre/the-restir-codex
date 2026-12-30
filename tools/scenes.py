# Downloads the scenes from their authors and applies the repairs described in the article. usage: python tools/scenes.py [names]
import io,os,pathlib,shutil,subprocess,sys,urllib.request,zipfile
R=pathlib.Path(__file__).resolve().parents[1]; os.chdir(R); S=R/'scenes'
B='bathroom bathroom2 bedroom classroom coffee dining-room glass-of-water kitchen lamp living-room staircase staircase2 veach-ajar'.split()
def get(url,dst,probe):
    if probe.exists(): print(probe.parent.name,'present'); return
    z=S/'zips'/url.rsplit('/',1)[1]; z.parent.mkdir(parents=True,exist_ok=True)
    if not z.exists():
        t=z.with_suffix('.part')
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})) as r,open(t,'wb') as f: shutil.copyfileobj(r,f)
        t.rename(z)
    dst.mkdir(parents=True,exist_ok=True); zipfile.ZipFile(z).extractall(dst); print(z.name,'extracted')
A=sys.argv[1:] or B+['bistro']
for s in A:
    if s=='bistro': get('https://github.com/TU-Clausthal-Rendering/ReSTIR-FG/releases/download/1.11/Bistro_ReSTIRFG.zip',S/'bistro_fg',S/'bistro_fg/BistroInterior_Wine_EmissiveLight.pyscene')
    else: get(f'https://benedikt-bitterli.me/resources/pbrt-v4/{s}.zip',S/'bitterli',S/'bitterli'/s/'scene-v4.pbrt')
for t in ('fixply.py','fixscenes.py'): subprocess.check_call([sys.executable,'tools/'+t])
