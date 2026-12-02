import unittest
import os
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtWidgets import QDialog, QPushButton
import main as m
import split_engine as engine
from split_diagnostics import inspection_reason
from ui_feedback import RulesDialog, SaveConfirmationDialog
from ui_workspace import SettingsDialog
import test_ui_refresh as fixtures


class CleanupTests(unittest.TestCase):
    setUp = fixtures.RefreshTests.setUp
    tearDown = fixtures.RefreshTests.tearDown

    def test_empty_viewport_and_only_settings_has_dictionary(self):
        window = self.window
        window.show()
        fixtures.APP.processEvents()
        self.assertIs(window.empty_hint.parent(), window.file_list.viewport())
        self.assertTrue(window.empty_hint.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents))
        self.assertTrue(window.empty_hint.isVisible())
        self.assertFalse(window.remove_files_button.isEnabled())
        self.assertFalse(any('사전' in b.text() for b in window.findChildren(QPushButton)))
        settings = SettingsDialog(window)
        self.assertTrue(any('사전' in b.text() for b in settings.findChildren(QPushButton)))
        settings.reject()
        window.add_files([str(self.root/'asset.aseprite')])
        self.assertTrue(window.empty_hint.isHidden())
        window.file_list.item(0).setSelected(True)
        self.assertTrue(window.remove_files_button.isEnabled())
        window.remove_files_button.click()
        self.assertTrue(window.empty_hint.isVisible())

    def test_job_mode_defaults_local_and_fixed_never_falls_back(self):
        fixed = self.root/'backup'
        fixed.mkdir()
        legacy = dict(backup_mode='fixed', backup_folder=str(fixed), preserved=True)
        m.save_settings(legacy)
        original = str(self.root/'asset.aseprite')
        dialog = SaveConfirmationDialog(self.window,{original:[('idle','Idle',False)]})
        self.assertTrue(dialog.local.isChecked())
        self.assertIn(os.path.normcase(str(self.root/'.aseprite_backup')),os.path.normcase(dialog.location.toPlainText()))
        dialog.fixed.click()
        self.assertIn(os.path.normcase(str(fixed/'.aseprite_backup')),os.path.normcase(dialog.location.toPlainText()))
        dialog.confirm()
        self.assertEqual(dialog.result(),QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.selected_settings['backup_mode'],'fixed')
        self.assertEqual(m.load_settings(),legacy)
        dialog = SaveConfirmationDialog(self.window,{original:[('idle','Idle',False)]})
        dialog.fixed.click()
        fixed.rmdir()
        dialog.confirm()
        self.assertIsNone(dialog.selected_settings)
        self.assertTrue(dialog.fixed.isChecked())
        self.assertNotEqual(dialog.result(),QDialog.DialogCode.Accepted)
        self.assertFalse(Path(original).exists())
        self.assertEqual(m.load_settings(),legacy)

    def test_confirmed_mode_reaches_worker_without_rereading_settings(self):
        mods = {str(self.root/'asset.aseprite'):[('idle','Idle',False)]}
        scoped = dict(backup_mode='local')
        self.window.analysis_failures = []
        with patch('main.ReportDialog') as report, patch.object(self.window,'apply_modifications') as apply:
            report.return_value.exec.return_value = QDialog.DialogCode.Accepted
            report.return_value.modifications_to_apply = mods
            report.return_value.backup_settings = scoped
            self.window.show_report({next(iter(mods)):[dict(name='idle',repeats=0)]})
        apply.assert_called_once_with(mods,scoped)

    def test_help_topics_stay_in_the_same_dialog(self):
        dialog = RulesDialog(self.window)
        self.assertEqual(dialog.pages.currentIndex(),0)
        for i, phrase in enumerate(('Attack_End','Dash_Start','태그 중간')):
            dialog.topic_buttons[i].click()
            self.assertEqual(dialog.pages.currentIndex(),1)
            self.assertIn(phrase,dialog.content.plain_text())
            self.assertEqual(dialog.findChildren(QDialog),[])
            dialog.back_button.click()
            self.assertEqual(dialog.pages.currentIndex(),0)

    def test_structure_diagnostics_distinguish_detected_ranges(self):
        cases = (
            ([('Parent',1,9),('Child',3,5)],'겹칩니다','Child','3~5'),
            ([('A',1,2),('Later',3,6),('Earlier',1,2)],'순서','Earlier','1~2'),
            ([('A',1,2),('B',4,9)],'포함되지','3',''),
            ([('A',1,7)],'포함되지','8~9',''),
        )
        for tags, headline, key, span in cases:
            with self.subTest(tags=tags), self.assertRaises(engine.SplitFailure) as failure:
                engine.validate_tags(9,[dict(name=n,first=a,last=b) for n,a,b in tags])
            exc = failure.exception
            reason = inspection_reason(engine.SplitResult(exc.status,'sample',str(exc),details=exc.details))
            for value in (headline,key,span):
                self.assertIn(value,reason)
        for message, details, expected in (
                ('Unverified Aseprite chunk',dict(chunk='2022',frame=2),'0x2022'),
                ('Linked or tilemap Cel is unsupported',dict(cel_type=1,frame=3,layer=0),'연결 셀'),
                ('Group, reference or special layer is unsupported',dict(layer_type=1,layer_name='FX'),'FX'),
                ('Animated palettes are unsupported',dict(frame=5),'팔레트')):
            self.assertIn(expected,inspection_reason(engine.SplitResult('unsupported_structure','sample',message,details=details)))

    def test_file_list_scrollbar_is_outside_viewport(self):
        self.window.resize(520,480)
        self.window.add_files([str(self.root/f'{i}.aseprite') for i in range(30)])
        self.window.show()
        fixtures.APP.processEvents()
        view = self.window.file_list.viewport()
        bar = self.window.file_list.verticalScrollBar()
        self.assertTrue(bar.isVisible())
        self.assertLessEqual(view.mapToGlobal(QPoint(view.width(),0)).x(),bar.mapToGlobal(QPoint()).x())


if __name__ == '__main__':
    unittest.main()
