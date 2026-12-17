#!/usr/bin/env python3
"""Bunny's Native Trainer 0.1.4 — verified-source build/restore backend."""
from __future__ import annotations
import argparse, hashlib, json, os, re, shlex, shutil, stat, subprocess, sys, tarfile, tempfile, time, tomllib
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET
from contextlib import contextmanager
import fcntl

BASE=Path(__file__).resolve().parent
LEGACY='1.7.1'
VERSION='1.7.5'
BUNDLED=(LEGACY, VERSION)
PROJECT_VERSION='0.1.4'
UPSTREAM='https://git.gtahub.st/Panzanella/linux-native'
API='https://git.gtahub.st/api/v1/repos/Panzanella/linux-native'
SWITCHES=Path('nativ64/launcher/nativ64_launcher/switches.toml')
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
    installed_version(folder)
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

def check_version(value):
    # A release is used in URLs, cache paths and backup names. Never take
    # a path, branch name, prerelease or arbitrary URL from VERSION.
    if not isinstance(value, str) or not re.fullmatch(r'(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}', value):
        raise RuntimeError('Expected a stable nativ64 VERSION such as 1.7.5.')
    if value != LEGACY and tuple(map(int, value.split('.'))) < (1, 7, 5):
        raise RuntimeError('Use nativ64 1.7.1 or a stable release from 1.7.5 onward.')
    return value

def installed_version(folder):
    version_file = Path(folder).expanduser()/'VERSION'
    if not version_file.is_file() or version_file.is_symlink() or version_file.stat().st_size > 64:
        raise RuntimeError('Select the extracted nativ64 folder containing a regular VERSION file.')
    return check_version(version_file.read_text(encoding='ascii').strip())

def get_official(url, dest, limit):
    # Only the upstream HTTPS host. Ignore user curl configuration and
    # explicitly reject redirects (curl --fail alone accepts 3xx).
    result = subprocess.run([
        'curl', '--disable', '--proto', '=https', '--fail', '--silent', '--show-error',
        '--max-filesize', str(limit), '--connect-timeout', '15', '--max-time', '120',
        '--retry', '1', '--output', str(dest), '--write-out', '%{http_code}', url,
    ], check=True, stdout=subprocess.PIPE)
    if result.stdout != b'200' or dest.stat().st_size > limit:
        raise RuntimeError('Upstream returned an unexpected response. Check the release tag.')

def api_json(work, route):
    path = work/'metadata.json'
    get_official(API + route, path, 4*1024*1024)
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict):
        raise RuntimeError('Invalid upstream release metadata.')
    return data

def upstream_index(work, version):
    """Resolve the exact upstream tag, then list the blobs at that commit."""
    tag = 'v' + check_version(version)
    info = api_json(work, '/tags/' + tag)
    commit = info.get('commit')
    sha = commit.get('sha') if isinstance(commit, dict) else None
    if info.get('name') != tag or not isinstance(sha, str) or not re.fullmatch('[a-f0-9]{40}', sha):
        raise RuntimeError(f'Could not verify the official {tag} tag.')
    log(f'Official {tag} commit {sha}')
    files, count, total = {}, 0, None
    # This server sets truncated=true even on its last page. Use total_count.
    for page in range(1, 33):
        data = api_json(work, f'/git/trees/{sha}?recursive=true&per_page=1000&page={page}')
        entries = data.get('tree')
        if total is None:
            total = data.get('total_count')
        if (data.get('sha') != sha or data.get('page') != page or data.get('total_count') != total
                or not isinstance(total, int) or not 1 <= total <= 32000
                or not isinstance(entries, list) or not entries):
            raise RuntimeError(f'Incomplete source listing for {tag}.')
        count += len(entries)
        for entry in entries:
            if not isinstance(entry, dict):
                raise RuntimeError('Invalid source entry.')
            if entry.get('type') == 'tree':
                continue
            name, blob, mode = entry.get('path'), entry.get('sha'), entry.get('mode')
            if (not isinstance(name, str) or not name or name in files or entry.get('type') != 'blob'
                    or mode not in ('100644', '100755') or not isinstance(blob, str)
                    or not re.fullmatch('[a-f0-9]{40}', blob)):
                raise RuntimeError(f'Unsupported source entry in {tag}.')
            files[name] = [blob, mode]
        if count >= total:
            break
    if count != total or 'VERSION' not in files:
        raise RuntimeError(f'Incomplete source listing for {tag}.')
    return {'version': version, 'commit': sha, 'files': files}

