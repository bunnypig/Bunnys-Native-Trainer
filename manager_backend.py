#!/usr/bin/env python3
"""Bunny's Native Trainer 0.1.3 — verified-source build/restore backend."""
from __future__ import annotations
import argparse, hashlib, json, os, re, shlex, shutil, stat, subprocess, sys, tarfile, tempfile, time, tomllib
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET
from contextlib import contextmanager
import fcntl

BASE=Path(__file__).resolve().parent
VERSION='1.7.1'
PROJECT_VERSION='0.1.3'
SOURCE_URL='https://git.gtahub.st/Panzanella/linux-native/archive/v1.7.1.tar.gz'
SOURCE_FILE=BASE/'source'/f'linux-native-v{VERSION}.tar.gz'
MANIFEST=BASE/'source'/f'manifest-{VERSION}.json'
PATCH=BASE/'patches'/f'nativ64-{VERSION}.patch'
RUNNER=Path('nativ64/target/larp/release/nativ64-run')
MARKER=b'BUNNY NATIVE TRAINER 0.1: F10 or RB + D-pad Left'
GAME_SHA='e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993'
FEDORA_PACKAGES=['git','curl','tar','patch','coreutils','gcc','gcc-c++','binutils','pkgconf-pkg-config','vulkan-loader-devel','zlib-devel','ninja-build','cmake','glslang','clang','spirv-tools','glslc','sdl3-devel','libzstd-devel','liburing-devel']

def xdg(name, default):
    p=Path(os.environ.get(name,'') or default).expanduser()
    return p if p.is_absolute() else Path(default)

def config_dir(): return xdg('XDG_CONFIG_HOME',Path.home()/'.config')/'nativ64-launcher'
def cache_dir(): return xdg('XDG_CACHE_HOME',Path.home()/'.cache')/'bunnys-native-trainer'
def data_dir(): return xdg('XDG_DATA_HOME',Path.home()/'.local/share')/'bunnys-native-trainer'

def digest(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def log(text): print(text, flush=True)

def run(cmd, cwd=None, env=None):
    log('$ '+shlex.join(map(str,cmd)))
    subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,check=True)

