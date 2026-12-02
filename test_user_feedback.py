"""Changed count/backup contracts, failure protection and policy audit."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtWidgets import QDialog
import main as m
import backup_policy as backup
import split_engine as engine
from split_dialog import SplitDialog
from ui_feedback import BackupSettingsDialog, SaveConfirmationDialog, RULES_HTML
from ui_workspace import SettingsDialog
from native_caption import set_dark_caption_handle
import test_ui_refresh as fixtures


class FeedbackTests(unittest.TestCase):
    setUp = fixtures.RefreshTests.setUp
    tearDown = fixtures.RefreshTests.tearDown

    def resource(self, folder='assets'):
        parent = self.root / folder
        parent.mkdir(exist_ok=True)
        source = parent / 'same.aseprite'
        source.write_bytes(b'isolated backup test input')
        return source

    def fixed(self):
        root = self.root / 'fixed'
        root.mkdir(exist_ok=True)
        return dict(backup_mode='fixed', backup_folder=str(root))

    def test_backup_default_and_same_names_never_overwrite(self):
        source = self.resource()
        first = Path(backup.create_backup(source, {}))
        second = Path(backup.create_backup(source, {}))
        self.assertNotEqual(first, second)
        self.assertEqual(first.parent.name, '.aseprite_backup')
        self.assertEqual(backup.digest(source), backup.digest(first))
        self.assertEqual(backup.digest(source), backup.digest(second))

    def test_fixed_backups_map_original_folders_and_exclude_only_generated_area(self):
        settings = self.fixed()
        a, b = self.resource('A'), self.resource('B')
        first = Path(backup.create_backup(a, settings))
        second = Path(backup.create_backup(b, settings))
        self.assertNotEqual(first.parent, second.parent)
        self.assertEqual(json.loads((first.parent / '.backup_source.json').read_text())['source_directory'], str(a.parent.resolve()))
        normal = Path(settings['backup_folder']) / 'ordinary.aseprite'
        normal.write_bytes(b'regular asset, not a backup')
        collected = engine.collect_input_files([self.root])
        self.assertIn(str(a), collected)
        self.assertIn(str(b), collected)
        self.assertIn(str(normal), collected)
        self.assertNotIn(str(first), collected)
        self.assertNotIn(str(second), collected)
        self.assertEqual(engine.collect_input_files([first]), [])

    def test_invalid_fixed_root_never_falls_back(self):
        source = self.resource()
        for root in (source, source.parent, self.root / 'missing', Path(self.root.anchor)):
            with self.subTest(root=root), self.assertRaises((OSError, ValueError)):
                backup.create_backup(source, dict(backup_mode='fixed', backup_folder=str(root)))
        self.assertFalse((source.parent / '.aseprite_backup').exists())

    def test_single_tag_outputs_larger_than_old_limit_are_allowed(self):
        from test_split_engine import MockBackend, tags
        source = self.resource()
        result = engine.split_file(source, backend=MockBackend(tags(2), bytes_per_tag=11_000_000),
                                   output_count=2, output_dir=self.root/'large_split')
        self.assertEqual(result.status, 'auto_success', result)
        self.assertEqual([o['bytes'] for o in result.outputs], [11_000_000,11_000_000])

    def test_backup_failure_blocks_lua_and_preserves_source(self):
        source = self.resource()
        digest = backup.digest(source)
        for failure in (PermissionError('no write'), OSError('copy failed'), ValueError('bad mapping')):
            with self.subTest(failure=failure), patch.object(backup, 'create_backup', side_effect=failure), patch.object(m, 'run_aseprite_command') as cli:
                with self.assertRaisesRegex(Exception, '백업 실패'):
                    m.ApplyThread({}, 'unused', backup_settings=self.fixed()).apply_to_file(str(source), [('A','B',False)])
                cli.assert_not_called()
        self.assertEqual(backup.digest(source), digest)

    def test_backup_hash_mismatch_is_not_published(self):
        source = self.resource()
        real = backup.digest
        with patch.object(backup, 'digest', side_effect=lambda p: 'bad' if str(p).endswith('.partial') else real(p)):
            with self.assertRaisesRegex(OSError, 'SHA-256'):
                backup.create_backup(source, {})
        self.assertFalse(list((source.parent / '.aseprite_backup').glob('*.aseprite')))

    def test_settings_persist_cancel_and_confirmation_actual_location(self):
        source = self.resource()
        settings = self.fixed()
        dialog = BackupSettingsDialog(self.window, [source])
        dialog.options.mode.setCurrentIndex(1)
        dialog.options.folder.setText(settings['backup_folder'])
        dialog.reject()
        self.assertNotIn('backup_mode', m.load_settings())
        dialog = BackupSettingsDialog(self.window, [source])
        dialog.options.mode.setCurrentIndex(1)
        dialog.options.folder.setText(settings['backup_folder'])
        dialog.save()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        restarted = m.MainWindow()
        view = SettingsDialog(restarted)
        self.assertEqual(view.backup.mode.currentData(), 'fixed')
        self.assertEqual(view.backup.folder.text(), settings['backup_folder'])
        confirmation = SaveConfirmationDialog(self.window, {str(source): [('A','B',False)]})
        self.assertIn(str(backup.backup_directory(source, settings)), confirmation.location.toPlainText())
        self.assertIn('원본', RULES_HTML)
        confirmation.reject()
        view.reject()
        restarted.close()

    def test_auto_count_is_not_changed_for_other_file_and_worker_receives_it(self):
        from test_split_gui import ready, clicked, wait_dialog
        from PyQt6.QtWidgets import QMessageBox
        a, b = self.resource('A'), self.resource('B')
        dialog = SplitDialog(self.window, [a,b], 'unused', auto_inspect=False)
        dialog.records = {0:ready(a, 4),1:ready(b,2)}
        dialog._select_file()
        dialog.output_count.setValue(3)
        dialog.file_table.selectRow(1)
        self.assertEqual(dialog.output_count.value(), 3)
        self.assertIn('출력 3개', dialog.plan_status.text())
        with patch.object(QMessageBox,'exec',return_value=0), patch.object(QMessageBox,'clickedButton',new=clicked(True)), patch(
                'split_dialog.engine.split_file', side_effect=lambda path,*a,**k: engine.SplitResult('invalid_output_count',str(path))) as split:
            dialog.execute()
            wait_dialog(dialog)
        self.assertEqual(split.call_count, 2)
        self.assertTrue(all(call.kwargs['output_count'] == 3 for call in split.call_args_list))
        dialog.close()

    def test_caption_fallback_does_not_change_window_flags(self):
        calls=[]
        def setter(hwnd, attr, ptr, size):
            calls.append(attr)
            return 1 if attr == 20 else 0
        self.assertTrue(set_dark_caption_handle(123, setter))
        self.assertEqual(calls[:2], [20,19])
        self.assertFalse(set_dark_caption_handle(123, lambda *args:1))

    def test_existing_correction_policy_audit(self):
        expected = {'idle':'Idle','attack_end':'Attack_End','Attack__End':'Attack_End',
                    'attackEnd':'AttackEnd','attack01':'Attack01','Idle(Loop)':'Idle_(Loop)',
                    'Idle_loop':'Idle_Loop','backt':'Backt','mutantl':'Mutantl','deactive':'Deactive',
                    'ultskill':'Ultskill','colorchange':'Colorchange'}
        for original, target in expected.items():
            with self.subTest(original=original):
                self.assertEqual(m.format_tag_name(original,m.DEFAULT_DICTIONARY)[0], target)
        self.assertFalse(m.format_tag_name('Idle_loop',m.DEFAULT_DICTIONARY)[1])
        self.assertTrue(m.format_tag_name('Idle(Loop)',m.DEFAULT_DICTIONARY)[1])


def integration(sample, executable):
    before = backup.digest(sample)
    with tempfile.TemporaryDirectory(prefix='atm_feedback_real_') as temp:
        root = Path(temp)
        source = root / 'sample.aseprite'
        shutil.copy2(sample, source)
        info = engine.inspect_file(source,executable)
        assert info.status == 'ready', info
        plan = engine.preview_plan(source,info.details['tags'],info.details['frame_count'],output_count=3)
        automatic = engine.split_file(source,executable,output_count=3,output_dir=root/'auto_split')
        assert automatic.status == 'auto_success',automatic
        assert [o['tag_range'] for o in automatic.outputs] == [o['tag_range'] for o in plan['files']]
        manual = engine.split_file(source,executable,mode='manual',boundaries=[1,20,54],output_dir=root/'manual_split')
        assert manual.status == 'manual_success',manual
        assert len(manual.outputs) == 4
        assert all(all(o['verification'].values()) for r in (automatic,manual) for o in r.outputs)
        assert engine.split_file(source,executable,output_dir=root/'auto_split').status == 'output_conflict'
        insufficient = engine.split_file(automatic.outputs[0]['path'],executable,output_count=21,output_dir=root/'insufficient')
        assert insufficient.status == 'invalid_output_count' and not (root/'insufficient').exists()
        fixed = root/'backups'
        fixed.mkdir()
        paths=[]
        for name in ('A','B'):
            folder=root/name
            folder.mkdir()
            copy=folder/'same.aseprite'
            shutil.copy2(sample,copy)
            result=m.ApplyThread({},executable,backup_settings=dict(backup_mode='fixed',backup_folder=str(fixed))).apply_to_file(
                str(copy), [('Turn','Turn_Feedback',False),('Recovery','Recovery_(Loop)',True)])
            assert result['backup_verified'] and result['save_verified']
            assert backup.digest(result['backup_path']) == before
            paths.append(Path(result['backup_path']))
        assert paths[0].parent != paths[1].parent
        assert all(str(p) not in engine.collect_input_files([root]) for p in paths)
        assert backup.digest(source)==before and backup.digest(sample)==before
        print(json.dumps(dict(auto_bytes=[o['bytes'] for o in automatic.outputs],manual_bytes=[o['bytes'] for o in manual.outputs],
              auto_tag_ranges=[o['tag_range'] for o in automatic.outputs],fixed_backups_verified=2,save_verified=2,
              original_sha256=before,original_unchanged=True),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--integration',action='store_true')
    parser.add_argument('--sample')
    parser.add_argument('--aseprite',default=m.DEFAULT_ASEPRITE_PATH)
    args, rest=parser.parse_known_args()
    result=unittest.main(argv=[__file__,*rest],exit=False)
    if not result.result.wasSuccessful():
        raise SystemExit(1)
    if args.integration:
        integration(args.sample,args.aseprite)
