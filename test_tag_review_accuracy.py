"""Synthetic examples only. Never read or modify company animation assets."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from ui_review_decision import DecisionDialog

import main as m
import test_ui_refresh as fixtures


EXAMPLES = (
    ('Backt', 'Back'), ('Mutantl', 'Mutant'), ('_attack__02b_', '_Attack__02b_'),
    ('backt007b', 'Back007b'), ('npc_02a_hp001', 'NPC_02a_HP001'),
    ('State2DX_0007B', 'State2DX_0007B'), ('FireAoE03', 'FireAoE03'),
    ('TwinStrike__Rightward', 'TwinStrike__Rightward'), ('powerwave', 'PowerWave'),
    ('Xylophira', 'Xylophira'), ('XYZ', 'XYZ'), ('attack-v2.03+α', 'attack-v2.03+α'),
    ('Idle(Loop)', 'Idle_(Loop)'), ('Idle_loop', 'Idle_Loop'),
)


class ReviewAccuracyTests(unittest.TestCase):
    setUp = fixtures.RefreshTests.setUp
    tearDown = fixtures.RefreshTests.tearDown

    def report(self, *names):
        return m.ReportDialog(self.window, {'C:/Example/Training.aseprite':[
            dict(name=name,repeats=0) for name in names]}, m.load_dictionary())

    def choose(self, dialog, value, term=None, bulk=False):
        entry = dialog.entries[dialog.table.currentRow()]
        term = term or next(iter(entry['decision_terms']))
        dialog.commit_decision(entry, term, value, bulk=bulk)

    def test_all_requested_words_and_casefold_uniqueness(self):
        expected = '''Assist Dual Extra Leader Chivalry Just Strike Diagonal Horizontal Leftward
            Rightward Rotate Rotation Spin Clockwise Counterclockwise Sprint Retreat Advance Strafe Leap
            Animation Motion Frame Pose Keyframe Charge Charged Kick Punch Bash Damage Damaged Injured
            Death Hurt Inactive Defense Defence Defend Reflect Absorb Scythe Katana Rapier Greatsword
            Crossbow Electric Blizzard Tornado Earthquake Shockwave Cyclone Eruption Transform
            Transformation Awaken Awakening Finger Palm Fist Elbow Heel Claw Jaw Prepare Preparation
            Recoil Ult HP MP UI NPC AoE ATK DEF'''.split()
        self.assertTrue(set(expected) <= set(m.DEFAULT_DICTIONARY))
        folded = [w.casefold() for w in m.DEFAULT_DICTIONARY]
        self.assertEqual(len(folded),len(set(folded)))
        self.assertFalse(set(folded) & m.LEGACY_TYPO_WORDS)
        for word in expected:
            self.assertEqual(m.format_tag_name(word,m.load_dictionary())[0],word)

    def test_identifier_shape_opaque_names_and_loop(self):
        lexicon = m.load_dictionary()
        for source, expected in EXAMPLES:
            with self.subTest(source=source):
                self.assertEqual(m.format_tag_name(source,lexicon)[0],expected)
        self.assertEqual(m.build_report_entries({'x.ase':[dict(name='Xylophira',repeats=0)]},lexicon), [])
        with patch('main.wordninja.split', return_value=['dark','myrra']):
            self.assertEqual(m.format_tag_name('darkmyrra',lexicon)[0],'Darkmyrra')

    def test_legacy_json_preserves_other_words_and_dormant_rule_data(self):
        source = Path(m.DICT_FILE_PATH)
        source.write_text(json.dumps([' bAcKt ','Mutantl','PracticeName','dUaL']),encoding='utf-8')
        settings = dict(typo_corrections={'idel':'Idle','backt':'Front','dual':'Double'},other={'keep':1})
        m.save_settings(settings)
        before = source.read_bytes()
        lexicon = m.load_dictionary()
        self.assertEqual(lexicon.typo_rules,{'idel':'Idle'})
        self.assertEqual(source.read_bytes(),before)
        self.assertEqual(m.load_settings(),settings)
        self.assertIn('PracticeName',lexicon)
        self.assertEqual(m.format_tag_name('Backt_Mutantl',lexicon),('Back_Mutant',False,True))
        m.save_lexicon(lexicon,lexicon.typo_rules)
        saved = json.loads(source.read_text(encoding='utf-8'))
        self.assertFalse({w.casefold() for w in saved} & m.LEGACY_TYPO_WORDS)
        self.assertIn('PracticeName',saved)
        self.assertEqual(m.load_settings(),settings)

    def test_three_session_choices_and_no_popup_or_persistence(self):
        dialog = self.report('Deactive','Colorchange__Idle(Loop)','Ultskill')
        with patch.object(m.QMessageBox,'question') as question:
            dialog.toggle_all(2)
            self.assertFalse(any(item['checkbox'].isChecked() for item in dialog.checkboxes))
            dialog.table.setCurrentCell(0,2)
            self.choose(dialog,'Deactivate')
            self.assertEqual(dialog.entries[0]['new_name'],'Deactivate')
            self.assertTrue(dialog.checkboxes[0]['checkbox'].isChecked())
            dialog.table.setCurrentCell(1,2)
            self.choose(dialog,'')
            self.assertEqual(dialog.entries[1]['new_name'],'Colorchange__Idle_(Loop)')
            self.assertTrue(dialog.entries[1]['set_repeat'])
            self.choose(dialog,'skip')
            self.assertFalse(dialog.entries[1]['set_repeat'])
            self.assertFalse(dialog.checkboxes[1]['applicable'])
            dialog.table.setCurrentCell(2,2)
            self.choose(dialog,'UltSkill')
            self.assertEqual(dialog.entries[2]['new_name'],'UltSkill')
            question.assert_not_called()
        self.assertEqual(list(self.root.iterdir()),[])
        dialog.close()

    def test_all_terms_need_decision_then_collision_is_rechecked(self):
        dialog = self.report('Colorchange_Ultskill','ColorChange_UltSkill')
        dialog.table.setCurrentCell(0,2)
        self.choose(dialog,'ColorChange')
        self.assertTrue(dialog.entries[0]['pending'])
        self.assertFalse(dialog.checkboxes[0]['applicable'])
        self.choose(dialog,'UltSkill',term='ultskill')
        self.assertIn(m.COLLISION_ISSUE,dialog.entries[0]['issues'])
        dialog.toggle_all(2)
        self.assertFalse(dialog.checkboxes[0]['checkbox'].isChecked())
        dialog.close()

    def test_keep_noop_never_enters_apply(self):
        dialog = self.report('Colorchange','Mutantl')
        dialog.table.setCurrentCell(0,2)
        self.choose(dialog,'')
        self.assertFalse(dialog.checkboxes[0]['applicable'])
        self.assertTrue(dialog.checkboxes[1]['checkbox'].isChecked())
        with patch('ui_feedback.SaveConfirmationDialog') as confirmation:
            confirmation.return_value.exec.return_value = 0
            dialog.confirm_and_accept()
            self.assertEqual(dialog.modifications_to_apply,
                             {'C:/Example/Training.aseprite':[('Mutantl','Mutant',False)]})
        dialog.close()

    def test_bulk_review_requires_explicit_scope_and_keeps_other_terms(self):
        dialog = self.report('Colorchange_Start','Colorchange_End','Ultskill')
        dialog.table.setCurrentCell(0,2)
        popup = DecisionDialog(dialog,dialog.entries[0])
        self.assertFalse(popup.same.isChecked())
        popup.group.button(popup.choices.index('ColorChange')).click()
        self.assertTrue(popup.same.isEnabled())
        popup.reject()
        self.choose(dialog,'ColorChange')
        self.assertTrue(dialog.entries[1]['pending'])
        self.choose(dialog,'',bulk=True)
        self.assertFalse(dialog.entries[1]['pending'])
        self.assertEqual(dialog.entries[1]['new_name'],'Colorchange_End')
        self.assertTrue(dialog.entries[2]['pending'])
        dialog.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--aseprite', type=Path)
    args, rest = parser.parse_known_args()
    result = unittest.main(argv=[__file__, *rest], exit=False).result
    if not result.wasSuccessful():
        raise SystemExit(1)
    if args.aseprite:
        from test_nested_split import create_sprite
        from split_engine import AsepriteBackend, sha256
        with tempfile.TemporaryDirectory(prefix='att_review_') as temp:
            root = Path(temp)
            aseprite = str(args.aseprite)
            original = create_sprite(aseprite,root,'synthetic.aseprite',[
                ('Backt',1,4), ('Deactive',5,8), ('Colorchange__Idle(Loop)',9,12),
                ('Ultskill',13,16), ('npc_02a_hp001',17,20), ('Atack_End',17,20)])
            work = root/'copy.aseprite'
            shutil.copy2(original,work)
            original_sha = sha256(original)
            reader = m.AnalysisThread([],aseprite)
            tags = reader.get_tags_from_file(str(work))
            names = {tag['name']:i for i,tag in enumerate(tags)}
            decisions = {(str(work),names['Deactive']):{'deactive':'Deactivate'},
                         (str(work),names['Colorchange__Idle(Loop)']):{'colorchange':''},
                         (str(work),names['Atack_End']):{'fuzzy:atack':'Attack'}}
            skips = {(str(work),names['Ultskill'])}
            entries = m.build_report_entries({str(work):tags},m.DEFAULT_DICTIONARY,
                                             review_choices=decisions,skipped=skips,decide_fuzzy=True)
            mods = [(e['old_name'],e['new_name'],e['set_repeat']) for e in entries
                    if e['checked'] and m.can_apply_entry(e)]
            backend = AsepriteBackend(aseprite)
            old_pixels = backend.inspect(original,root)['binary']['frames']
            worker = m.ApplyThread({},aseprite,backup_settings={'backup_mode':'local'})
            outcome = worker.apply_to_file(str(work),mods)
            after = {t['name']:t['repeats'] for t in reader.get_tags_from_file(str(work))}
            assert outcome['backup_verified'] and outcome['save_verified']
            assert sha256(original)==sha256(outcome['backup_path'])==original_sha
            assert after['Colorchange__Idle_(Loop)']==1
            assert {'Back','Deactivate','Ultskill','NPC_02a_HP001','Attack_End'} <= after.keys()
            assert backend.inspect(work,root)['binary']['frames']==old_pixels
            print(json.dumps(dict(synthetic_modifications=mods,original_unchanged=True,
                                  pixels_unchanged=True,backup_verified=True,save_verified=True)))
