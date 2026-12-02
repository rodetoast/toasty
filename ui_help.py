"""Visual rule explanations only; never evaluates or changes correction policy."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTransform, QIcon
from PyQt6.QtWidgets import (QWidget, QFrame, QLabel, QVBoxLayout, QHBoxLayout,
                             QBoxLayout, QSizePolicy)
from ui_theme import line_icon, ASSETS


RULE_EXAMPLES = (
    ('01', '이름 형식 통일', 'attack_end', 'Attack_End',
     '단어 첫 글자를 대문자로 정리합니다. 숫자와 기존 밑줄은 그대로 두며, 등록된 복합어와 약어는 허용합니다.'),
    ('02', '잘못된 단어 교정', 'Attck_Start', 'Attack_Start',
     '등록된 오타 규칙으로 잘못 입력한 단어를 찾습니다. 정상 단어 사전에 있는 단어는 보호합니다. 확실하지 않은 스펠링 제안은 직접 확인한 뒤 선택하세요.'),
    ('03', '반복 애니메이션 설정', 'Idle(Loop) · Repeat 0', 'Idle_(Loop) · Repeat 1',
     '반복 태그의 표기와 설정이 회사 작업 규칙에 맞는지 확인합니다. 정확한 (Loop) 표기를 사용하며, 괄호 없는 Idle_loop는 같은 반복 표기로 처리하지 않습니다.'),
)

HELP_STYLE = '''
QFrame#helpRuleCard { background: #202432; border: 1px solid #393E51; border-radius: 7px; }
QWidget#helpBefore { background: #151822; border-radius: 5px; }
QWidget#helpAfter { background: #302743; border-radius: 5px; }
QLabel[helpRole="number"] { color: #C5B6FF; font-weight: 600; }
QLabel[helpRole="after"] { color: #C5B6FF; font-size: 14px; font-weight: 600; }
QLabel[helpRole="before"] { font-size: 14px; font-weight: 600; }
'''


def text(value, role=None):
    label = QLabel(value)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    label.setMinimumWidth(0)
    if role:
        label.setProperty('role', role)
    return label


class BeforeAfter(QWidget):
    def __init__(self, before, after):
        super().__init__()
        self.row = QBoxLayout(QBoxLayout.Direction.LeftToRight,self)
        self.row.setContentsMargins(0,0,0,0)
        self.row.setSpacing(10)
        self.before, self.after = before,after
        self.arrow = QLabel()
        self.arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.arrow.setAccessibleName('변경 제안 방향')
        self.arrow.setFixedSize(22,22)
        for index,(caption,value) in enumerate((('검수 전',before),('변경 제안',after))):
            area = QWidget()
            area.setObjectName('helpBefore' if index == 0 else 'helpAfter')
            column = QVBoxLayout(area)
            column.setContentsMargins(12,10,12,10)
            column.addWidget(text(caption,'muted'))
            tag = text(value)
            tag.setProperty('helpRole','before' if index == 0 else 'after')
            tag.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
            column.addWidget(tag)
            self.row.addWidget(area,1)
            if index == 0:
                self.row.addWidget(self.arrow,0,Qt.AlignmentFlag.AlignCenter)

    def resizeEvent(self,event):
        stacked = self.width() < 420
        self.row.setDirection(QBoxLayout.Direction.TopToBottom if stacked else QBoxLayout.Direction.LeftToRight)
        pixmap = line_icon('arrow-right').pixmap(20,20)
        if stacked:
            pixmap = pixmap.transformed(QTransform().rotate(90))
        self.arrow.setPixmap(pixmap)
        super().resizeEvent(event)


class RuleCard(QFrame):
    def __init__(self, number, title, before, after, explanation):
        super().__init__()
        self.setObjectName('helpRuleCard')
        self.setAccessibleName(f'{number} {title}')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14,14,14,14)
        layout.setSpacing(10)
        header = QHBoxLayout()
        badge = text(number)
        badge.setProperty('helpRole','number')
        header.addWidget(badge)
        header.addWidget(text(title,'section'),1)
        layout.addLayout(header)
        self.comparison = BeforeAfter(before,after)
        layout.addWidget(self.comparison)
        layout.addWidget(text(explanation,'muted'))


HELP_TOPICS = ('태그 검수 규칙', '단어 바꾸기와 사전', '애니메이션 파일 분할')


class HelpContent(QWidget):
    def __init__(self, topic):
        super().__init__()
        self.setStyleSheet(HELP_STYLE)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4,4,12,8)
        layout.setSpacing(14)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.cards = []
        if topic == 1:
            self.replacement(layout)
            return
        if topic == 2:
            self.splitting(layout)
            return
        layout.addWidget(text('태그 이름은 왜 통일해야 하나요?','title'))
        layout.addWidget(text('회사에서 사용하는 애니메이션 이름을 일관되게 관리하고, 오타와 잘못된 반복 설정으로 인한 작업 실수를 줄입니다. 분석만으로 파일이 바뀌지는 않습니다.','muted'))
        for example in RULE_EXAMPLES:
            card = RuleCard(*example)
            self.cards.append(card)
            layout.addWidget(card)
        layout.addWidget(text('검수 결과는 직접 선택할 수 있습니다.','section'))
        for symbol,title,description,role in (
                ('✓','명확한 교정 · 기본 선택','명시적 오타 교정 등 확정 규칙을 적용합니다.','success'),
                ('□','스펠링 제안 · 기본 미선택','확실하지 않은 오타는 의도한 이름인지 확인한 뒤 선택하세요.','warning'),
                ('⊘','이름 충돌 · 적용 불가','같은 파일 안의 결과 태그명이 겹치는 변경은 차단합니다.','muted')):
            row = QHBoxLayout()
            mark = text(symbol,role)
            mark.setFixedWidth(24)
            if symbol == '⊘':
                mark.setPixmap(QIcon(str(ASSETS/'indicators/blocked.svg')).pixmap(18,18))
                mark.setAccessibleName('이름 충돌 · 적용 불가')
            row.addWidget(mark,0,Qt.AlignmentFlag.AlignTop)
            column = QVBoxLayout()
            column.addWidget(text(title,role))
            column.addWidget(text(description,'muted'))
            row.addLayout(column,1)
            layout.addLayout(row)
        layout.addWidget(text('같은 항목에 스펠링 제안이나 충돌이 함께 있으면 기본 선택되지 않거나 적용이 차단됩니다. 정상 단어 등록은 확인 후 저장·재검수하며, 이번 검수 무시는 현재 리포트에만 적용됩니다.','muted'))
        layout.addWidget(text('표기 확인 필요','section'))
        layout.addWidget(text('Colorchange는 ColorChange, Ultskill은 UltSkill을 검토하세요. Deactive는 상태(Inactive)인지 동작(Deactivate)인지 확인하세요. 선택 전에는 적용되지 않으며, 기존 표기 유지나 이번 태그 건너뛰기도 가능합니다.','muted'))
        layout.addWidget(text('선택한 변경만 백업 검증 후 원본에 저장합니다.','success'))
        layout.addWidget(text('백업을 확인할 수 없는 파일은 저장하지 않습니다. 저장 후 태그를 다시 확인합니다.','muted'))

    def replacement(self, layout):
        replace = RuleCard('01','특정 단어를 한 번에 바꾸기','Dash_Start','Run_Start',
            '태그 단어 바꾸기에 Dash / Run을 지정하세요. 현재 작업에서 대소문자를 구분하고 단어 일부도 바꿉니다. 입력한 순서대로 적용한 뒤 이름을 정리합니다.')
        self.cards.append(replace)
        layout.addWidget(replace)
        layout.addWidget(text('태그 단어 사전','section'))
        layout.addWidget(text('환경 설정에서 정상 단어와 등록된 오타 규칙을 관리합니다. 실제 변경 제안은 검수 리포트에서 확인하세요.','muted'))

    def splitting(self, layout):
        layout.addWidget(text('원하는 태그 경계에서 파일 분할','section'))
        layout.addWidget(text('파일 용량과 관계없이 지원되는 파일을 원하는 개수 또는 태그 경계에서 나눕니다. 태그 중간은 자르지 않으며, 원본을 유지하고 별도 _split 폴더에 저장합니다.','muted'))
        # Reuse the existing synthetic graph, not the split engine or resource files.
        from ui_workspace import IntroductionDiagram
        diagram = IntroductionDiagram(split_only=True)
        layout.addWidget(diagram)
        layout.addWidget(text('자동 분할은 출력 개수를, 직접 분할은 나눌 태그 뒤를 선택합니다. 현재 분할할 수 없는 구조는 파일을 선택해 이유를 확인하세요.','muted'))
        layout.addWidget(text('겹치거나 중첩된 태그는 한 묶음으로 유지합니다. 어떤 태그도 가로지르지 않는 경계만 선택할 수 있으며, 가능한 최대 출력 개수는 파일별로 표시합니다.','muted'))

    def plain_text(self):
        return '\n'.join(label.text() for label in self.findChildren(QLabel)
                         if label.textFormat() == Qt.TextFormat.PlainText)
