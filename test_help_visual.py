"""Visual help only: examples, adaptive cards, scroll and accessible footer."""
import unittest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QBoxLayout
from PyQt6.QtTest import QTest
import main as m
import test_ui_refresh as fixtures
from ui_feedback import RulesDialog, RULES_HTML
from ui_help import RULE_EXAMPLES, RuleCard
from ui_workspace import IntroductionDialog, IntroductionDiagram


class HelpVisualTests(unittest.TestCase):
    setUp = fixtures.RefreshTests.setUp
    tearDown = fixtures.RefreshTests.tearDown

    def test_independent_cards_and_real_example_outputs(self):
        dialog = RulesDialog(self.window)
        self.assertEqual(len(dialog.content.findChildren(RuleCard)),4)
        for number,title,before,after,explanation in RULE_EXAMPLES:
            tag = before.split(' · ')[0]
            expected = after.split(' · ')[0]
            self.assertEqual(m.format_tag_name(tag,m.DEFAULT_DICTIONARY)[0],expected)
            self.assertIn(title,dialog.content.plain_text())
            self.assertTrue(explanation)
        entries = m.build_report_entries({'example.aseprite':[dict(name='Idle(Loop)',repeats=0)]},m.DEFAULT_DICTIONARY)
        self.assertTrue(entries)
        self.assertIn('Repeat 1',dialog.content.plain_text())
        dialog.reject()

    def test_selection_and_protection_explanations_preserved(self):
        dialog = RulesDialog(self.window)
        content = dialog.content.plain_text()
        for expected in ('기본 선택','기본 미선택','적용 불가','같은 항목','정상 단어',
                         '이번 검수 무시','백업 검증','원본','태그 중간','용량과 관계없이'):
            self.assertIn(expected,content)
        self.assertTrue(dialog.details.content.isHidden())
        self.assertEqual(dialog.details.content.toHtml().count('fuzzy ratio'),1)
        self.assertIn('첫 글자 동일',RULES_HTML)
        dialog.reject()

    def test_narrow_comparison_stacks_and_footer_stays_visible(self):
        dialog = RulesDialog(self.window)
        dialog.resize(380,560)
        dialog.show()
        QTest.qWait(20)
        comparison = dialog.content.cards[0].comparison
        self.assertEqual(comparison.row.direction(),QBoxLayout.Direction.TopToBottom)
        self.assertTrue(dialog.close_button.isVisible())
        self.assertLessEqual(dialog.close_button.geometry().bottom(),dialog.height())
        self.assertGreater(dialog.scroll.verticalScrollBar().maximum(),0)
        self.assertEqual(dialog.scroll.horizontalScrollBar().maximum(),0)
        dialog.scroll.verticalScrollBar().setValue(dialog.scroll.verticalScrollBar().maximum())
        fixtures.APP.processEvents()
        dialog.details.toggle.click()
        self.assertFalse(dialog.details.content.isHidden())
        dialog.details.toggle.click()
        self.assertTrue(dialog.details.content.isHidden())
        dialog.close_button.click()

    def test_wide_comparison_and_no_data_written(self):
        dialog = RulesDialog(self.window)
        dialog.resize(800,700)
        dialog.show()
        QTest.qWait(20)
        self.assertEqual(dialog.content.cards[0].comparison.row.direction(),QBoxLayout.Direction.LeftToRight)
        self.assertEqual(dialog.scroll.horizontalScrollBar().maximum(),0)
        self.assertEqual(list(self.root.iterdir()),[])
        dialog.reject()

    def test_intro_keeps_graphic_and_explains_purposes(self):
        intro = IntroductionDialog(self.window)
        self.assertEqual(len(intro.findChildren(IntroductionDiagram)),1)
        content = '\n'.join(label.text() for label in intro.findChildren(QLabel))
        for expected in ('이름 형식 통일','등록된 오타 교정','반복 설정 확인',
                         '정상 단어','기본 미선택','이름 충돌','백업'):
            self.assertIn(expected,content)
        intro.reject()
        self.assertEqual(list(self.root.iterdir()),[])


if __name__=='__main__':
    unittest.main()