def extract_verified(archive, dest, version=VERSION, index=None):
    """Extract regular files after checking each path and its exact source contents."""
    version = check_version(version)
    if version in BUNDLED:
        expected = json.loads((BASE/'source'/f'manifest-{version}.json').read_text())
    else:
        if not index or index.get('version') != version or not isinstance(index.get('files'), dict):
            raise RuntimeError('Missing source index for this release.')
        expected = index['files']
    seen, root, total = set(), None, 0
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    with tarfile.open(archive, 'r:gz') as t:
        for i, member in enumerate(t):
            name = PurePosixPath(member.name)
            parts = name.parts
            if (not parts or name.is_absolute() or '..' in parts or i >= 40000
                    or len(member.name) > 1024 or member.size < 0):
                raise RuntimeError('Unsafe archive entry.')
            if root is None:
                root = parts[0]
            if parts[0] != root:
                raise RuntimeError('Archive must contain one root folder.')
            if member.isdir() and member.size == 0:
                continue
            if not member.isfile() or len(parts) < 2:
                raise RuntimeError(f'Unsupported archive entry: {member.name}')
            rel = '/'.join(parts[1:])
            total += member.size
            if rel not in expected or rel in seen or member.size > 128*1024*1024 or total > 256*1024*1024:
                raise RuntimeError(f'Unexpected archive file for {version}: {rel}')
            with t.extractfile(member) as stream:
                data = stream.read()
            executable = bool(member.mode & 0o111)
            if version in BUNDLED:
                identity = hashlib.sha256(data).hexdigest()
            else:
                # The Git tree supplies the object ID and executable bit.
                header = f'blob {len(data)}\0'.encode()
                identity = [hashlib.sha1(header + data).hexdigest(), '100755' if executable else '100644']
            if identity != expected[rel]:
                raise RuntimeError(f'Source integrity mismatch for {version}: {rel}')
            p = dest/rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            p.chmod(0o755 if executable else 0o644)
            seen.add(rel)
    if seen != expected.keys():
        raise RuntimeError(f'Incomplete source archive: {len(expected.keys()-seen)} files missing.')
    if installed_version(dest) != version:
        raise RuntimeError(f'The source and installation must both be {version}.')
    log(f'Verified {len(seen)} exact source files.')

def compatibility(src, version):
    """Check interfaces used by the trainer, including the reviewed title guard."""
    required = {
        'build.sh': ['RUNNER_TREE=larp', 'nativ64-run'],
        'nativ64/crates/nativ64-title/src/hooks/hooks.rs': [
            'if source_sha256 == Some(super::REVIEWED_SHA256)', 'cheats::script::install(base)'],
        'nativ64/crates/nativ64-gpu/src/wsi/external.rs': ['Event::Close =>', 'windowing::end_after_close()'],
        'nativ64/crates/nativ64-loader/src/bin/nativ64-run.rs': ['vkx_cheats_open', 'vkx_cheats_key'],
        str(SWITCHES): ['NATIV64_CHEATS'],
    }
    if version != LEGACY:
        required['nativ64/crates/nativ64-loader/src/bin/nativ64-run.rs'].append('window::set_pad_menu()')
        required['vkx-native/host/gfx/vk_swapchain.cpp'] = ['push_menu_pad_key', 'ev.user.code']
    for path, markers in required.items():
        file = src/path
        data = file.read_text() if file.is_file() else ''
        if any(marker not in data for marker in markers):
            raise RuntimeError(f'nativ64 {version} changed a required interface in {path}. A trainer update is needed.')
    hooks = (src/'nativ64/crates/nativ64-title/src/hooks/mod.rs').read_text()
    guard = re.search(r'pub const REVIEWED_SHA256:\s*\[u8;\s*32\]\s*=\s*\[([^]]+)\]', hooks)
    if not guard or ''.join(re.findall('0x([0-9a-fA-F]{2})', guard[1])).lower() != GAME_SHA:
        raise RuntimeError('The upstream executable verification target changed. A trainer update is needed.')