def atomic_bytes(dest, data, mode=None):
    dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.is_symlink(): raise RuntimeError(f'Refusing to overwrite symlink: {dest}')
    mode=mode if mode is not None else (stat.S_IMODE(dest.stat().st_mode) if dest.exists() else 0o600)
    fd,tmp=tempfile.mkstemp(prefix='.'+dest.name+'.',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(data);f.flush();os.fsync(f.fileno())
        os.chmod(tmp,mode);os.replace(tmp,dest)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def atomic_copy(src,dest,mode=None):
    src,dest=Path(src),Path(dest)
    if dest.is_symlink(): raise RuntimeError(f'Refusing to overwrite symlink: {dest}')
    dest.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.'+dest.name+'.',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f,src.open('rb') as inp:
            shutil.copyfileobj(inp,f);f.flush();os.fsync(f.fileno())
        os.chmod(tmp,mode if mode is not None else stat.S_IMODE(src.stat().st_mode));os.replace(tmp,dest)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def read_settings(path):
    if not path.exists():return {}
    if not path.is_file() or path.is_symlink():raise RuntimeError(f'Unexpected settings path: {path}')
    data=json.loads(path.read_text())
    if not isinstance(data,dict):raise RuntimeError('Launcher settings.json is not a JSON object.')
    return data

def current_game():
    try:return tomllib.loads((config_dir()/'config.toml').read_text()).get('game_dir','')
    except (OSError,ValueError):return ''

def validate_install(folder):
    folder=Path(folder).expanduser().resolve(strict=True)
    if not (folder/'run.sh').is_file() or not (folder/'VERSION').is_file():
        raise RuntimeError('Select the extracted nativ64 release folder containing run.sh and VERSION (not an AppImage).')
    if (folder/'VERSION').read_text().strip()!=VERSION:raise RuntimeError(f'This package supports nativ64 {VERSION} only. Update the regular binary release first.')
    target=folder/RUNNER
    if target.is_symlink() or not target.is_file() or target.resolve()!=target:raise RuntimeError(f'Expected a regular extracted runner, not a symlink: {target}')
    with target.open('rb') as f:
        if f.read(4)!=b'\x7fELF':raise RuntimeError('The selected runner is not an ELF binary. Use an extracted tarball, not an AppImage or wrapper.')
    return folder,target

def validate_game(folder, check_hash=True):
    if not str(folder).strip():raise RuntimeError('Select the game directory.')
    folder=Path(folder).expanduser().resolve(strict=True)
    cfg=next((x for x in folder.iterdir() if x.name.lower()=='microsoftgame.config'),None)
    if cfg is None or not cfg.is_file():raise RuntimeError('Select the game directory containing MicrosoftGame.config.')
    executable=ET.parse(cfg).getroot().find('.//{*}Executable')
    name=executable.get('Name','') if executable is not None else ''
    if not name or Path(name).name!=name or '\\' in name:raise RuntimeError('Unsupported executable path in MicrosoftGame.config.')
    path=folder/name
    if not path.is_file():raise RuntimeError(f'Missing executable: {path}')
    if check_hash:
        log('Checking the game executable against the reviewed 1.0.2.1 SHA-256 (read-only)…')
        if digest(path)!=GAME_SHA:raise RuntimeError('The game executable does not match the reviewed 1.0.2.1 build. The built-in cheats and the added functions would be unavailable. No game files have been modified.')
    return folder

def ensure_closed(folder=None):
    # Don't kill processes. Refuse when either the launcher or any old/new runner is active.
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            if p.stat().st_uid!=os.getuid():continue
            comm=(p/'comm').read_text().strip();cmd=(p/'cmdline').read_bytes().split(b'\0')
            args=[os.fsdecode(x) for x in cmd if x]
            running=comm.startswith(('nativ64-run','nativ64-vise')) or any(Path(x).name in ('nativ64-launcher','nativ64-run') or Path(x).name.startswith('nativ64-vise-stage') for x in args[:3])
            if running:raise RuntimeError(f'Close nativ64 and the game before installing/restoring (PID {p.name}).')
        except (FileNotFoundError,PermissionError,ProcessLookupError):continue

@contextmanager
def exclusive():
    d=cache_dir();d.mkdir(parents=True,exist_ok=True)
    with (d/'manager.lock').open('a') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('Another trainer manager operation is running.')
        yield

def extract_verified(archive,dest):
    """Only expected regular files from the exact reviewed archive; no symlinks or traversal."""
    expected=json.loads(MANIFEST.read_text());seen=set(); root=None; total=0
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False)
    with tarfile.open(archive,'r:gz') as t:
        for member in t:
            parts=PurePosixPath(member.name).parts
            if not parts or PurePosixPath(member.name).is_absolute() or any(x in ('.','..') for x in parts):raise RuntimeError('Unsafe archive path.')
            if root is None:root=parts[0]
            if parts[0]!=root:raise RuntimeError('Archive must contain one root folder.')
            if member.isdir():continue
            if not member.isfile() or len(parts)<2:raise RuntimeError(f'Unsupported archive entry: {member.name}')
            rel='/'.join(parts[1:]);total+=member.size
            if rel not in expected or rel in seen or member.size>128*1024*1024 or total>256*1024*1024:raise RuntimeError(f'Unexpected archive file: {rel}')
            stream=t.extractfile(member); data=stream.read() if stream else b''
            if hashlib.sha256(data).hexdigest()!=expected[rel]:raise RuntimeError(f'Source integrity mismatch: {rel}')
            p=dest/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);p.chmod(0o755 if member.mode&0o111 else 0o644);seen.add(rel)
    if seen!=expected.keys():raise RuntimeError(f'Incomplete source archive: {len(expected.keys()-seen)} files missing.')
    if (dest/'VERSION').read_text().strip()!=VERSION:raise RuntimeError('Incorrect source version.')
    log(f'Verified {len(seen)} exact source files.')

