# Prepares the submodules: copies the plugin ReservoirExt, applies the patches, and installs NumPy for the Python 3.10 of Falcor.
# Repeated execution is harmless. usage: python tools/setup.py
import pathlib,shutil,subprocess,sys
R=pathlib.Path(__file__).resolve().parents[1]
def git(d,*a): return subprocess.run(['git','-C',str(d),*a],capture_output=True,text=True)
missing={d.name for d in (R/'methods').iterdir() if not (d/'CMakeLists.txt').exists()}
if missing: print('Not checked out, skipped:',', '.join(sorted(missing)),'\n  all programs: git submodule update --init --recursive')
if 'Reservoir-Splatting' not in missing:
    shutil.copytree(R/'plugins/ReservoirExt',R/'methods/Reservoir-Splatting/Source/RenderPasses/ReservoirExt',dirs_exist_ok=True); print('plugin copied')
for p in sorted((R/'patches').glob('*.patch')):
    if p.stem in missing: continue
    d=R/'methods'/p.stem; o=('apply','--ignore-whitespace')
    if git(d,*o,'--reverse','--check',str(p)).returncode==0: print(p.stem,'already patched'); continue
    r=git(d,*o,str(p)); print(p.stem,'patched' if r.returncode==0 else 'FAILED: '+r.stderr)
    if r.returncode: sys.exit(1)
if not (R/'tools/py310/numpy').exists():
    subprocess.check_call([sys.executable,'-m','pip','install','--target',str(R/'tools/py310'),'--python-version','3.10','--platform','win_amd64','--only-binary=:all:','--no-deps','numpy==1.26.4'])
print('setup complete')
