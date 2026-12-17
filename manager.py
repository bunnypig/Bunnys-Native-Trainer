#!/usr/bin/env python3
"""Qt frontend for the standalone native trainer build manager."""
import sys, os, json
from pathlib import Path
from PySide6 import QtCore, QtGui, QtWidgets as W
import manager_backend as backend

class Window(W.QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle(f"Bunny's Native Trainer Manager — {backend.PROJECT_VERSION} preview")
        self.resize(820,680); self.proc=None;self.logfile=None
        self.prefs=backend.data_dir()/'manager.json'
        try: prefs=json.loads(self.prefs.read_text())
        except (OSError,ValueError):prefs={}
        layout=W.QVBoxLayout(self);title=W.QLabel("Bunny's Native Trainer");font=title.font();font.setPointSize(21);font.setBold(True);title.setFont(font);layout.addWidget(title)
        layout.addWidget(W.QLabel('Vehicle Spawner preview · Automatic nativ64 release detection'))
        form=W.QFormLayout();layout.addLayout(form)
        self.install=self.path_row(form,'nativ64 installation',prefs.get('install_dir',str(Path.home()/'Games/Linux-Native')))
        self.release=W.QLabel()
        self.release.setWordWrap(True)
        self.release.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        form.addRow('Detected release', self.release)
        self.game=self.path_row(form,'Game directory',prefs.get('game_dir') or backend.current_game() or str(Path.home()/'Games/Linux-Native'))
        self.archive=self.path_row(form,'Optional local source archive','',file=True);self.archive.setPlaceholderText('Leave blank to match the installed release')
        self.online=W.QCheckBox('Fetch and verify matching upstream source when needed');self.online.setChecked(True);form.addRow(self.online)
        self.remove=W.QCheckBox('Remove the old NATIV64_RUN / VISE overrides (backed up)');self.remove.setChecked(True);form.addRow(self.remove)
        self.enable=W.QCheckBox('Enable the built-in Cheats switch in the launcher');self.enable.setChecked(True);form.addRow(self.enable)
        self.jobs=W.QSpinBox();self.jobs.setRange(1,max(1,os.cpu_count() or 2));self.jobs.setValue(min(6,os.cpu_count() or 2));form.addRow('Build jobs',self.jobs)
        note=W.QLabel('Close the launcher and game before installing. The original runner and launcher settings are backed up. The full build downloads SDKs and dependencies and may require several GB of space. No game files are modified.');note.setWordWrap(True);layout.addWidget(note)
        row=W.QHBoxLayout();layout.addLayout(row)
        self.btn_check=W.QPushButton('Check source');self.btn_check.clicked.connect(lambda:self.start('source-check'))
        self.btn_deps=W.QPushButton('Install Fedora dependencies');self.btn_deps.clicked.connect(self.dependencies)
        self.btn_install=W.QPushButton('Build & Install');self.btn_install.clicked.connect(self.install_clicked)
        self.btn_restore=W.QPushButton('Restore original');self.btn_restore.clicked.connect(self.restore_clicked)
        for b in (self.btn_check,self.btn_deps,self.btn_install,self.btn_restore):row.addWidget(b)
        self.progress=W.QProgressBar();self.progress.setRange(0,100);self.progress.setValue(0);layout.addWidget(self.progress)
        self.status=W.QLabel('Ready. Use Check source to test compatibility before building.');layout.addWidget(self.status)
        self.log=W.QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumBlockCount(12000);self.log.setFont(QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont));layout.addWidget(self.log,1)
        lower=W.QHBoxLayout();layout.addLayout(lower);self.copy=W.QPushButton('Copy visible log');self.copy.clicked.connect(lambda:W.QApplication.clipboard().setText(self.log.toPlainText()));lower.addWidget(self.copy)
        self.openlog=W.QPushButton('Open log folder');self.openlog.clicked.connect(self.open_log_dir);lower.addWidget(self.openlog);lower.addStretch()
        self.install.textChanged.connect(self.refresh_release)
        self.install.editingFinished.connect(self.refresh_release)
        self.refresh_release()
    def refresh_release(self):
        try:
            if not self.install.text().strip():
                raise RuntimeError('Choose an extracted nativ64 release.')
            version=backend.installed_version(self.install.text().strip())
        except (OSError,ValueError,RuntimeError) as error:
            self.release.setText(str(error))
            return None
        detail = ('Bundled source' if version in backend.BUNDLED
                  else 'Compatibility check required. First use needs internet access.')
        self.release.setText(f'nativ64 {version}  •  {detail}')
        return version
    def path_row(self,form,label,initial,file=False):
        field=W.QLineEdit(str(initial));button=W.QPushButton('Browse…');row=W.QHBoxLayout();row.addWidget(field,1);row.addWidget(button)
        def browse():
            start=field.text() or str(Path.home())
            selected=(W.QFileDialog.getOpenFileName(self,label,start,'Source archives (*.tar.gz)')[0] if file else W.QFileDialog.getExistingDirectory(self,label,start))
            if selected:field.setText(selected)
        button.clicked.connect(browse);form.addRow(label,row);return field
    def open_log_dir(self):
        p=backend.data_dir()/'logs';p.mkdir(parents=True,exist_ok=True);QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(p)))
    def dependencies(self):
        packages=', '.join(backend.FEDORA_PACKAGES)+', rustup if Rust is missing'
        if W.QMessageBox.question(self,'Install packages','Install these Fedora packages with administrator approval?\n\n'+packages)==W.QMessageBox.StandardButton.Yes:self.start('dependencies')
    def install_clicked(self):
        version=self.refresh_release()
        if not version:
            W.QMessageBox.warning(self,'Select nativ64',self.release.text())
            return
        text=f'Build the trainer for nativ64 {version} and back up the original runner? Keep the launcher and session closed during the build.'
        if version not in backend.BUNDLED:
            text+='\n\nThis release has no bundled patch test. The manager will check the official source before running its build script. A failed check leaves your runner in place.'
        if W.QMessageBox.question(self,'Build and install',text)==W.QMessageBox.StandardButton.Yes:self.start('install')
    def restore_clicked(self):
        version=self.refresh_release()
        if not version:
            W.QMessageBox.warning(self,'Select nativ64',self.release.text())
            return
        if W.QMessageBox.question(self,'Restore original runner',f'Restore the verified backup for nativ64 {version}? Your saves and current launcher settings will stay in place.')==W.QMessageBox.StandardButton.Yes:self.start('restore')
    def start(self,action):
        if self.proc is not None:return
        if action!='dependencies' and not self.refresh_release():
            W.QMessageBox.warning(self,'Select nativ64',self.release.text())
            return
        if action=='install' and not self.game.text().strip():W.QMessageBox.warning(self,'Missing folder','Select the game directory.');return
        self.prefs.parent.mkdir(parents=True,exist_ok=True);backend.atomic_bytes(self.prefs,(json.dumps({'install_dir':self.install.text(),'game_dir':self.game.text()},indent=2)+'\n').encode())
        p=backend.data_dir()/'logs';p.mkdir(parents=True,exist_ok=True);self.logfile=(p/(QtCore.QDateTime.currentDateTime().toString('yyyyMMdd-HHmmss')+'-'+action+'.log')).open('wb')
        self.log.clear();self.progress.setRange(0,0);self.status.setText('Running '+action+'…');self.busy(True)
        args=[str(backend.BASE/'manager_backend.py'),action,'--install-dir',self.install.text().strip(),'--game-dir',self.game.text(),'--jobs',str(self.jobs.value())]
        if self.archive.text().strip():args+=['--archive',self.archive.text().strip()]
        if not self.online.isChecked():args+=['--offline']
        if not self.remove.isChecked():args+=['--keep-override']
        if not self.enable.isChecked():args+=['--no-enable-cheats']
        self.proc=QtCore.QProcess(self);self.proc.setProcessChannelMode(QtCore.QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self.read_log);self.proc.finished.connect(self.finished);self.proc.errorOccurred.connect(self.process_error)
        env=QtCore.QProcessEnvironment.systemEnvironment();env.insert('PYTHONUNBUFFERED','1');env.remove('LD_PRELOAD');self.proc.setProcessEnvironment(env)
        self.proc.start(sys.executable,args)
    def busy(self,flag):
        for w in (self.btn_check,self.btn_deps,self.btn_install,self.btn_restore,self.install,self.game,self.archive,self.online,self.remove,self.enable,self.jobs):w.setEnabled(not flag)
    def read_log(self):
        if self.proc is None:return
        raw=bytes(self.proc.readAllStandardOutput());self.logfile.write(raw);self.logfile.flush()
        self.log.moveCursor(QtGui.QTextCursor.MoveOperation.End);self.log.insertPlainText(raw.decode('utf-8',errors='replace'));self.log.moveCursor(QtGui.QTextCursor.MoveOperation.End)
    def process_error(self,error):
        if error==QtCore.QProcess.ProcessError.FailedToStart:self.finished(1,None)
    def finished(self,code,exit_status):
        if self.proc is None:return
        self.read_log();self.logfile.close();self.logfile=None
        old=self.proc;self.proc=None
        if old is not None:old.deleteLater()
        self.busy(False);self.progress.setRange(0,100);self.progress.setValue(100 if code==0 else 0);self.status.setText('Completed successfully.' if code==0 else 'Stopped. Review the log below.')
    def closeEvent(self,event):
        if self.proc is not None:
            W.QMessageBox.information(self,'Operation running','Keep the manager open while it is building or installing. The working runner is only replaced after a successful build.');event.ignore()
        else:event.accept()

if __name__=='__main__':
    app=W.QApplication(sys.argv);app.setApplicationName('BunnysNativeTrainer');win=Window();win.show();raise SystemExit(app.exec())