def prepare_source(work, archive=None, online=True):
    choices=[]
    if archive:choices=[Path(archive).expanduser()]
    else:
        if online:
            downloaded=work/'download.tar.gz'
            try:
                log(f'Downloading upstream nativ64 {VERSION} source…')
                run(['curl','--fail','--location','--proto','=https','--connect-timeout','15','--max-time','120','--retry','1','--output',downloaded,SOURCE_URL])
                choices.append(downloaded)
            except (OSError,subprocess.CalledProcessError) as e:log(f'Online source unavailable: {e}. Trying verified bundled source.')
        choices.append(SOURCE_FILE)
    src=work/'src'
    for item in choices:
        try:
            log(f'Checking source archive: {item}')
            extract_verified(item,src);break
        except (OSError,RuntimeError,tarfile.TarError) as e:
            if src.exists():shutil.rmtree(src)
            if item==choices[-1]:raise
            log(f'Archive rejected: {e}. Trying the next source.')
    with PATCH.open('rb') as f:subprocess.run(['patch','--batch','--forward','--fuzz=0','--dry-run','-p1'],cwd=src,stdin=f,check=True)
    with PATCH.open('rb') as f:subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1'],cwd=src,stdin=f,check=True)
    return src

def configure_plan(game, enable, remove_old):
    cfg=config_dir(); paths={}
    game_file=cfg/'config.toml'; settings_file=cfg/'settings.json'
    if game_file.is_symlink() or settings_file.is_symlink():raise RuntimeError('Refusing to edit symlinked launcher settings.')
    old=game_file.read_text() if game_file.exists() else ''
    parsed=tomllib.loads(old)
    # Preserve the rest of the TOML literally; only replace a simple top-level game_dir.
    new_line='game_dir = '+json.dumps(str(game),ensure_ascii=False)+'\n'
    if 'game_dir' in parsed:
        pattern=r'(?m)^\s*game_dir\s*=.*$'
        new,count=re.subn(pattern,lambda _:new_line.rstrip('\n'),old,count=1)
        if count!=1:raise RuntimeError('Could not safely edit existing game_dir. Select it in the official launcher first.')
    else:new=new_line+old
    if tomllib.loads(new)!={**parsed,'game_dir':str(game)}:raise RuntimeError('Unsafe launcher TOML edit refused.')
    paths[game_file]=new.encode()
    s=read_settings(settings_file)
    vals=s.get('values',{})
    if not isinstance(vals,dict):raise RuntimeError('Invalid launcher values.')
    # Carry pending in-game changes forward using the reviewed launcher's own allowed switches.
    ig=cfg/'ingame.conf'
    if ig.is_file() and (not settings_file.exists() or ig.stat().st_mtime>settings_file.stat().st_mtime):
        with tarfile.open(SOURCE_FILE, 'r:gz') as archive:
            member=next(m for m in archive if m.name.endswith('/nativ64/launcher/nativ64_launcher/switches.toml'))
            table=tomllib.loads(archive.extractfile(member).read().decode())
        allowed={}
        for page in table.get('ingame_page',[]):
            for sw in table.get('switch',[]):
                k=sw.get('var')
                if k and (k in page.get('rows',[]) or sw.get('section') in page.get('sections',[])):
                    allowed[k]=sw
        for line in ig.read_text().splitlines():
            k,sep,v=line.partition('=');k=k.strip();v=v.strip()
            sw=allowed.get(k)
            if sep and sw and (sw.get('free') or any(v==c['value'] or v in c.get('aliases',[]) for c in sw['choices'])):vals[k]=v
    if enable:vals['NATIV64_CHEATS']='1'
    s['values']=vals
    extra=s.get('extra','')
    if not isinstance(extra,str):raise RuntimeError('Invalid Extra variables in launcher settings.')
    words=shlex.split(extra); kept=[];i=0
    while i<len(words):
        w=words[i];i+=1
        if w=='-u' and i<len(words):
            key=words[i];i+=1
            if key=='NATIV64_RUN':
                if not remove_old:raise RuntimeError('Extra variables unsets NATIV64_RUN. Enable remove override or clear it in the launcher.')
                log('Removing old runner override (-u NATIV64_RUN).');continue
            if key=='NATIV64_CHEATS' and enable:continue
            kept.extend([w,key]);continue
        k,sep,v=w.partition('=')
        if sep and k=='NATIV64_RUN':
            if not remove_old:raise RuntimeError('An Extra variables NATIV64_RUN override would bypass the installed runner. Enable the remove override option or clear it in the launcher.')
            log('Removing previous NATIV64_RUN override. Original settings will be backed up.');continue
        if sep and k=='NATIV64_CHEATS' and enable:continue
        if sep and k=='LD_PRELOAD' and remove_old:
            libs=[x for x in re.split(r'[:\s]+',v) if x]; filtered=[x for x in libs if not Path(x).name.startswith('libvise_core')]
            if filtered!=libs:
                log('Removing old VISE library preload; leaving other preloads intact.')
                if filtered:kept.append('LD_PRELOAD='+':'.join(filtered))
                continue
        if sep and k.startswith('VISE_LINUX_') and remove_old:continue
        kept.append(w)
    if kept!=words:s['extra']=shlex.join(kept)
    if enable or kept!=words:s.pop('profile',None)
    paths[settings_file]=(json.dumps(s,indent=2,ensure_ascii=False)+'\n').encode()
    return paths