def apply_trainer(src, version):
    common = BASE/'patches/trainer.patch'
    controls = BASE/'patches'/('controller-1.7.1.patch' if version == LEGACY else 'controller.patch')
    compatibility(src, version)
    for dry_run in (True, False):
        for patch in (common, controls):
            cmd = ['patch','--batch','--forward','--fuzz=0','--no-backup-if-mismatch','-p1']
            if dry_run:
                cmd.append('--dry-run')
            with patch.open('rb') as f:
                result = subprocess.run(cmd, cwd=src, stdin=f)
            if result.returncode:
                raise RuntimeError(f'{patch.name} does not apply cleanly to nativ64 {version}. No runner was replaced.')
    log(f'Both patches applied to nativ64 {version} with zero fuzz.')

def prepare_source(work, archive=None, online=True, version=VERSION):
    version = check_version(version)
    work = Path(work)
    src = work/'src'
    if src.exists() or src.is_symlink():
        raise RuntimeError('Use an empty source workspace.')
    index = None
    pinned = version in BUNDLED
    cache = cache_dir()/'sources'/version
    metadata = cache/'index.json'
    cached = cache/'source.tar.gz'
    log(f'Selected nativ64 {version} ' + ('(bundled release).' if pinned else '(automatic compatibility check).'))
    if not pinned:
        if metadata.is_file():
            index = read_settings(metadata)
            log(f'Using previously verified tag v{version} at {index.get("commit")}.')
        elif online:
            try:
                index = upstream_index(work, version)
            except (OSError, ValueError, subprocess.CalledProcessError) as error:
                raise RuntimeError(f'Cannot verify v{version}. Check your connection and that the official tag is published.') from error
        else:
            raise RuntimeError(f'Connect once to verify the official v{version} source, then offline checks will work.')
    if archive:
        source = Path(archive).expanduser()
    elif pinned:
        source = BASE/'source'/f'linux-native-v{version}.tar.gz'
    elif cached.is_file() and index.get('archive_sha256') == digest(cached):
        source = cached
    elif online:
        source = work/'download.tar.gz'
        log(f'Downloading exact upstream source for {version}…')
        get_official(f'{UPSTREAM}/archive/v{version}.tar.gz', source, 64*1024*1024)
    else:
        raise RuntimeError(f'No intact cached source for {version}. Enable downloads or select the matching archive.')
    log(f'Checking source archive: {source}')
    extract_verified(source, src, version, index)
    if not pinned and source != cached:
        # Store only source that matched every blob. Verify again on every use.
        atomic_copy(source, cached, 0o600)
        index['archive_sha256'] = digest(cached)
        atomic_bytes(metadata, json.dumps(index, sort_keys=True).encode())
    apply_trainer(src, version)
    return src

def configure_plan(game, enable, remove_old, switches=None, version=VERSION):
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
        if switches is None:
            if version not in BUNDLED:
                raise RuntimeError('Matching launcher switch definitions are required.')
            with tarfile.open(BASE/'source'/f'linux-native-v{version}.tar.gz', 'r:gz') as archive:
                member = next(m for m in archive if m.name.endswith('/'+str(SWITCHES)))
                switches = archive.extractfile(member).read().decode()
        table=tomllib.loads(switches)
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

