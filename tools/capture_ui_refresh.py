"""Render actual Qt widgets with synthetic data and isolated user settings."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
import main as m
import split_engine as engine
from split_dialog import SplitDialog
from ui_workspace import DictionaryDialog, SettingsDialog, IntroductionDialog
from ui_feedback import RulesDialog, SaveConfirmationDialog


def capture(output, probe_installed=False):
    app = QApplication.instance() or QApplication([])
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="atm_ui_capture_") as folder, patch.multiple(
            m, SETTINGS_FILE_PATH=str(Path(folder) / "settings.json"),
            DICT_FILE_PATH=str(Path(folder) / "custom_dictionary.json"),
            LOG_FILE_PATH=str(Path(folder) / "error.log")):
        def save(widget, name, size):
            widget.resize(*size)
            widget.show()
            QTest.qWait(30)
            app.processEvents()
            if not widget.grab().save(str(output / (name + ".png"))):
                raise RuntimeError("Cannot save Qt capture")
            print(name, widget.width(), widget.height(), widget.devicePixelRatioF())

        window = m.MainWindow()
        window.aseprite_path = "C:/Tools/Aseprite/aseprite.exe"
        window.path_label.setText(window.aseprite_path)
        window.update_host_status()
        window.add_files(["C:/Examples/Characters/Character_Phase1.aseprite",
                          "C:/Examples/Characters/Character_Phase2.aseprite",
                          "C:/Examples/Effects/Character_Phase1.aseprite"])
        window.file_list.item(1).setSelected(True)
        save(window, "workspace", (720, 900))
        window.toggle_replace()
        window.replace_table.item(0, 0).setText("Dash")
        window.replace_table.item(0, 1).setText("Run")
        window.replace_example.setText("Dash_Start")
        save(window, "replacement", (720, 980))
        window.toggle_replace()
        save(window, "workspace-narrow", (520, 660))

        analysis = {"C:/Examples/Character_Phase1.aseprite": [dict(name="idle", repeats=0),
                    dict(name="attck_Start", repeats=0), dict(name="Atack_End", repeats=0),
                    dict(name="Attck", repeats=0), dict(name="Attack", repeats=0),
                    dict(name="Idle_(Loop)", repeats=0)],
                    "C:/Examples/Effects/Character_Phase1.aseprite": [dict(name="Run_(Loop)", repeats=1)]}
        report = m.ReportDialog(window, analysis, m.load_dictionary())
        report.table.setCurrentCell(next(i for i, entry in enumerate(report.entries) if entry.get('suggestions')), 2)
        save(report, "report", (1180, 720))
        save(report, "report-narrow", (700, 660))
        report.close()
        words = m.load_dictionary()
        words.append("ParryStep")
        dictionary = DictionaryDialog(window, words)
        dictionary.search.setText("Parry")
        save(dictionary, "dictionary", (740, 660))
        dictionary.tabs.setCurrentIndex(1)
        dictionary.add_rule("idel", "Idle")
        dictionary.add_rule("damge", "Damage")
        save(dictionary, "typo-rules", (740, 660))
        dictionary.reject()

        split = SplitDialog(window, ["C:/Examples/Character_Phase2.aseprite"], "unused", auto_inspect=False)
        tags = [dict(name=f"Animation_{i:02d}", first=i * 10 + 1, last=(i + 1) * 10,
                     direction=0, repeats=0) for i in range(55)]
        split.records[0] = engine.SplitResult("ready", split.files[0], details=dict(
            bytes=14_820_000, tags=tags, tag_count=55, frame_count=550, sha256_before="synthetic"))
        for col, text in enumerate(("Character_Phase2.aseprite", "14,820,000", "분할 가능", "55", "550")):
            split.file_table.item(0, col).setText(text)
        split.progress_label.setText("읽기 전용 검사 완료")
        split._select_file()
        split.output_count.setValue(3)
        save(split, "split-auto", (1180, 780))
        split.manual_radio.setChecked(True)
        split.tag_table.item(19, 0).setCheckState(Qt.CheckState.Checked)
        split.tag_table.item(39, 0).setCheckState(Qt.CheckState.Checked)
        save(split, "split-manual", (1180, 780))
        split.tag_table.scrollToItem(split.tag_table.item(19, 2))
        save(split, "split-boundary", (1180, 780))
        split.close()
        intro = IntroductionDialog(window)
        save(intro, "introduction", (640, 640))
        intro.reject()
        settings = SettingsDialog(window)
        save(settings, "settings", (620, 480))
        settings.backup.mode.setCurrentIndex(1)
        settings.backup.folder.setText('D:/Aseprite_Backup')
        save(settings, 'backup-settings-editing', (620, 480))
        settings.reject()
        rules = RulesDialog(window)
        save(rules, 'rules-help', (760, 720))
        rules.details.toggle.setChecked(True)
        save(rules, 'rules-technical', (760, 720))
        rules.reject()
        confirmation = SaveConfirmationDialog(window, {'C:/Examples/Character.aseprite':[('idle','Idle',False)]})
        save(confirmation, 'save-confirmation', (660, 420))
        confirmation.reject()
        if probe_installed:
            host = Path(m.DEFAULT_ASEPRITE_PATH)
            if not host.is_file():
                raise RuntimeError('Requested host probe, but Aseprite is not installed at the default path')
            settings = SettingsDialog(window)
            settings.path.setText(str(host))
            settings.check_host()
            deadline = time.monotonic() + 12
            while settings.worker.isRunning() and time.monotonic() < deadline:
                QTest.qWait(10)
            if settings.worker.isRunning():
                settings.worker.wait(12000)
            app.processEvents()
            if settings.probe_state.state != 'success':
                raise RuntimeError(settings.probe_state.text)
            save(settings, 'settings-verified', (620, 720))
            settings.save()
            save(window, 'workspace-verified', (720, 900))
        window.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument('--probe-installed-aseprite', action='store_true')
    args = parser.parse_args()
    capture(args.output, args.probe_installed_aseprite)
