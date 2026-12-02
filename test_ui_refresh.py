"""Isolated UI and lexicon regression; never opens or changes production assets."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox
from PyQt6.QtTest import QTest

import main as m
from dictionary_rules import WordDictionary, validate_typo_rules
from ui_workspace import DictionaryDialog, SettingsDialog, IntroductionDialog
from split_dialog import SplitDialog
import split_engine as engine

APP = QApplication.instance() or QApplication([])


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="atm_refresh_")
        self.root = Path(self.temp.name)
        self.paths = patch.multiple(m, DICT_FILE_PATH=str(self.root / "custom_dictionary.json"),
                                    SETTINGS_FILE_PATH=str(self.root / "settings.json"),
                                    LOG_FILE_PATH=str(self.root / "error.log"))
        self.paths.start()
        self.window = m.MainWindow()

    def tearDown(self):
        self.window.close()
        self.paths.stop()
        self.temp.cleanup()

    def test_source_and_data_contract(self):
        self.assertEqual(m.APP_VERSION, "0.4.0")
        self.assertFalse(hasattr(engine, 'MAX_FILE_SIZE'))
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertFalse(self.window.btn_analyze.isEnabled())
        self.assertFalse(self.window.btn_split.isEnabled())
        self.window.add_files([str(self.root / "a.aseprite"), str(self.root / "a.aseprite")])
        self.assertEqual(self.window.file_list.count(), 1)
        self.window.file_list.item(0).setSelected(True)
        self.assertIn("선택 1개", self.window.file_counts.text())
        self.assertTrue(self.window.btn_split.isEnabled())
        self.window.remove_selected_files()
        self.assertFalse(self.window.btn_split.isEnabled())

    def test_rules_reject_normal_duplicates_chains_cycles_and_bad_types(self):
        invalid = [[("Wing", "Swing")], [("Idel", "Idle"), ("IDEL", "Idle")],
                   [("Idel", "Damge"), ("Damge", "Damage")],
                   [("Idel", "Damge"), ("Damge", "Idel")], [("attck", "Idle")],
                   [("Idel_1", "Idle")], [("Idel", {})]]
        for pairs in invalid:
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                validate_typo_rules(pairs, m.DEFAULT_DICTIONARY, m.DEFAULT_TYPO_CORRECTIONS)

    def test_persistent_rule_priority_normal_protection_and_legacy_data(self):
        settings = {"aseprite_path": "existing.exe", "other_feature": {"keep": True}}
        Path(m.SETTINGS_FILE_PATH).write_text(json.dumps(settings), encoding="utf-8")
        m.save_lexicon(m.DEFAULT_DICTIONARY + ["CustomWord"], {"idel": "Idle", "damge": "Damage"})
        words = m.load_dictionary()
        self.assertIsInstance(json.loads(Path(m.DICT_FILE_PATH).read_text()), list)
        self.assertEqual(m.load_settings()["other_feature"], {"keep": True})
        self.assertEqual(m.format_tag_name("idel_End", words), ("Idle_End", False, True))
        self.assertEqual(m.format_tag_name("damge", words), ("Damage", False, True))
        self.assertEqual(m.format_tag_name("wing", words), ("Wing", False, False))
        self.assertEqual(m.format_tag_name("attck", words), ("Attack", False, True))
        self.assertEqual(m.correct_spelling("idel", WordDictionary(["Idel", "Idle"], {"idel": "Idle"})), ("Idel", False))

    def test_failed_lexicon_save_rolls_back_and_cancel_writes_nothing(self):
        m.save_lexicon(m.DEFAULT_DICTIONARY, {})
        before = Path(m.DICT_FILE_PATH).read_bytes()
        real_replace = os.replace
        def fail_second(source, destination):
            if destination == m.SETTINGS_FILE_PATH:
                raise PermissionError("injected settings failure")
            return real_replace(source, destination)
        with patch.object(m.os, "replace", side_effect=fail_second), self.assertRaises(OSError):
            m.save_lexicon(m.DEFAULT_DICTIONARY + ["NewWord"], {})
        self.assertEqual(Path(m.DICT_FILE_PATH).read_bytes(), before)
        dialog = DictionaryDialog(self.window, m.load_dictionary())
        dialog.new_word.setText("NeverSaved")
        dialog.add_word()
        dialog.reject()
        self.assertEqual(Path(m.DICT_FILE_PATH).read_bytes(), before)

    def test_dictionary_defaults_protected_search_and_rule_save(self):
        dialog = DictionaryDialog(self.window, m.load_dictionary())
        dialog.search.setText("Wing")
        visible = [dialog.words.item(r, 0).text() for r in range(dialog.words.rowCount()) if not dialog.words.isRowHidden(r)]
        self.assertIn("Wing", visible)
        dialog.words.selectAll()
        dialog.remove_words()
        self.assertIn("Wing", dialog.current_dict)
        dialog.add_rule("idel", "Idle")
        dialog.save_and_accept()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(m.load_settings()["typo_corrections"], {"idel": "Idle"})

    def report(self):
        analysis = {"C:/Examples/Character.aseprite": [dict(name="Attck", repeats=0),
                    dict(name="Attack", repeats=0), dict(name="Atack_End", repeats=0),
                    dict(name="idle", repeats=0)]}
        return m.ReportDialog(self.window, analysis, m.load_dictionary())

    def test_report_readonly_selection_sync_collision_and_fuzzy(self):
        dialog = self.report()
        self.assertEqual(dialog.table.editTriggers(), dialog.table.EditTrigger.NoEditTriggers)
        collision = next(i for i in dialog.checkboxes if i['is_collision'])
        self.assertFalse(collision['checkbox'].isEnabled())
        fuzzy = next(i for i in dialog.checkboxes if m.FUZZY_SUGGESTION_ISSUE in i['issues'])
        self.assertFalse(fuzzy['checkbox'].isChecked())
        dialog.toggle_all(Qt.CheckState.Checked.value)
        self.assertFalse(collision['checkbox'].isChecked())
        self.assertFalse(fuzzy['checkbox'].isChecked())
        self.assertFalse(fuzzy['checkbox'].isEnabled())
        self.assertEqual(dialog.chk_all.checkState(), Qt.CheckState.Checked)
        self.assertIn("적용 예정:", dialog.selection_label.text())
        dialog.reject()

    def test_report_registers_actual_suggestion_word_and_rechecks(self):
        dialog = self.report()
        row = next(i for i, e in enumerate(dialog.entries) if e['suggestions'])
        self.assertEqual(dialog.entries[row]['suggestions'][0]['word'], 'Atack')
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes):
            self.assertTrue(dialog.apply_lexicon_decision('Atack','register'))
            dialog.refresh_entries()
        words = json.loads(Path(m.DICT_FILE_PATH).read_text())
        self.assertIn('Atack', words)
        self.assertNotIn('Atack_End', words)
        self.assertFalse(any(m.FUZZY_SUGGESTION_ISSUE in e['issues'] for e in dialog.entries))
        self.assertTrue(all(not i['checkbox'].isChecked() for i in dialog.checkboxes if i['is_collision']))
        dialog.reject()

    def test_batch_click_from_unchecked_selects_and_keeps_collision_blocked(self):
        dialog = self.report()
        dialog.show()
        dialog.toggle_all(Qt.CheckState.Unchecked.value)
        APP.processEvents()
        QTest.mouseClick(dialog.chk_all, Qt.MouseButton.LeftButton, pos=QPoint(10, dialog.chk_all.height() // 2))
        self.assertTrue(all(i['checkbox'].isChecked() for i in dialog.checkboxes if i['applicable']))
        self.assertFalse(any(i['checkbox'].isChecked() for i in dialog.checkboxes if not i['applicable']))
        self.assertTrue(all(not i['checkbox'].isChecked() for i in dialog.checkboxes if i['is_collision']))
        dialog.table.setCurrentCell(0, 2)
        dialog.copy_selection()
        self.assertTrue(APP.clipboard().text())
        dialog.reject()

    def test_small_supported_file_manual_is_available(self):
        dialog = SplitDialog(self.window, [str(self.root / 'small.aseprite')], 'unused', auto_inspect=False)
        dialog.records[0] = engine.SplitResult('ready', dialog.files[0], details=dict(
            bytes=100, tags=[dict(name='A',first=1,last=1),dict(name='B',first=2,last=2)], tag_count=2, frame_count=2))
        dialog._select_file()
        self.assertTrue(dialog.manual_radio.isEnabled())
        self.assertTrue(dialog.execute_button.isEnabled())
        self.assertIn('용량 제한 없음', dialog.info_label.text())
        dialog.close()

    def test_compact_workspace_keeps_actions_visible_when_panels_open(self):
        self.window.show()
        self.window.replace_panel.show()
        self.window.log_box.show()
        self.window.resize(520, 480)
        APP.processEvents()
        self.assertLessEqual(self.window.height(), 480)
        for widget in (self.window.btn_analyze, self.window.btn_split, self.window.log_toggle):
            self.assertTrue(self.window.rect().contains(widget.mapTo(self.window, widget.rect().bottomRight())))

    def test_report_ignore_is_session_only_and_does_not_save(self):
        dialog = self.report()
        row = next(i for i, e in enumerate(dialog.entries) if e['suggestions'])
        self.assertTrue(dialog.apply_lexicon_decision('Atack','ignore'))
        dialog.refresh_entries()
        self.assertFalse(any(m.FUZZY_SUGGESTION_ISSUE in e['issues'] for e in dialog.entries))
        self.assertFalse(Path(m.SETTINGS_FILE_PATH).exists())
        self.assertFalse(Path(m.DICT_FILE_PATH).exists())
        self.assertEqual(m.correct_spelling('Atack', m.load_dictionary())[0], 'Attack')
        dialog.reject()

    def test_replace_preview_uses_existing_order_and_duplicate_policy(self):
        self.window.replace_table.item(0, 0).setText("Dash")
        self.window.replace_table.item(0, 1).setText("Run")
        self.window.add_replace_row()
        self.window.replace_table.item(1, 0).setText("Run")
        self.window.replace_table.item(1, 1).setText("Idle")
        self.assertFalse(hasattr(self.window, "replace_example"))
        self.assertIn("연쇄 치환", self.window.replace_preview.text())
        self.assertEqual(self.window.get_replace_pairs(), [("Dash", "Run"), ("Run", "Idle")])

    def test_settings_cancel_and_host_probe_worker(self):
        dialog = SettingsDialog(self.window)
        with patch('subprocess.run') as run:
            run.return_value.returncode = 0
            run.return_value.stdout = "Aseprite test"
            dialog.check_host()
            self.assertFalse(dialog.check.isEnabled())
            dialog.reject()
            self.assertNotEqual(dialog.result(), QDialog.DialogCode.Accepted)
            self.assertTrue(dialog.worker.wait(5000))
            APP.processEvents()
            self.assertIn("실행 확인:", dialog.status.text())
        dialog.reject()
        self.assertFalse(Path(m.SETTINGS_FILE_PATH).exists())


if __name__ == '__main__':
    unittest.main()
