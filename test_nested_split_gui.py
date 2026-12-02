"""UI contract for row identities, blocked boundaries and actual frame plans."""
import os
import unittest

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from split_dialog import SplitDialog
from split_engine import SplitResult
from test_nested_split import EXAMPLES, tags


APP = QApplication.instance() or QApplication([])


class NestedGuiTests(unittest.TestCase):
    def setUp(self):
        self.dialog=SplitDialog(None,['nested.aseprite','other.aseprite'],'unused',auto_inspect=False)
        unordered=tags([EXAMPLES[i] for i in (6,1,0,2,3,4,5)])
        for i in range(2):
            self.dialog.records[i]=SplitResult('ready',self.dialog.files[i],details=dict(
                tags=unordered,bytes=100,frame_count=20,tag_count=7,max_outputs=3))
        self.dialog._select_file()

    def tearDown(self):
        self.dialog.close()

    def test_manual_cut_after_final_list_row_and_selection_roundtrip(self):
        dialog=self.dialog
        dialog.manual_radio.setChecked(True)
        allowed=Qt.ItemFlag.ItemIsEnabled
        self.assertTrue(dialog.tag_table.item(6,0).flags() & allowed)
        self.assertFalse(dialog.tag_table.item(4,0).flags() & allowed)
        self.assertIn('5~11',dialog.tag_table.item(4,0).toolTip())
        dialog.tag_table.item(4,0).setCheckState(Qt.CheckState.Checked)
        dialog.tag_table.item(6,0).setCheckState(Qt.CheckState.Checked)
        self.assertEqual(dialog.boundaries(),[7])
        self.assertEqual(dialog.plan_table.item(0,2).text(),'1~16')
        dialog.file_table.setCurrentCell(1,0)
        self.assertEqual(dialog.boundaries(),[])
        dialog.file_table.setCurrentCell(0,0)
        self.assertEqual(dialog.boundaries(),[7])

    def test_auto_limit_and_sparse_indices(self):
        dialog=self.dialog
        dialog.output_count.setValue(3)
        self.assertIn('최대 출력: 3개',dialog.info_label.text())
        self.assertIn('5~16',dialog.info_label.text())
        self.assertEqual(dialog.plan_table.item(1,1).text(),'2, 4, 5, 6, 7')
        dialog.output_count.setValue(4)
        self.assertIn('최대 3개',dialog.plan_status.text())
        self.assertEqual(dialog.plan_table.rowCount(),0)
        self.assertEqual(dialog.output_count.value(),4)

    def test_full_coverage_tag_disables_manual(self):
        dialog=self.dialog
        for record in dialog.records.values():
            record.details.update(tags=tags([('Full',1,20),*EXAMPLES]),max_outputs=1)
        dialog._select_file()
        self.assertFalse(dialog.manual_radio.isEnabled())
        self.assertFalse(dialog.execute_button.isEnabled())
        self.assertIn('안전한 분할 경계가 없습니다',dialog.plan_status.text())


if __name__=='__main__':
    unittest.main()