def marker_in(path):
    # Streaming search, including chunk boundaries.
    tail=b''
    with Path(path).open('rb') as f:
        while chunk:=f.read(1024*1024):
            buf=tail+chunk
            if MARKER in buf:return True
            tail=buf[-len(MARKER):]
    return False

def install_runner(folder,target,built,game,enable=True,remove_old=True,smoke=True):
    ensure_closed(folder)
    with built.open('rb') as f:
        if f.read(4)!=b'\x7fELF':raise RuntimeError('Built runner is not ELF.')
    if not marker_in(built):raise RuntimeError('Compiled runner is missing the Bunny Trainer marker; refusing to install.')
    if smoke:
        env=os.environ.copy();env.pop('LD_PRELOAD',None);env.pop('WAYLAND_DISPLAY',None);env.pop('DISPLAY',None)
        env['LD_LIBRARY_PATH']=str(folder/'lib/deps')+(':'+env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
        r=subprocess.run([str(built)],env=env,capture_output=True,timeout=30)
        if r.returncode!=64 or b'usage:' not in (r.stdout+r.stderr):raise RuntimeError(f'No-game runner startup check failed: exit {r.returncode}\n'+(r.stdout+r.stderr).decode(errors='replace')[-4000:])
        log('Built runner passed the no-game startup check.')
    planned=configure_plan(game,enable,remove_old)
    backup=target.with_name(target.name+'.bunny-original-'+VERSION);state=target.with_name('bunny-native-install-'+VERSION+'.json')
    before=digest(target);new=digest(built)
    if backup.exists():
        if backup.is_symlink() or marker_in(backup):raise RuntimeError('Invalid original runner backup.')
        if state.exists():
            prior=read_settings(state)
            if digest(backup)!=prior.get('original_sha256') or before not in (prior.get('installed_sha256'),prior.get('original_sha256')):raise RuntimeError('Runner or backup changed outside the manager; refusing to overwrite.')
        elif digest(backup)!=before:raise RuntimeError('Existing backup does not match the current runner; refusing overwrite.')
    else:
        if marker_in(target):raise RuntimeError('Current runner is already modified but its original backup is missing. Restore the official binary first.')
        atomic_copy(target,backup)
    original=digest(backup)
    history_root=data_dir()/'backups';history_root.mkdir(parents=True,exist_ok=True)
    history=Path(tempfile.mkdtemp(prefix=time.strftime('%Y%m%d-%H%M%S-'),dir=history_root))
    previous={p:(p.read_bytes() if p.exists() else None) for p in planned}
    for p,old in previous.items():
        if old is not None:atomic_bytes(history/p.name,old)
    log(f'Original runner backup: {backup}\nSettings backup: {history}')
    oldstate=state.read_bytes() if state.exists() else None
    transaction=history/'runner-before-install';atomic_copy(target,transaction)
    changed=[]
    try:
        atomic_copy(built,target,0o755)
        for p,data in planned.items():
            atomic_bytes(p,data);changed.append(p)
        atomic_bytes(state,(json.dumps({'version':VERSION,'project_version':PROJECT_VERSION,'original_sha256':original,'installed_sha256':new},indent=2)+'\n').encode())
    except BaseException:
        atomic_copy(transaction,target)
        for p in reversed(changed):
            if previous[p] is None:p.unlink(missing_ok=True)
            else:atomic_bytes(p,previous[p])
        if oldstate is not None:atomic_bytes(state,oldstate)
        else:state.unlink(missing_ok=True)
        raise
    transaction.unlink(missing_ok=True)
    log('Installed. Use the normal nativ64 launcher. RB + D-pad Left opens Bunny Trainer; F10 also works.')

def restore(folder):
    folder,target=validate_install(folder);ensure_closed(folder)
    backup=target.with_name(target.name+'.bunny-original-'+VERSION);state=target.with_name('bunny-native-install-'+VERSION+'.json')
    if not backup.is_file() or backup.is_symlink() or not state.is_file():raise RuntimeError('No verified original runner backup exists for this release.')
    info=read_settings(state)
    if digest(backup)!=info.get('original_sha256'):raise RuntimeError('Original runner backup checksum mismatch.')
    current=digest(target)
    if current==info.get('original_sha256'):log('Original runner is already installed.');return
    if current!=info.get('installed_sha256'):raise RuntimeError('Current runner changed outside the manager. Refusing to overwrite it.')
    atomic_copy(backup,target);log('Original runner restored. Launcher and game settings kept. Previous config backups remain available.')

def build_install(args):
    folder,target=validate_install(args.install_dir);ensure_closed(folder)
    game=validate_game(args.game_dir)
    configure_plan(game,args.enable_cheats,args.remove_override) # validate before spending time compiling
    cache=cache_dir();cache.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix=f'build-{VERSION}-',dir=cache));log(f'Build workspace: {work}')
    src=prepare_source(work,args.archive,args.online)
    run(['bash','build.sh','check'],cwd=src)
    if args.check_only:log('Source and patch checks passed. No installation changed.');shutil.rmtree(work);return
    env=os.environ.copy();env.pop('LD_PRELOAD',None);env['JOBS']=str(max(1,args.jobs));env['CARGO_TARGET_DIR']=str(cache/'cargo-target')
    run(['bash','build.sh'],cwd=src,env=env)
    built=src/'build/stage'/RUNNER
    if not built.is_file():raise RuntimeError(f'Expected compiled runner not found: {built}')
    install_runner(folder,target,built,game,args.enable_cheats,args.remove_override)
    log('Build complete. Removing temporary source/build workspace (Cargo cache retained).')
    shutil.rmtree(work)

