"""Focused second-pass UI tests; original assets and launcher data are untouched."""
import os
import runpy
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QApplication
from PyQt6.QtTest import QTest
import main as m
from ui_workspace import DictionaryDialog, SettingsDialog
from host_status import HostStatus, status_for_path, path_key
from ui_theme import ASSETS, apply_theme, line_icon
import test_ui_refresh as fixtures
from split_dialog import SplitDialog
import split_engine as engine
APP = fixtures.APP


class PolishTests(unittest.TestCase):
    setUp = fixtures.RefreshTests.setUp
    tearDown = fixtures.RefreshTests.tearDown

    def test_bundled_font_icons_and_packaging_without_build(self):
        self.assertIn('Pretendard', APP.property('southpaw_font_family'))
        self.assertTrue((ASSETS / 'fonts' / 'Pretendard-OFL.txt').is_file())
        for name in ('file-plus', 'folder-plus', 'circle-question-mark', 'settings-2', 'trash'):
            self.assertFalse(line_icon(name).isNull(), name)
        captured = {}
        def analysis(*args, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(pure=[], scripts=[], binaries=[], datas=[])
        runpy.run_path(str(Path(__file__).with_name('AsepriteTagMaster.spec')), init_globals={
            'SPECPATH': str(Path(__file__).parent), 'Analysis': analysis, 'PYZ': lambda *a: None,
            'EXE': lambda *a, **k: None})
        self.assertIn((str(ASSETS), 'assets'), captured['datas'])

    def test_font_failure_has_a_safe_fallback(self):
        APP.setProperty('southpaw_theme', False)
        with patch('ui_theme.QFontDatabase.addApplicationFont', return_value=-1):
            apply_theme()
            self.assertTrue(APP.font().family())
        APP.setProperty('southpaw_theme', False)
        apply_theme()

    def test_checkmark_partial_unchecked_and_disabled_have_distinct_pixels(self):
        checkbox = QCheckBox()
        checkbox.resize(28, 28)
        checkbox.show()
        def signature(state, enabled=True):
            checkbox.setEnabled(enabled)
            checkbox.setCheckState(state)
            APP.processEvents()
            image = checkbox.grab().toImage()
            return tuple(image.pixel(x, y) for x in range(image.width()) for y in range(image.height()))
        signatures = [signature(Qt.CheckState.Unchecked), signature(Qt.CheckState.Checked),
                      signature(Qt.CheckState.PartiallyChecked), signature(Qt.CheckState.Unchecked, False)]
        self.assertEqual(len(set(signatures)), 4)
        checkbox.close()

    def test_names_display_does_not_replace_full_path_identity(self):
        paths = [str(self.root / 'Characters' / 'Same.aseprite'), str(self.root / 'Effects' / 'Same.aseprite')]
        self.window.add_files(paths)
        self.assertEqual([self.window.file_list.item(i).text() for i in range(2)], paths)
        self.window.file_list.item(0).setSelected(True)
        self.assertIn('선택 1개', self.window.btn_split.text())
        self.assertEqual(self.window.file_list.item(1).toolTip(), paths[1])

    def test_report_repeat_is_actual_or_explicitly_unknown_and_actions_visible(self):
        analysis = {'C:/Examples/Unit.aseprite': [dict(name='Idle_(Loop)', repeats=7),
                    dict(name='Run_(Loop)'), dict(name='Atack_End', repeats=0)]}
        dialog = m.ReportDialog(self.window, analysis, m.load_dictionary())
        self.assertIn('Repeat: 7 → 1', dialog.table.item(0, 3).text())
        self.assertIn('Repeat: 미확인 → 1', dialog.table.item(1, 3).text())
        self.assertIn('수정 후보 3', dialog.metric_label.text())
        self.assertFalse(dialog.register_word_button.isEnabled())
        dialog.table.setCurrentCell(2, 2)
        self.assertTrue(dialog.register_word_button.isEnabled())
        self.assertTrue(dialog.ignore_word_button.isEnabled())
        dialog.reject()

    def test_dictionary_filters_counts_and_protected_removal(self):
        dialog = DictionaryDialog(self.window, m.load_dictionary() + ['ParryStep'])
        dialog.search.setText('Parry')
        dialog.word_filter.setCurrentText('사용자')
        self.assertIn('검색 결과 1개', dialog.result_count.text())
        dialog.word_filter.setCurrentText('기본')
        self.assertIn('검색 결과 1개', dialog.result_count.text())
        dialog.words.selectAll()
        self.assertFalse(dialog.remove_words_button.isEnabled())
        dialog.reject()

    def test_status_kinds_path_changes_and_stale_generations(self):
        executable = self.root / 'fake.exe'
        executable.write_bytes(b'fixture, never executed')
        self.assertEqual(status_for_path('').state, 'unset')
        self.assertEqual(status_for_path('missing.exe').state, 'missing')
        self.assertEqual(status_for_path(str(executable)).state, 'unverified')
        dialog = SettingsDialog(self.window)
        dialog.path.setText(str(executable))
        generation = dialog.generation
        result = HostStatus(path_key(str(executable)), 'success', 'mock response')
        dialog.receive_probe(result, generation)
        self.assertEqual(dialog.probe_state.state, 'success')
        dialog.path.setText('missing.exe')
        dialog.path.setText(str(executable))
        dialog.receive_probe(result, generation)
        self.assertEqual(dialog.probe_state.state, 'unverified')
        dialog.reject()

    def test_probe_save_main_session_and_cancel_contract(self):
        executable = self.root / 'fake.exe'
        executable.write_bytes(b'fixture, never executed')
        dialog = SettingsDialog(self.window)
        dialog.path.setText(str(executable))
        with patch('subprocess.run', return_value=subprocess.CompletedProcess([], 0, 'Aseprite mock', '')):
            dialog.check_host()
            self.assertFalse(dialog.save_button.isEnabled())
            self.assertFalse(dialog.cancel_button.isEnabled())
            self.assertTrue(dialog.worker.wait(5000))
            APP.processEvents()
        self.assertEqual(dialog.probe_state.state, 'success')
        dialog.save()
        self.assertIn('응답 확인 완료', self.window.host_status.text())
        self.assertNotIn('host', str(m.load_settings()))
        self.assertEqual(SettingsDialog(self.window).probe_state.state, 'success')
        self.window.aseprite_path = 'changed.exe'
        self.window.update_host_status()
        self.assertEqual(self.window._host_state.state, 'missing')

    def test_probe_failure_and_cancel_do_not_change_main(self):
        executable = self.root / 'fake.exe'
        executable.write_bytes(b'fixture, never executed')
        old = self.window.aseprite_path
        dialog = SettingsDialog(self.window)
        dialog.path.setText(str(executable))
        with patch('subprocess.run', return_value=subprocess.CompletedProcess([], 2, '', 'mock failure')):
            dialog.check_host()
            self.assertTrue(dialog.worker.wait(5000))
            APP.processEvents()
        self.assertEqual(dialog.probe_state.state, 'failed')
        dialog.reject()
        self.assertEqual(self.window.aseprite_path, old)
        self.assertFalse(Path(m.SETTINGS_FILE_PATH).exists())

    def test_plan_table_preserves_manual_ranges_and_is_read_only(self):
        dialog = SplitDialog(self.window, [str(self.root / 'sample.aseprite')], 'unused', auto_inspect=False)
        tags = [dict(name=f'Tag{i}', first=i*10+1, last=(i+1)*10) for i in range(55)]
        dialog.records[0] = engine.SplitResult('ready', dialog.files[0], details=dict(
            bytes=12_000_000, tags=tags, frame_count=550, tag_count=55))
        dialog._select_file()
        dialog.manual_radio.setChecked(True)
        for row in (19,39):
            dialog.tag_table.item(row,0).setCheckState(Qt.CheckState.Checked)
        self.assertEqual([dialog.plan_table.item(r,1).text() for r in range(3)], ['1~20','21~40','41~55'])
        self.assertEqual([dialog.plan_table.item(r,2).text() for r in range(3)], ['1~200','201~400','401~550'])
        self.assertTrue(all(dialog.plan_table.item(r,3).text() == '저장 후 확인' for r in range(3)))
        self.assertIn('Tag54', dialog.preview_text.toPlainText())
        self.assertTrue(dialog.tag_table.verticalHeader().isHidden())
        self.assertEqual(list(self.root.iterdir()), [])
        dialog.close()

    def test_failure_status_survives_detail_log_lines(self):
        self.window.set_work_status('일부 저장 실패 · 성공 2개 / 실패 1개', 'warning')
        self.window.log_box.append('stderr\nlast diagnostic detail')
        self.assertIn('일부 저장 실패', self.window.recent_status.text())


if __name__ == '__main__':
    unittest.main()
