"""Explicit, reversible decisions for optional tag review proposals."""
from PyQt6.QtCore import Qt, QSignalBlocker
from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QFrame,
                             QHBoxLayout, QLabel, QRadioButton, QScrollArea,
                             QSizePolicy, QVBoxLayout, QWidget)

from ui_theme import button, fit_window


def text(value='', role=None):
    widget = QLabel(value)
    widget.setWordWrap(True)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    if role:
        widget.setProperty('role', role)
    return widget


class OptionCard(QFrame):
    def __init__(self, title, detail):
        super().__init__()
        self.setObjectName('decisionOption')
        self.setStyleSheet('QFrame#decisionOption { background: #202432; border: 1px solid #393E51; border-radius: 6px; }')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        self.radio = QRadioButton(title)
        self.radio.setAccessibleDescription(detail)
        layout.addWidget(self.radio)
        note = text(detail, 'muted')
        note.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(note)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.radio.click()
        super().mouseReleaseEvent(event)


class DecisionDialog(QDialog):
    def __init__(self, report, entry):
        super().__init__(report)
        self.report = report
        self.entry = entry
        self.selection = None
        self.setWindowTitle('태그 검수 판단')
        two_candidates = any(len(info['alternatives']) > 1 for info in entry['decision_terms'].values())
        fit_window(self, 540, 640 if two_candidates else 570)
        layout = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        body = QVBoxLayout(content)
        body.setContentsMargins(0, 0, 8, 0)
        self.heading = text(role='title')
        body.addWidget(self.heading)
        self.term = QComboBox()
        self.term.setAccessibleName('확인할 단어')
        for key, info in entry['decision_terms'].items():
            self.term.addItem(info['word'] + (' · 미확인' if key in entry['pending_terms'] else ''), key)
        if entry['pending_terms']:
            self.term.setCurrentIndex(self.term.findData(entry['pending_terms'][0]))
        body.addWidget(self.term)
        self.reason = text(role='muted')
        body.addWidget(self.reason)
        comparison = QHBoxLayout()
        for caption, value, color in (('현재 태그', entry['old_name'], '#202432'),
                                       ('선택 후 태그', '선택 전', '#302743')):
            panel = QWidget()
            panel.setObjectName('decisionComparison')
            panel.setStyleSheet(f'QWidget#decisionComparison {{ background: {color}; border-radius: 6px; }}')
            column = QVBoxLayout(panel)
            column.addWidget(text(caption, 'muted'))
            tag = text(value, 'section')
            column.addWidget(tag)
            comparison.addWidget(panel, 1)
            if caption == '현재 태그':
                comparison.addWidget(QLabel('→'))
            else:
                self.preview = tag
        body.addLayout(comparison)
        self.options = QWidget()
        self.option_layout = QVBoxLayout(self.options)
        self.option_layout.setContentsMargins(0, 0, 0, 0)
        body.addWidget(self.options)
        self.same = QCheckBox()
        body.addWidget(self.same)
        self.scope = text(role='muted')
        body.addWidget(self.scope)
        self.register = QCheckBox('정상 단어로 등록하고 다음에도 유지')
        self.ignore = QCheckBox('이번 검수에서 이 단어의 제안 모두 무시')
        for widget in (self.register, self.ignore):
            body.addWidget(widget)
        self.register.toggled.connect(lambda on: self.ignore.setChecked(False) if on else None)
        self.ignore.toggled.connect(lambda on: self.register.setChecked(False) if on else None)
        self.register.toggled.connect(self.update_preview)
        self.ignore.toggled.connect(self.update_preview)
        body.addWidget(text('판단만 기록합니다. 원본 저장은 리포트에서 적용 체크와 백업 위치를 확인한 뒤 진행됩니다.', 'muted'))
        body.addStretch()
        footer = QHBoxLayout()
        cancel = button('나중에 결정', self.reject)
        cancel.setAutoDefault(False)
        footer.addWidget(cancel)
        self.confirm = button('선택 확정', self.confirm_choice, primary=True)
        self.confirm.setDefault(True)
        footer.addWidget(self.confirm)
        layout.addLayout(footer)
        self.term.currentIndexChanged.connect(self.show_options)
        self.show_options()

    def show_options(self):
        while self.option_layout.count():
            self.option_layout.takeAt(0).widget().deleteLater()
        if hasattr(self, 'group'):
            self.group.deleteLater()
        self.group = QButtonGroup(self)
        term = self.term.currentData()
        info = self.entry['decision_terms'][term]
        self.heading.setText('오타가 맞는지 확인해 주세요' if info['kind'] == 'fuzzy' else '어떤 표기를 사용할까요?')
        self.reason.setText(info['reason'])
        self.same.setChecked(False)
        self.register.setChecked(False)
        self.ignore.setChecked(False)
        self.choices = ('', *info['alternatives'], 'skip')
        for index, value in enumerate(self.choices):
            if value == 'skip':
                title, detail = '이번 작업에서 이 태그 제외', '이름과 Repeat 등 이 태그의 모든 변경을 제외합니다.'
            else:
                title = '기존 단어 유지' if not value else f'{value}로 변경'
                detail = self.report.preview_decision(self.entry, term, value)
                if not value:
                    detail += ' · 다른 확정 교정 및 Repeat는 적용할 수 있습니다.'
            card = OptionCard(title, detail)
            self.group.addButton(card.radio, index)
            self.option_layout.addWidget(card)
        current = 'skip' if self.entry.get('skipped') else self.report.review_choices.get(self.entry['key'], {}).get(term)
        if current in self.choices:
            self.group.button(self.choices.index(current)).setChecked(True)
        self.group.idToggled.connect(self.update_preview)
        self.update_preview()

    def current_choice(self):
        index = self.group.checkedId()
        return self.choices[index] if index >= 0 else None

    def update_preview(self, *_):
        if not hasattr(self, 'choices'):
            return
        term = self.term.currentData()
        choice = self.current_choice()
        info = self.entry['decision_terms'][term]
        lexicon = choice == '' and info['kind'] == 'fuzzy'
        if not lexicon:
            for widget in (self.register, self.ignore):
                with QSignalBlocker(widget):
                    widget.setChecked(False)
        self.register.setVisible(lexicon)
        self.ignore.setVisible(lexicon)
        matches = self.report.matching_pending(self.entry, term)
        lexicon_active = lexicon and (self.register.isChecked() or self.ignore.isChecked())
        self.same.setText(f'같은 단어의 미확인 태그에도 적용 (+{len(matches)}개)')
        self.same.setEnabled(choice not in (None, 'skip') and bool(matches) and not lexicon_active)
        if not self.same.isEnabled():
            self.same.setChecked(False)
        files = len({e['file_path'] for e in matches})
        all_matches = [e for e in self.report.entries if term in e.get('decision_terms', ())]
        self.scope.setText(
            f"리포트를 다시 검수합니다. 같은 제안이 있는 태그 {len(all_matches)}개에 영향을 줄 수 있습니다."
            if lexicon_active else f"추가 대상 {files}개 파일 · 이미 판단했거나 충돌 또는 제외된 태그는 그대로 둡니다.")
        self.preview.setText('선택 전' if choice is None else self.report.preview_decision(self.entry, term, choice))
        if choice not in (None, 'skip') and self.entry.get('set_repeat'):
            self.preview.setText(self.preview.text() + '\nRepeat → 1')
        self.confirm.setEnabled(choice is not None)

    def confirm_choice(self):
        choice = self.current_choice()
        if choice is None:
            return
        action = 'register' if self.register.isChecked() else 'ignore' if self.ignore.isChecked() else None
        self.selection = (self.term.currentData(), choice, self.same.isChecked(), action if choice == '' else None)
        self.accept()
