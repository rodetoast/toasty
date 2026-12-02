"""Exercise actual row buttons and dialog controls without modifying asset files."""
import unittest
from pathlib import Path
from unittest.mock import patch

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QDialog

import main as m
import test_ui_refresh as fixtures
from ui_review_decision import DecisionDialog


class DecisionUxTests(unittest.TestCase):
    setUp = fixtures.RefreshTests.setUp
    tearDown = fixtures.RefreshTests.tearDown

    def report(self, *tags):
        return m.ReportDialog(self.window, {'C:/Example/Training.aseprite': [
            dict(name=name,repeats=0) for name in tags]},m.load_dictionary())

    def use_popup(self, button, choice, *, bulk=False, action=None, accept=True, term=None):
        def interact(popup):
            if term is not None:
                popup.term.setCurrentIndex(popup.term.findData(term))
            popup.group.button(popup.choices.index(choice)).click()
            if bulk:
                self.assertTrue(popup.same.isEnabled())
                popup.same.setChecked(True)
            if action:
                getattr(popup,action).setChecked(True)
            if accept:
                popup.confirm.click()
            else:
                popup.reject()
            return popup.result()
        with patch.object(DecisionDialog,'exec',new=interact):
            button.click()

    def test_cancel_and_state_reopen_without_saving(self):
        report = self.report('Deactive')
        report.show()
        self.assertIn('1개',report.notice_text.text())
        self.assertEqual(report.decision_buttons[0].property('decisionState'),'pending')
        self.use_popup(report.first_decision,'Inactive',accept=False)
        self.assertTrue(report.entries[0]['pending'])
        self.use_popup(report.decision_buttons[0],'')
        self.assertEqual(report.decision_buttons[0].property('decisionState'),'keep')
        self.assertTrue(report.decision_notice.isHidden())
        self.assertFalse(report.btn_apply.isEnabled())
        reopened = DecisionDialog(report,report.entries[0])
        self.assertEqual(reopened.current_choice(),'')
        reopened.reject()
        self.use_popup(report.decision_buttons[0],'Deactivate')
        self.assertEqual(report.decision_buttons[0].property('decisionState'),'change')
        self.assertEqual(report.entries[0]['new_name'],'Deactivate')
        self.use_popup(report.decision_buttons[0],'skip')
        self.assertEqual(report.decision_buttons[0].property('decisionState'),'skip')
        self.assertFalse(report.btn_apply.isEnabled())
        self.assertEqual(list(self.root.iterdir()),[])
        report.close()

    def test_bulk_hits_only_matching_unconfirmed_and_collision_stays_blocked(self):
        report = self.report('Ultskill_A','Ultskill_B','Ultskill_C','UltSkill_B','Colorchange')
        self.use_popup(report.decision_buttons[0],'')
        self.use_popup(report.decision_buttons[1],'UltSkill',bulk=True)
        self.assertEqual(report.entries[0]['new_name'],'Ultskill_A')
        self.assertEqual(report.decision_buttons[0].property('decisionState'),'keep')
        self.assertEqual(report.decision_buttons[1].property('decisionState'),'blocked')
        self.assertEqual(report.entries[2]['new_name'],'UltSkill_C')
        self.assertTrue(report.entries[3]['pending'])
        report.toggle_all(Qt.CheckState.Checked.value)
        self.assertFalse(report.checkboxes[1]['checkbox'].isChecked())
        self.assertFalse(report.checkboxes[3]['checkbox'].isChecked())
        report.close()

    def test_fuzzy_keep_and_global_ignore_are_distinct(self):
        report = self.report('Atack_End','Atack_Start')
        self.assertEqual(report.decision_buttons[0].text(),'오타인지 확인하기')
        report.toggle_all(Qt.CheckState.Checked.value)
        self.assertFalse(report.btn_apply.isEnabled())
        popup = DecisionDialog(report,report.entries[0])
        self.assertFalse(popup.confirm.isEnabled())
        popup.group.button(popup.choices.index('Attack')).click()
        self.assertEqual(popup.preview.text(),'Attack_End')
        self.assertIn('+1개',popup.same.text())
        popup.reject()
        self.use_popup(report.decision_buttons[0],'')
        self.assertEqual(report.entries[0]['new_name'],'Atack_End')
        self.assertEqual(report.decision_buttons[0].property('decisionState'),'keep')
        self.assertTrue(report.entries[1]['pending'])
        self.use_popup(report.decision_buttons[1],'',action='ignore')
        self.assertFalse(report.entries)
        self.assertFalse(Path(m.DICT_FILE_PATH).exists())
        report.close()

    def test_registration_requires_second_confirmation(self):
        report = self.report('Atack_End')
        with patch.object(m.QMessageBox,'question',return_value=m.QMessageBox.StandardButton.No):
            self.use_popup(report.decision_buttons[0],'',action='register')
        self.assertTrue(report.entries[0]['pending'])
        self.assertFalse(Path(m.DICT_FILE_PATH).exists())
        with patch.object(m.QMessageBox,'question',return_value=m.QMessageBox.StandardButton.Yes):
            self.use_popup(report.decision_buttons[0],'',action='register')
        self.assertIn('Atack',m.load_dictionary())
        self.assertFalse(report.entries)
        report.close()

    def test_mixed_row_all_terms_then_save_proceeds_through_confirmation(self):
        report = self.report('Atack_Colorchange_(Loop)')
        self.use_popup(report.decision_buttons[0],'Attack',term='fuzzy:atack')
        self.assertTrue(report.entries[0]['pending'])
        self.assertFalse(report.btn_apply.isEnabled())
        self.use_popup(report.decision_buttons[0],'')
        self.assertEqual(report.entries[0]['new_name'],'Attack_Colorchange_(Loop)')
        with patch('ui_feedback.SaveConfirmationDialog') as confirmation:
            confirmation.return_value.exec.return_value = QDialog.DialogCode.Rejected
            report.confirm_and_accept()
        self.assertEqual(next(iter(report.modifications_to_apply.values())),
                         [('Atack_Colorchange_(Loop)','Attack_Colorchange_(Loop)',True)])
        self.assertEqual(list(self.root.iterdir()),[])
        report.close()

    def test_compact_workspace_keeps_toolbar_and_footer_accessible(self):
        window = self.window
        window.show()
        fixtures.APP.processEvents()
        self.assertLessEqual(window.width(),440)
        self.assertLessEqual(window.height(),760)
        initial_width = window.width()
        window.add_files([str(self.root/f'sample{i}.aseprite') for i in range(30)])
        fixtures.APP.processEvents()
        self.assertGreater(window.file_list.verticalScrollBar().maximum(),0)
        self.assertLessEqual(window.file_list.height(),300)
        window.toggle_replace()
        window.toggle_log()
        window.resize(410,500)
        QTest.qWait(30)
        for widget in (window.btn_analyze,window.btn_split):
            self.assertTrue(window.rect().contains(widget.mapTo(window,widget.rect().bottomRight())))
        report=self.report('Deactive')
        if report.screen().availableGeometry().width() > initial_width + 40:
            self.assertGreater(report.width(),initial_width)
        else:
            self.assertEqual(report.width(),initial_width)
        report.close()

    def test_keyboard_confirms_only_after_choice(self):
        report = self.report('Ultskill')
        popup = DecisionDialog(report,report.entries[0])
        popup.show()
        self.assertFalse(popup.confirm.isEnabled())
        choice = popup.group.button(1)
        choice.setFocus()
        QTest.keyClick(choice,Qt.Key.Key_Space)
        self.assertTrue(popup.confirm.isEnabled())
        popup.confirm.setFocus()
        QTest.keyClick(popup.confirm,Qt.Key.Key_Space)
        self.assertEqual(popup.result(),QDialog.DialogCode.Accepted)
        self.assertTrue(report.entries[0]['pending'])  # only the owning report commits
        report.close()


if __name__=='__main__':
    unittest.main()
