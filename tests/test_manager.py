import sys,tempfile,unittest,os,json,io,tarfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import manager_backend as m

class BackendTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.env=patch.dict(os.environ,{'HOME':str(self.root/'home'),'XDG_CONFIG_HOME':str(self.root/'config'),'XDG_DATA_HOME':str(self.root/'data'),'XDG_CACHE_HOME':str(self.root/'cache')});self.env.start()
        self.install=self.root/'Linux-Native';self.target=self.install/m.RUNNER;self.target.parent.mkdir(parents=True)
        (self.install/'run.sh').write_text('#!/bin/bash\n');(self.install/'VERSION').write_text(m.VERSION+'\n');self.target.write_bytes(b'\x7fELForiginal');self.target.chmod(0o755)
        self.built=self.root/'built';self.built.write_bytes(b'\x7fELF'+m.MARKER);self.built.chmod(0o755)
        self.game=self.root/'game';self.game.mkdir();(self.game/'MicrosoftGame.config').write_text('<Game><Executable Name="test.exe"/></Game>');(self.game/'test.exe').write_bytes(b'game')
        self.cfg=m.config_dir();self.cfg.mkdir(parents=True)
        (self.cfg/'config.toml').write_text('game_dir = "/old"\ncard_nvidia = "test"\n')
        (self.cfg/'settings.json').write_text(json.dumps({'values':{'NATIV64_TEST':'kept'},'extra':'NATIV64_RUN=/old/nativ64-vise-stage41.sh OTHER=1 LD_PRELOAD=/test/libvise_core_stage41.so:/test/libother.so','ui':{'x':True}}))
        self.proc=patch.object(m,'ensure_closed');self.proc.start()
    def tearDown(self):self.proc.stop();self.env.stop();self.temp.cleanup()
    def test_validate(self):
        self.assertEqual(m.validate_install(self.install)[1],self.target);self.assertEqual(m.validate_game(self.game,False),self.game)
        (self.install/'VERSION').write_text('1.8.0-rc1');self.assertRaises(RuntimeError,m.validate_install,self.install)
    def test_install_restore_and_reinstall(self):
        m.install_runner(self.install,self.target,self.built,self.game,smoke=False)
        self.assertEqual(self.target.read_bytes(),self.built.read_bytes());b=self.target.with_name(self.target.name+'.bunny-original-'+m.VERSION);self.assertEqual(b.read_bytes(),b'\x7fELForiginal')
        s=json.loads((self.cfg/'settings.json').read_text());self.assertEqual(s['values']['NATIV64_CHEATS'],'1');self.assertEqual(s['values']['NATIV64_TEST'],'kept');self.assertIn('OTHER=1',s['extra']);self.assertIn('libother.so',s['extra']);self.assertNotIn('libvise_core',s['extra']);self.assertNotIn('NATIV64_RUN',s['extra']);self.assertEqual(s['ui'],{'x':True});self.assertEqual(m.current_game(),str(self.game))
        m.install_runner(self.install,self.target,self.built,self.game,smoke=False);m.restore(self.install);self.assertEqual(self.target.read_bytes(),b'\x7fELForiginal')
        m.install_runner(self.install,self.target,self.built,self.game,smoke=False);m.restore(self.install);self.assertEqual(self.target.read_bytes(),b'\x7fELForiginal')
    def test_upgrade_010_preserves_original_and_teleports(self):
        # Simulate the recorded 0.1.0 runner, then install a distinct 0.1.1 runner.
        self.built.write_bytes(b'\x7fELF'+m.MARKER+b' old 0.1.0')
        m.install_runner(self.install,self.target,self.built,self.game,smoke=False)
        state=self.target.with_name('bunny-native-install-'+m.VERSION+'.json')
        record=json.loads(state.read_text());record['project_version']='0.1.0';state.write_text(json.dumps(record))
        # The updater must not rewrite this file or the original runner backup.
        state_dir=Path.home()/'.local/state/nativ64-launcher';state_dir.mkdir(parents=True)
        book=state_dir/'cheats-bookmarks.ini';book.write_bytes(b'next=2\n1=1,2,3\n')
        preset=state_dir/'bunny-trainer-settings.ini';preset.write_bytes(b'version=1\ngod_mode=1\n')
        self.built.write_bytes(b'\x7fELF'+m.MARKER+b' new 0.1.1')
        m.install_runner(self.install,self.target,self.built,self.game,smoke=False)
        self.assertEqual(self.target.read_bytes(),self.built.read_bytes())
        self.assertEqual(json.loads(state.read_text())['project_version'],m.PROJECT_VERSION)
        self.assertEqual(book.read_bytes(),b'next=2\n1=1,2,3\n')
        self.assertEqual(preset.read_bytes(),b'version=1\ngod_mode=1\n')
        m.restore(self.install);self.assertEqual(self.target.read_bytes(),b'\x7fELForiginal')
    def test_upgrade_011_keeps_original_and_preset(self):
        self.check_upgrade('0.1.1')
    def test_upgrade_012_keeps_original_and_preset(self):
        self.check_upgrade('0.1.2')
    def check_upgrade(self, previous, version=m.VERSION):
        self.built.write_bytes(b'\x7fELF'+m.MARKER+b' release '+previous.encode())
        m.install_runner(self.install,self.target,self.built,self.game,smoke=False)
        state=self.target.with_name('bunny-native-install-'+version+'.json')
        record=json.loads(state.read_text())
        record['project_version']=previous
        state.write_text(json.dumps(record))
        prefs=Path.home()/'.local/state/nativ64-launcher/bunny-trainer-settings.ini'
        prefs.parent.mkdir(parents=True)
        prefs.write_text('version=1\ngod_mode=1\n')
        self.built.write_bytes(b'\x7fELF'+m.MARKER+b' release '+m.PROJECT_VERSION.encode())
        m.install_runner(self.install,self.target,self.built,self.game,smoke=False)
        self.assertEqual(self.target.read_bytes(),self.built.read_bytes())
        self.assertEqual(json.loads(state.read_text())['project_version'],m.PROJECT_VERSION)
        self.assertEqual(prefs.read_text(),'version=1\ngod_mode=1\n')
        m.restore(self.install)
        self.assertEqual(self.target.read_bytes(),b'\x7fELForiginal')

    def test_refuse_modified_runner(self):
        m.install_runner(self.install,self.target,self.built,self.game,smoke=False);self.target.write_bytes(b'\x7fELFunknown');self.assertRaises(RuntimeError,m.restore,self.install);self.assertRaises(RuntimeError,m.install_runner,self.install,self.target,self.built,self.game,True,True,False);self.assertEqual(self.target.read_bytes(),b'\x7fELFunknown')
    def test_bad_build_never_overwrites(self):
        self.built.write_bytes(b'\x7fELFbad');self.assertRaises(RuntimeError,m.install_runner,self.install,self.target,self.built,self.game,True,True,False);self.assertEqual(self.target.read_bytes(),b'\x7fELForiginal')
    def test_override_protection(self):self.assertRaises(RuntimeError,m.configure_plan,self.game,True,False)
    def test_archive_rejects_traversal(self):
        path=self.root/'bad.tar.gz'
        with tarfile.open(path,'w:gz') as f:
            t=tarfile.TarInfo('bad/../../x');t.size=1;f.addfile(t,io.BytesIO(b'x'))
        self.assertRaises(RuntimeError,m.extract_verified,path,self.root/'dest');self.assertFalse((self.root/'x').exists())
    def test_real_source_patch(self):
        w=self.root/'work';w.mkdir();s=m.prepare_source(w,online=False);self.assertIn('BUNNY_PAGE',(s/'nativ64/crates/nativ64/src/gameinput/padmenu.rs').read_text());self.assertIn('BUNNY NATIVE TRAINER 0.1',(s/'nativ64/crates/nativ64-loader/src/bin/nativ64-run.rs').read_text());self.assertTrue((s/'nativ64/crates/nativ64-title/src/hle/settings/trainer_prefs.rs').is_file());self.assertIn('Save Trainer Settings',(s/'nativ64/crates/nativ64-title/src/hle/settings/menu.rs').read_text())
    def test_model_changer_installation(self):
        work=self.root/'patched'
        work.mkdir()
        src=m.prepare_source(work,online=False)
        hle=src/'nativ64/crates/nativ64-title/src/hle'
        self.assertIn('Model Changer',(hle/'settings/menu.rs').read_text())
        self.assertIn('Restore Original',(hle/'settings/menu/models.rs').read_text())
        self.assertIn('models::bind(&bindings)',(hle/'cheats/script.rs').read_text())
        for unit in ['catalog','engine','bindings','task','tests']:
            self.assertTrue((hle/f'cheats/script/models/{unit}.rs').is_file())
        self.assertIn('release '+m.PROJECT_VERSION,
                      (src/'nativ64/crates/nativ64-loader/src/bin/nativ64-run.rs').read_text())

    def test_preserve_newer_ingame_config(self):
        (self.cfg/'ingame.conf').write_text('NATIV64_VKX_HUD=full\nNATIV64_RANDOM_UNRECOGNIZED=bad\n');os.utime(self.cfg/'ingame.conf',(2000000000,2000000000));plan=m.configure_plan(self.game,True,True);s=json.loads(plan[self.cfg/'settings.json']);self.assertEqual(s['values']['NATIV64_VKX_HUD'],'full');self.assertNotIn('NATIV64_RANDOM_UNRECOGNIZED',s['values'])
    def test_upgrade_013_keeps_original_and_preset(self):
        (self.install/'VERSION').write_text('1.7.1\n')
        self.check_upgrade('0.1.3', '1.7.1')

    def test_upgrade_014_keeps_original_and_preset(self):
        self.check_upgrade('0.1.4')

    def test_upgrade_015_keeps_original_and_preset(self):
        self.check_upgrade('0.1.5')

    def test_upgrade_016_keeps_original_and_preset(self):
        self.check_upgrade('0.1.6')

    def test_vehicle_spawner_and_grouped_menu(self):
        source=m.prepare_source(self.root/'vehicles',online=False)
        hle=source/'nativ64/crates/nativ64-title/src/hle'
        groups=(hle/'settings/menu/categories.rs').read_text()
        for label in ('Time and Weather','Wanted','Vehicle manager','Weapons','Player'):
            self.assertIn(f'"{label}"',groups)
        catalog=(hle/'cheats/script/models/vehicle_catalog.rs').read_text()
        self.assertEqual(catalog.count(', &[')-1,18)
        self.assertEqual(catalog.count(', 0x'),234)
        self.assertIn('Spawn {name}',(hle/'settings/menu/models.rs').read_text())

    def test_per_release_backups_and_restore_after_in_place_update(self):
        for version in ('1.7.1','1.7.5','1.8.0'):
            (self.install/'VERSION').write_text(version+'\n')
            original=b'\x7fELFstock-'+version.encode()
            self.target.write_bytes(original)
            if version!='1.7.1':
                with self.assertRaises(RuntimeError):
                    m.restore(self.install)
            m.install_runner(self.install,self.target,self.built,self.game,smoke=False)
            m.restore(self.install)
            self.assertEqual(self.target.read_bytes(),original)
        for version in ('1.7.1','1.7.5','1.8.0'):
            backup=self.target.with_name(self.target.name+'.bunny-original-'+version)
            self.assertEqual(backup.read_bytes(),b'\x7fELFstock-'+version.encode())

    def test_runner_and_release_must_stay_unchanged_during_build(self):
        before=m.digest(self.target)
        settings=(self.cfg/'settings.json').read_bytes()
        (self.install/'VERSION').write_text('1.7.6')
        with self.assertRaisesRegex(RuntimeError,'changed during'):
            m.install_runner(self.install,self.target,self.built,self.game,smoke=False,
                             version=m.VERSION,expected_hash=before)
        self.target.write_bytes(b'\x7fELFother')
        with self.assertRaisesRegex(RuntimeError,'changed during'):
            m.install_runner(self.install,self.target,self.built,self.game,smoke=False,
                             version='1.7.6',expected_hash=before)
        self.assertEqual(self.target.read_bytes(),b'\x7fELFother')
        self.assertEqual((self.cfg/'settings.json').read_bytes(),settings)
        self.assertEqual(list(self.target.parent.glob('*.bunny-original-*')),[])

    def test_restore_refuses_wrong_record_version(self):
        m.install_runner(self.install,self.target,self.built,self.game,smoke=False)
        state=self.target.with_name('bunny-native-install-'+m.VERSION+'.json')
        info=json.loads(state.read_text())
        info['version']='1.7.1'
        state.write_text(json.dumps(info))
        with self.assertRaisesRegex(RuntimeError,'Wrong release'):
            m.restore(self.install)
        self.assertEqual(self.target.read_bytes(), self.built.read_bytes())

    def test_check_both_bundled_sources_without_network(self):
        with patch.object(m,'get_official',side_effect=AssertionError('unexpected network')):
            for v in m.BUNDLED:
                s=m.prepare_source(self.root/v,version=v)
                self.assertEqual(m.installed_version(s),v)
                controller=s/'nativ64/crates/nativ64/src/gameinput/padmenu.rs'
                if v == m.LEGACY:
                    self.assertTrue((s/'vkx-native/abi/bunny_pad.h').exists())
                else:
                    self.assertIn('BUNNY_PAGE',controller.read_text())
                    self.assertIn('set_pad_menu()', (s/'nativ64/crates/nativ64-loader/src/bin/nativ64-run.rs').read_text())
                menu=(s/'nativ64/crates/nativ64-title/src/hle/settings/menu.rs').read_text()
                glue=(s/'nativ64/crates/nativ64-title/src/glue.rs').read_text()
                self.assertIn('menu_keyboard().down = 0;',glue)
                hle=s/'nativ64/crates/nativ64-title/src/hle'
                browser=(hle/'settings/menu/models.rs').read_text()
                for label in ('Restore Jason','Restore Lucy','Restore Original'):
                    self.assertIn(label,browser)
                self.assertIn(m.PROJECT_VERSION,browser)
                self.assertTrue((hle/'cheats/script/models/story.rs').is_file())
                self.assertIn('Vehicle Spawner',menu)
                self.assertIn('mod categories;',menu)
                self.assertIn('Exit Game?',menu)
                self.assertIn('external::event(Event::Close',menu)

    def test_no_fallback_to_another_version(self):
        old=m.BASE/'source/linux-native-v1.7.1.tar.gz'
        with self.assertRaises(RuntimeError):
            m.prepare_source(self.root/'manual',archive=old,version='1.7.5')
        with self.assertRaisesRegex(RuntimeError,'Connect once'):
            m.prepare_source(self.root/'offline',online=False,version='1.7.6')

    def test_reject_unsafe_and_unstable_versions(self):
        for v in ('1.7','main','1.7.5-beta','1.7.5/../../bad','-1.0.0','1.7.01','1.6.1','1.7.5\n1.7.1',''):
            with self.subTest(v=v), self.assertRaises(RuntimeError):
                m.check_version(v)

    def test_git_tree_paging_and_wrong_commit(self):
        sha='a'*40
        tag={'name':'v1.7.6','commit':{'sha':sha}}
        def page(number):
            return {'sha':sha,'truncated':True,'page':number,'total_count':2,
                    'tree':[{'type':'blob','mode':'100644','sha':'c'*40,
                             'path':'VERSION' if number==1 else 'build.sh'}]}
        with patch.object(m,'api_json',side_effect=[tag,page(1),page(2)]) as api:
            index=m.upstream_index(self.root,'1.7.6')
            self.assertEqual(set(index['files']),{'VERSION','build.sh'})
            self.assertIn('page=2',api.call_args.args[1])
        with patch.object(m,'api_json',side_effect=[tag,page(1),dict(page(2),sha='b'*40)]):
            with self.assertRaises(RuntimeError):
                m.upstream_index(self.root,'1.7.6')

    def test_future_release_download_cache_and_integrity(self):
        import hashlib, shutil
        # Simulate the next tag with a different version and unchanged interfaces.
        archive=self.root/'next.tar.gz'
        files={}
        with tarfile.open(m.BASE/'source/linux-native-v1.7.5.tar.gz') as old, tarfile.open(archive,'w:gz',compresslevel=1) as new:
            for info in old:
                if not info.isfile():continue
                name=info.name.split('/',1)[1]
                data=old.extractfile(info).read()
                if name=='VERSION': data=b'1.7.6\n'
                info.size=len(data)
                new.addfile(info,io.BytesIO(data))
                blob=hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
                files[name]=[blob,'100755' if info.mode&0o111 else '100644']
        index={'version':'1.7.6','commit':'7'*40,'files':files}
        work=self.root/'download'
        work.mkdir()
        def fetch(url,dest,limit):
            self.assertEqual(url,m.UPSTREAM+'/archive/v1.7.6.tar.gz')
            shutil.copyfile(archive,dest)
        with patch.object(m,'upstream_index',return_value=index), patch.object(m,'get_official',side_effect=fetch) as net:
            src=m.prepare_source(work,version='1.7.6')
            self.assertEqual(m.installed_version(src),'1.7.6')
            self.assertTrue((src/'nativ64/crates/nativ64-title/src/hle/settings/menu/models.rs').exists())
            m.prepare_source(self.root/'offline',version='1.7.6',online=False)
            net.assert_called_once()
            (m.cache_dir()/'sources/1.7.6/source.tar.gz').write_bytes(b'tampered')
            with self.assertRaisesRegex(RuntimeError,'intact cached'):
                m.prepare_source(self.root/'damaged',version='1.7.6',online=False)
        index['files']['VERSION']=['0'*40,'100644']
        with self.assertRaisesRegex(RuntimeError,'integrity mismatch'):
            m.extract_verified(archive,self.root/'wrong','1.7.6',index)

    def test_changed_interfaces_refuse_patch_before_build(self):
        raw=self.root/'raw'
        m.extract_verified(m.BASE/'source/linux-native-v1.7.5.tar.gz',raw)
        hooks=raw/'nativ64/crates/nativ64-title/src/hooks/mod.rs'
        text=hooks.read_text()
        hooks.write_text(text.replace('0xe9, 0x50','0x00, 0x50'))
        with self.assertRaisesRegex(RuntimeError,'verification target'):
            m.apply_trainer(raw,'1.7.5')
        hooks.write_text(text)
        pad=raw/'nativ64/crates/nativ64/src/gameinput/padmenu.rs'
        pad.write_text('// changed upstream interface\n')
        with self.assertRaisesRegex(RuntimeError,'does not apply'):
            m.apply_trainer(raw,'1.7.5')
        self.assertFalse((raw/'nativ64/crates/nativ64-title/src/hle/cheats/script/bunny.rs').exists())
        self.assertEqual(self.target.read_bytes(),b'\x7fELForiginal')

    def test_build_uses_matching_launcher_settings_and_checks_startup(self):
        from types import SimpleNamespace
        from subprocess import CompletedProcess
        args=SimpleNamespace(install_dir=self.install, game_dir=self.game, archive=None,
            online=False, enable_cheats=True, remove_override=True, jobs=1, check_only=False)
        seen=[]
        def build(cmd,cwd=None,env=None):
            self.assertEqual(m.installed_version(cwd),'1.7.5')
            seen.append(cmd)
            if cmd==['bash','build.sh']:
                staged=cwd/'build/stage'/m.RUNNER
                staged.parent.mkdir(parents=True)
                staged.write_bytes(self.built.read_bytes())
        real_run=m.subprocess.run
        def startup(cmd,**kwargs):
            if cmd[0]=='patch':
                return real_run(cmd,**kwargs)
            self.assertTrue(str(cmd[0]).endswith(str(m.RUNNER)))
            seen.append('startup')
            return CompletedProcess(cmd,64,b'',b'usage: nativ64-run')
        def check_settings(*args):
            self.assertEqual(args[4],m.VERSION)
            self.assertIn('NATIV64_CHEATS',args[3])
            return original_plan(*args)
        original_plan=m.configure_plan
        with patch.object(m,'validate_game',return_value=self.game), patch.object(m,'run',side_effect=build), \
             patch.object(m.subprocess,'run',side_effect=startup), patch.object(m,'configure_plan',side_effect=check_settings):
            m.build_install(args)
        self.assertEqual(seen,[['bash','build.sh','check'],['bash','build.sh'],'startup'])
        self.assertEqual(self.target.read_bytes(), self.built.read_bytes())
        m.restore(self.install)
        self.assertEqual(self.target.read_bytes(),b'\x7fELForiginal')

    def test_failed_startup_never_replaces_runner_or_settings(self):
        from subprocess import CompletedProcess
        before=self.target.read_bytes()
        settings=(self.cfg/'settings.json').read_bytes()
        with patch.object(m.subprocess,'run',return_value=CompletedProcess([],1,b'',b'failed')):
            with self.assertRaisesRegex(RuntimeError,'startup check failed'):
                m.install_runner(self.install,self.target,self.built,self.game)
        self.assertEqual(self.target.read_bytes(),before)
        self.assertEqual((self.cfg/'settings.json').read_bytes(),settings)
        self.assertFalse(any(self.target.parent.glob('*.bunny-original-*')))

if __name__=='__main__':unittest.main(verbosity=2)