def dependency_install():
    info=Path('/etc/os-release').read_text();
    if not re.search(r'(?m)^ID="?fedora"?$',info):raise RuntimeError('Automatic package installation is currently Fedora-only.')
    packages=list(FEDORA_PACKAGES)
    if not shutil.which('rustup') and not (shutil.which('cargo') and shutil.which('rustc')):packages.append('rustup')
    run(['pkexec','dnf','install','-y',*packages])

def main():
    p=argparse.ArgumentParser(description="Bunny's Native Trainer Manager backend")
    p.add_argument('action',choices=['install','restore','dependencies','check','source-check'])
    p.add_argument('--install-dir',default=str(Path.home()/'Games/Linux-Native'))
    p.add_argument('--game-dir',default=current_game());p.add_argument('--archive');p.add_argument('--jobs',type=int,default=min(6,os.cpu_count() or 2))
    p.add_argument('--offline',dest='online',action='store_false');p.add_argument('--keep-override',dest='remove_override',action='store_false');p.add_argument('--no-enable-cheats',dest='enable_cheats',action='store_false')
    a=p.parse_args();a.check_only=a.action=='check'
    try:
        if os.getuid()==0:raise RuntimeError('Run the manager as your normal user, not root.')
        with exclusive():
            if a.action=='dependencies':dependency_install()
            elif a.action=='restore':restore(a.install_dir)
            elif a.action=='source-check':
                with tempfile.TemporaryDirectory(prefix='bunny-source-check-',dir=cache_dir()) as d:prepare_source(Path(d),a.archive,a.online)
                log('Exact source and patch verified.')
            else:build_install(a)
        return 0
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError,tarfile.TarError,ET.ParseError) as e:log(f'ERROR: {e}\nThe manager did not intentionally replace a working runner on a failed build. See the log above.');return 1
if __name__=='__main__':raise SystemExit(main())
