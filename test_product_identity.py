"""Approved identity and focused final-UX tests with isolated user data."""
import hashlib
from pathlib import Path
import runpy
import struct
from types import SimpleNamespace
import unittest

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication, QDialog
import test_ui_refresh as fixtures
import main as m
import split_engine as engine
from split_dialog import SplitDialog
from ui_workspace import IntroductionDialog, SettingsDialog
from ui_feedback import RulesDialog, SaveConfirmationDialog
from ui_theme import ASSETS


class IdentityTests(unittest.TestCase):
    setUp = fixtures.RefreshTests.setUp
    tearDown = fixtures.RefreshTests.tearDown

    def test_display_name_and_storage_identity(self):
        self.assertEqual(m.APP_NAME, 'Aseprite Tag Tools')
        self.assertEqual(m.APP_VERSION, '0.4.0')
        self.assertEqual(self.window.windowTitle(), 'Aseprite Tag Tools v0.4.0')
        self.assertIn(m.APP_NAME, m.format_about_message())
        self.assertEqual(QApplication.applicationDisplayName(), m.APP_NAME)
        self.assertEqual(Path(m.SETTINGS_FILE_PATH).name, 'settings.json')
        self.assertEqual(Path(m.DICT_FILE_PATH).name, 'custom_dictionary.json')
        self.assertEqual(list(self.root.iterdir()), [])

    def test_approved_original_and_multiresolution_icon(self):
        original = ASSETS.parent / 'docs/design-references/product-identity-20261202/approved-icon.png'
        self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),
                         '63481348b80564bc1a197498c94c288f5ee6e859faae854384624a386a4f588d')
        image = QImage(str(original))
        self.assertTrue(image.hasAlphaChannel())
        self.assertEqual(image.pixelColor(0,0).alpha(), 0)
        data = (ASSETS / 'product/aseprite-tag-tools.ico').read_bytes()
        self.assertEqual(struct.unpack_from('<HHH', data), (0, 1, 9))
        sizes = []
        for i in range(9):
            w,h,_,_,planes,bits,length,offset = struct.unpack_from('<BBBBHHII',data,6+16*i)
            w,h = w or 256,h or 256
            sizes.append(w)
            decoded = QImage.fromData(data[offset:offset+length], 'PNG')
            self.assertEqual((decoded.width(),decoded.height()), (w,h))
            self.assertEqual((planes,bits),(1,32))
            self.assertEqual(decoded.pixelColor(0,0).alpha(),0)
        self.assertEqual(sizes, [16,20,24,32,40,48,64,128,256])
        self.assertFalse(QImage(str(ASSETS / 'product/launcher-icon.png')).isNull())

    def test_application_and_dialogs_inherit_product_icon(self):
        self.assertFalse(self.window.windowIcon().isNull())
        for dialog in (IntroductionDialog(self.window), SettingsDialog(self.window),
                       RulesDialog(self.window), SaveConfirmationDialog(self.window, {})):
            self.assertFalse(dialog.windowIcon().isNull())
            dialog.reject()

    def test_exe_icon_contract_without_build(self):
        captured = {}
        def analysis(*a, **k):
            captured['datas'] = k['datas']
            return SimpleNamespace(pure=[],scripts=[],binaries=[],datas=[])
        runpy.run_path(str(ASSETS.parent / 'AsepriteTagMaster.spec'), init_globals={
            'SPECPATH':str(ASSETS.parent),'Analysis':analysis,'PYZ':lambda *a:None,
            'EXE':lambda *a,**k:captured.update(k)})
        self.assertEqual(captured['name'], 'AsepriteTagMaster')
        self.assertEqual(Path(captured['icon']),ASSETS/'product/aseprite-tag-tools.ico')
        self.assertIn((str(ASSETS),'assets'),captured['datas'])

    def test_manual_hides_count_and_preserves_plan(self):
        dialog = SplitDialog(self.window, [str(self.root/'sample.aseprite')], 'unused', auto_inspect=False)
        tags = [dict(name=f'Tag{i}',first=i*10+1,last=(i+1)*10) for i in range(6)]
        dialog.records[0] = engine.SplitResult('ready',dialog.files[0],details=dict(
            bytes=100, tags=tags, tag_count=6, frame_count=60))
        dialog._select_file()
        dialog.output_count.setValue(3)
        self.assertFalse(dialog.auto_count_area.isHidden())
        dialog.manual_radio.setChecked(True)
        dialog.tag_table.item(0,0).setCheckState(Qt.CheckState.Checked)
        dialog.tag_table.item(4,0).setCheckState(Qt.CheckState.Checked)
        self.assertTrue(dialog.auto_count_area.isHidden())
        self.assertEqual(dialog.boundaries(),[1,5])
        dialog.auto_radio.setChecked(True)
        self.assertFalse(dialog.auto_count_area.isHidden())
        self.assertEqual(dialog.output_count.value(),3)
        dialog.manual_radio.setChecked(True)
        self.assertEqual(dialog.boundaries(),[1,5])
        self.assertEqual(list(self.root.iterdir()),[])
        dialog.close()

    def test_help_examples_and_collapsible_technical_details(self):
        dialog = RulesDialog(self.window)
        basic = dialog.browser.toPlainText()
        for example in ('idle → Idle','attack_end → Attack_End','Attck → Attack','Atack → Attack',
                        'Idle(Loop)','원본','분할'):
            self.assertIn(example,basic)
        self.assertNotIn('fuzzy ratio',basic)
        self.assertTrue(dialog.details.content.isHidden())
        dialog.details.toggle.click()
        self.assertFalse(dialog.details.content.isHidden())
        self.assertIn('fuzzy ratio 85',dialog.details.content.toPlainText())
        dialog.details.toggle.click()
        self.assertTrue(dialog.details.content.isHidden())
        dialog.reject()

    def test_confirmation_metrics_and_cancel_write_no_data(self):
        mods = {str(self.root/'a.aseprite'):[('idle','Idle',False)],
                str(self.root/'b.aseprite'):[('run','Run',False),('attck','Attack',False)]}
        dialog = SaveConfirmationDialog(self.window,mods)
        self.assertIn('2개',dialog.file_count.text())
        self.assertIn('3개',dialog.tag_count.text())
        self.assertIn('.aseprite_backup',dialog.location.toPlainText())
        self.assertTrue(dialog.details.content.isHidden())
        dialog.reject()
        self.assertEqual(dialog.result(),QDialog.DialogCode.Rejected)
        self.assertEqual(list(self.root.iterdir()),[])

    def test_compact_settings_keeps_footer_accessible(self):
        dialog = SettingsDialog(self.window)
        dialog.show()
        fixtures.APP.processEvents()
        self.assertLessEqual(dialog.height(),480)
        self.assertTrue(dialog.save_button.isVisible())
        self.assertTrue(dialog.cancel_button.isVisible())
        self.assertTrue(dialog.backup.details.content.isHidden())
        dialog.backup.details.toggle.click()
        self.assertFalse(dialog.backup.details.content.isHidden())
        dialog.reject()


if __name__ == '__main__':
    unittest.main()