def install_runner(folder,target,built,game,enable=True,remove_old=True,smoke=True,*,
                   version=None, expected_hash=None, switches=None):
    version = check_version(version or installed_version(folder))
    def unchanged():
        if validate_install(folder) != (folder, target) or installed_version(folder) != version:
            raise RuntimeError('The selected nativ64 release changed during the build. Start again.')
        if expected_hash is not None and digest(target) != expected_hash:
            raise RuntimeError('The installed runner changed during the build. Start again.')
    unchanged()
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
    planned=configure_plan(game,enable,remove_old,switches,version)
    unchanged()
    backup=target.with_name(target.name+'.bunny-original-'+version);state=target.with_name('bunny-native-install-'+version+'.json')
    if backup.is_symlink() or state.is_symlink(): raise RuntimeError('Refusing symlinked backup or install record.')
    before=digest(target);new=digest(built)
    if backup.exists():
        if backup.is_symlink() or marker_in(backup):raise RuntimeError('Invalid original runner backup.')
        if state.exists():
            prior=read_settings(state)
            if prior.get('version') != version: raise RuntimeError('Wrong release in runner backup record.')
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
    unchanged()
    ensure_closed(folder)
    try:
        atomic_copy(built,target,0o755)
        for p,data in planned.items():
            atomic_bytes(p,data);changed.append(p)
        atomic_bytes(state,(json.dumps({'version':version,'project_version':PROJECT_VERSION,'original_sha256':original,'installed_sha256':new},indent=2)+'\n').encode())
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
    version=installed_version(folder)
    backup=target.with_name(target.name+'.bunny-original-'+version);state=target.with_name('bunny-native-install-'+version+'.json')
    if not backup.is_file() or backup.is_symlink() or not state.is_file():raise RuntimeError('No verified original runner backup exists for this release.')
    info=read_settings(state)
    if info.get('version') != version: raise RuntimeError('Wrong release in runner backup record.')
    if digest(backup)!=info.get('original_sha256'):raise RuntimeError('Original runner backup checksum mismatch.')
    current=digest(target)
    if current==info.get('original_sha256'):log('Original runner is already installed.');return
    if current!=info.get('installed_sha256'):raise RuntimeError('Current runner changed outside the manager. Refusing to overwrite it.')
    ensure_closed(folder)
    if installed_version(folder) != version or digest(target) != current:
        raise RuntimeError('The selected release changed while restoring. Check the installation and try again.')
    atomic_copy(backup,target);log('Original runner restored. Launcher and game settings kept. Previous config backups remain available.')

def build_install(args):
    folder,target=validate_install(args.install_dir);ensure_closed(folder)
    version=installed_version(folder)
    expected_hash=digest(target)
    game=validate_game(args.game_dir)
    cache=cache_dir();cache.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix=f'build-{version}-',dir=cache));log(f'Build workspace: {work}')
    src=prepare_source(work,args.archive,args.online,version)
    switches=(src/SWITCHES).read_text()
    configure_plan(game,args.enable_cheats,args.remove_override,switches,version)
    env=os.environ.copy()
    env.pop('LD_PRELOAD',None)
    env['JOBS']=str(max(1,args.jobs))
    env['CARGO_TARGET_DIR']=str(cache/'cargo-target')
    run(['bash','build.sh','check'],cwd=src,env=env)
    if args.check_only:log('Source and patch checks passed. No installation changed.');shutil.rmtree(work);return
    run(['bash','build.sh'],cwd=src,env=env)
    built=src/'build/stage'/RUNNER
    if not built.is_file():raise RuntimeError(f'Expected compiled runner not found: {built}')
    if installed_version(src) != version:
        raise RuntimeError('Upstream changed the source version during the build.')
    install_runner(folder,target,built,game,args.enable_cheats,args.remove_override,
                   version=version,expected_hash=expected_hash,switches=switches)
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
    p.add_argument('--install-dir')
    p.add_argument('--source-version',help='Check a release without an installation (source-check only).')
    p.add_argument('--game-dir',default=current_game());p.add_argument('--archive');p.add_argument('--jobs',type=int,default=min(6,os.cpu_count() or 2))
    p.add_argument('--offline',dest='online',action='store_false');p.add_argument('--keep-override',dest='remove_override',action='store_false');p.add_argument('--no-enable-cheats',dest='enable_cheats',action='store_false')
    a=p.parse_args();a.check_only=a.action=='check'
    if a.source_version and (a.action != 'source-check' or a.install_dir):
        p.error('--source-version is for source-check without --install-dir')
    if a.action in ('install','restore','check') and not a.install_dir:
        a.install_dir=str(Path.home()/'Games/Linux-Native')
    try:
        if os.getuid()==0:raise RuntimeError('Run the manager as your normal user, not root.')
        with exclusive():
            if a.action=='dependencies':dependency_install()
            elif a.action=='restore':restore(a.install_dir)
            elif a.action=='source-check':
                version=installed_version(a.install_dir) if a.install_dir else check_version(a.source_version or VERSION)
                with tempfile.TemporaryDirectory(prefix='bunny-source-check-',dir=cache_dir()) as d:
                    prepare_source(Path(d),a.archive,a.online,version)
                log('Exact source and patch verified.')
            else:build_install(a)
        return 0
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError,tarfile.TarError,ET.ParseError) as e:log(f'ERROR: {e}\nThe manager did not intentionally replace a working runner on a failed build. See the log above.');return 1
if __name__=='__main__':raise SystemExit(main())
