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
        (self.install/'VERSION').write_text('1.8.0');self.assertRaises(RuntimeError,m.validate_install,self.install)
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
    def check_upgrade(self, previous):
        self.built.write_bytes(b'\x7fELF'+m.MARKER+b' release '+previous.encode())
        m.install_runner(self.install,self.target,self.built,self.game,smoke=False)
        state=self.target.with_name('bunny-native-install-'+m.VERSION+'.json')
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
        w=self.root/'work';w.mkdir();s=m.prepare_source(w,online=False);self.assertTrue((s/'vkx-native/abi/bunny_pad.h').exists());self.assertIn('BUNNY NATIVE TRAINER 0.1',(s/'nativ64/crates/nativ64-loader/src/bin/nativ64-run.rs').read_text());self.assertTrue((s/'nativ64/crates/nativ64-title/src/hle/settings/trainer_prefs.rs').is_file());self.assertIn('Save Trainer Settings',(s/'nativ64/crates/nativ64-title/src/hle/settings/menu.rs').read_text())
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
if __name__=='__main__':unittest.main(verbosity=2)
