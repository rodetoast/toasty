"""Capture actual Qt layouts using isolated settings and synthetic filenames."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
import main as m
import split_engine as engine
from split_dialog import SplitDialog
from ui_feedback import RulesDialog, SaveConfirmationDialog
from ui_workspace import IntroductionDialog, SettingsDialog


def capture(output):
    app = QApplication([])
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, patch.multiple(
            m, SETTINGS_FILE_PATH=str(Path(tmp)/'settings.json'),
            DICT_FILE_PATH=str(Path(tmp)/'dictionary.json'),LOG_FILE_PATH=str(Path(tmp)/'error.log')):
        def save(w,name,wsize,hsize):
            w.resize(wsize,hsize)
            w.show()
            QTest.qWait(30)
            if not w.grab().save(str(output/f'{name}.png')):
                raise RuntimeError(name)
            print(name, w.size(), w.devicePixelRatioF())

        window = m.MainWindow()
        window.aseprite_path = 'C:/Example/Aseprite/aseprite.exe'
        window.update_host_status()
        save(window,'workspace-empty',650,690)
        settings = SettingsDialog(window)
        settings.backup.folder.setText('D:/Aseprite_Backup')
        save(settings,'settings',620,550)
        settings.reject()
        window.add_files([f'C:/Example/Characters/Character_{i:02d}.aseprite' for i in range(18)])
        window.toggle_replace()
        window.replace_table.item(0,0).setText('Dash')
        window.replace_table.item(0,1).setText('Run')
        save(window,'workspace-narrow',520,620)
        mods = {'C:/Example/Characters/Character_01.aseprite':[('idle','Idle',False),('walk','Walk',False)],
                'C:/Example/Effects/Effect_01.aseprite':[('dash','Dash',False)]}
        confirmation = SaveConfirmationDialog(window,mods)
        save(confirmation,'save-local',650,495)
        confirmation.reject()
        with patch.object(m,'load_settings',return_value={'backup_folder':'D:/Aseprite_Backup'}), \
             patch('ui_feedback.backup_policy.validate_settings'), \
             patch('ui_feedback.backup_policy.backup_directory',
                   side_effect=lambda path, settings: Path(settings['backup_folder'])/'.aseprite_backup'/Path(path).parent.name):
            confirmation = SaveConfirmationDialog(window,mods)
            confirmation.fixed.click()
            save(confirmation,'save-fixed',650,495)
            confirmation.reject()
        split = SplitDialog(window,[next(iter(mods))],'unused',auto_inspect=False)
        try:
            engine.validate_tags(32,[dict(name='Ready_(Loop)',first=1,last=24),dict(name='Recovery',first=28,last=32)])
        except engine.SplitFailure as exc:
            split.records[0] = engine.SplitResult(exc.status,split.files[0],str(exc),details={**exc.details,'bytes':231642},original_unchanged=True)
        split.file_table.item(0,1).setText('231,642')
        split.file_table.item(0,2).setText('지원하지 않는 파일 구조')
        split._select_file()
        save(split,'split-diagnostic',820,675)
        split.reject()
        intro = IntroductionDialog(window)
        save(intro,'introduction',640,545)
        intro.reject()
        help_window = RulesDialog(window)
        save(help_window,'help-topics',640,475)
        help_window.topic_buttons[0].click()
        save(help_window,'help-review',640,620)
        help_window.close()
        window.close()
    app.processEvents()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    capture(parser.parse_args().output)
