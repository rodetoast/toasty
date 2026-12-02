"""Backup choices and rule guidance; changes require explicit persistence."""
import os
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QLineEdit, QFileDialog, QMessageBox, QTextBrowser, QToolButton, QScrollArea)
from ui_theme import button, fit_window
import backup_policy


def wrapped(text, role=None):
    label = QLabel(text)
    label.setWordWrap(True)
    if role:
        label.setProperty('role', role)
    return label


class DetailsDisclosure(QWidget):
    """Keyboard-accessible disclosure; technical details stay out of the default view."""
    def __init__(self, title, content, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.toggle = QToolButton()
        self.toggle.setText(title)
        self.toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.toggle.setArrowType(Qt.ArrowType.RightArrow)
        self.toggle.setCheckable(True)
        self.content = content
        self.content.hide()
        self.toggle.toggled.connect(self.reveal)
        layout.addWidget(self.toggle)
        layout.addWidget(content)

    def reveal(self, checked):
        self.content.setVisible(checked)
        self.toggle.setArrowType(Qt.ArrowType.DownArrow if checked else Qt.ArrowType.RightArrow)


class BackupOptions(QWidget):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel('백업 저장 위치'))
        self.mode = QComboBox()
        self.mode.addItem('원본 파일이 있는 폴더', 'local')
        self.mode.addItem('지정한 고정 폴더에 모아서 저장', 'fixed')
        self.mode.setCurrentIndex(1 if settings.get('backup_mode') == 'fixed' else 0)
        layout.addWidget(self.mode)
        row = QHBoxLayout()
        self.folder = QLineEdit(settings.get('backup_folder', ''))
        self.folder.setPlaceholderText('기존 고정 백업 폴더')
        row.addWidget(self.folder)
        self.browse = button('찾기', self.choose, icon='folder-plus')
        row.addWidget(self.browse)
        layout.addLayout(row)
        layout.addWidget(wrapped('백업 위치는 다음 실행에도 유지됩니다. 백업을 확인할 수 없으면 원본을 저장하지 않습니다.', 'muted'))
        self.details = DetailsDisclosure('백업 저장 방식 자세히', wrapped(
            '실제 백업은 .aseprite_backup 하위에 원본 경로별로 저장합니다. '
            'SHA-256 검증 실패 시 해당 원본 저장 중단 · 임의 위치 변경 없음', 'muted'))
        layout.addWidget(self.details)
        self.mode.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        enabled = self.mode.currentData() == 'fixed'
        self.folder.setEnabled(enabled)
        self.browse.setEnabled(enabled)

    def choose(self):
        value = QFileDialog.getExistingDirectory(self, '고정 백업 폴더', self.folder.text())
        if value:
            self.folder.setText(value)

    def values(self):
        return dict(backup_mode=self.mode.currentData(), backup_folder=self.folder.text().strip())


class BackupSettingsDialog(QDialog):
    def __init__(self, parent, sources=()):
        import main as m
        super().__init__(parent)
        self.sources = list(sources)
        self.setWindowTitle('백업 저장 위치')
        fit_window(self, 580, 320)
        layout = QVBoxLayout(self)
        self.options = BackupOptions(m.load_settings())
        layout.addWidget(self.options)
        self.feedback = QLabel('설정 저장 시 다음 실행에도 유지 · 취소 시 기존 설정 유지')
        self.feedback.setWordWrap(True)
        layout.addWidget(self.feedback)
        row = QHBoxLayout()
        row.addWidget(button('취소', self.reject))
        row.addWidget(button('설정 저장', self.save, primary=True))
        layout.addLayout(row)

    def save(self):
        import main as m
        settings = m.load_settings()
        settings.update(self.options.values())
        try:
            backup_policy.validate_settings(settings, self.sources)
            m.save_settings(settings)
        except (OSError, ValueError) as exc:
            self.feedback.setText(str(exc))
            return
        self.accept()


class SaveConfirmationDialog(QDialog):
    def __init__(self, parent, modifications):
        super().__init__(parent)
        self.modifications = modifications
        self.setWindowTitle('백업 및 저장 확인')
        fit_window(self, 660, 420)
        layout = QVBoxLayout(self)
        layout.addWidget(wrapped('선택한 변경을 저장할까요?', 'section'))
        metrics = QHBoxLayout()
        self.file_count = wrapped(f'대상 파일\n{len(modifications)}개', 'metric')
        self.tag_count = wrapped(f'변경 태그\n{sum(map(len, modifications.values()))}개', 'metric')
        metrics.addWidget(self.file_count)
        metrics.addWidget(self.tag_count)
        layout.addLayout(metrics)
        location_row = QHBoxLayout()
        location_row.addWidget(wrapped('백업 위치', 'section'))
        location_row.addStretch()
        location_row.addWidget(button('변경', self.change, icon='folder-plus'))
        layout.addLayout(location_row)
        self.location = QTextBrowser()
        self.location.setMaximumHeight(110)
        self.location.setMinimumHeight(65)
        layout.addWidget(self.location)
        layout.addWidget(wrapped('원본 보호\n백업 검증에 성공한 파일만 원본에 저장하고, 저장 후 태그를 다시 확인합니다.', 'success'))
        self.details = DetailsDisclosure('설정 유지 및 실패 처리 자세히', wrapped(
            '백업 위치 변경을 저장하면 다음 실행에도 유지됩니다. 이 확인창에서 저장을 취소해도 '
            '이미 저장한 위치 설정은 유지됩니다. 백업 설정 창에서 취소하면 기존 설정을 유지합니다. '
            '백업·저장 검증 실패는 완료 결과에서 파일별로 확인하세요. 자동 원본 복원을 보장하지 않습니다.', 'muted'))
        layout.addWidget(self.details)
        self.feedback = QLabel()
        self.feedback.setWordWrap(True)
        layout.addWidget(self.feedback)
        row = QHBoxLayout()
        row.addWidget(button('취소', self.reject))
        row.addWidget(button('백업 및 저장', self.confirm, primary=True))
        layout.addLayout(row)
        self.refresh()

    def refresh(self):
        import main as m
        try:
            settings = m.load_settings()
            locations = list(dict.fromkeys(str(backup_policy.backup_directory(path, settings)) for path in self.modifications))
            self.location.setPlainText('\n'.join(locations))
            self.feedback.clear()
        except (OSError, ValueError) as exc:
            self.location.setPlainText('백업 위치 설정을 확인해 주세요.')
            self.feedback.setText(str(exc))

    def change(self):
        if BackupSettingsDialog(self, self.modifications).exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def confirm(self):
        import main as m
        try:
            backup_policy.validate_settings(m.load_settings(), self.modifications)
        except (OSError, ValueError) as exc:
            self.feedback.setText(str(exc))
            return
        self.accept()


RULES_HTML = '''<h2>태그 검수 규칙</h2>
<p>애니메이션 태그 이름과 반복 설정을 회사 작업 규칙에 맞춰 일관되게 정리합니다.
현재 구현 규칙의 설명이며 모든 프로젝트에 보편적인 Aseprite 규칙이라는 뜻은 아닙니다.</p>
<h3>태그 단어 바꾸기 · 현재 작업만</h3><p>대소문자를 구분하는 문자열 치환을 위에서 아래로 적용한 뒤 이름을 정리합니다.
부분 문자열도 바뀝니다. 빈 찾기 값은 무시하고 같은 찾기 값은 첫 행만 사용합니다.</p>
<h3>이름 표기</h3><p>idle → Idle · attack_end → Attack_End · Attack__End → Attack_End<br>
attackEnd → AttackEnd · attack01 → Attack01. 모든 단어 사이에 밑줄을 넣지는 않습니다.
CamelCase와 숫자를 토큰으로 처리하고, 등록되지 않은 소문자 합성어는 wordninja 분리를 시도합니다.
정확한 사전 단어는 등록 표기를 유지합니다.</p>
<h3>오타와 제안</h3><p>정상 단어 보호 → 이번 검수 무시 → 명시적 사용자/기본 오타 규칙 → 보수적 스펠링 제안 순서입니다.
Attck → Attack, Recovry → Recovery, Chanelling → Channeling은 기본 명시 교정입니다.
스펠링 제안은 기본 미선택, 명시 교정은 기본 선택입니다. 같은 행에 제안/충돌이 있으면 미선택입니다.</p>
<p>fuzzy ratio 85 이상, 2위와 차이 8 이상, 첫 글자 동일, 길이 차이 1 이하 및 접두 추가 방어를 사용합니다.
2글자 이하의 fuzzy는 제외합니다. 점수는 정확할 확률이 아닙니다.</p>
<h3>Loop / Repeat</h3><p>정확한 (Loop)를 _(Loop)로 정리하고 Repeat가 1이 아니면 1을 제안합니다.
Idle(Loop) → Idle_(Loop). Idle_loop는 특수 Loop로 인식하지 않습니다.
이는 현재 회사용 검수 정책이며 Aseprite의 일반 반복 의미를 대체하지 않습니다.</p>
<h3>선택·백업·저장</h3><p>스펠링 제안은 검토 후 선택하세요. 정상 단어 등록은 승인 후 저장·재검수하며,
이번 검수 무시는 현재 리포트에만 적용됩니다. 같은 파일의 결과 이름 충돌은 차단하며 저장 직전 다시 검사합니다.
선택한 항목만 검증된 백업 후 원본에 저장하고 재열어 태그를 검증합니다.</p>
<h3>애니메이션 파일 분할</h3><p>용량 제한 없이 직접 태그 경계를 선택하거나 자동 출력 개수를 지정합니다.
자동은 태그 순서와 연속 구간을 유지하며 프레임 수가 가능한 한 균등하도록 경계를 고릅니다.
태그 내부를 자르지 않으며 지정 개수보다 태그가 적으면 해당 파일은 실패합니다.
지원 구조·원본 SHA-256·재열기·픽셀/메타데이터 검증과 기존 출력 보호는 유지합니다.
프레임 막대는 용량 예측이 아닙니다.</p>'''


BASIC_RULES_HTML = '''<h2>Aseprite Tag Tools · 태그 검수 안내</h2>
<p>파일을 분석해 <b>회사 작업 규칙에 맞출 변경 후보</b>를 보여줍니다.
분석만으로 파일이 바뀌지 않습니다. 리포트에서 선택한 변경만 저장합니다.</p>
<h3>이름을 읽기 쉽게 통일해요</h3>
<p><b>idle → Idle</b><br><b>attack_end → Attack_End</b><br>
<b>powerwave → PowerWave</b><br>단어의 표기를 맞춥니다. 모든 단어 사이에 밑줄을 넣는 규칙은 아닙니다.</p>
<h3>확실한 오타와 확인이 필요한 제안을 나눠요</h3>
<p><b>Attck → Attack</b>: 등록된 오타 규칙이라 기본 선택됩니다.<br>
<b>Atack → Attack</b>: 비슷한 철자를 찾은 <b>스펠링 제안</b>으로, 기본 선택되지 않습니다.
의도한 이름인지 확인한 뒤 선택하세요. 사전에 있는 정상 단어는 보호합니다.</p>
<h3>반복 태그 설정을 맞춰요</h3>
<p><b>Idle(Loop) · Repeat 0 → Idle_(Loop) · Repeat 1</b><br>
이름에 정확한 (Loop)가 있으면 회사 규칙에 맞게 반복 설정을 제안합니다.
Idle_loop는 같은 의미로 처리하지 않습니다.</p>
<h3>단어를 바꾸고 싶을 때</h3>
<p><b>Dash_Start → Run_Start</b>: 태그 단어 바꾸기에 Dash / Run을 넣으세요.
대소문자를 구분하며 단어 일부도 바뀝니다. 입력한 순서대로 적용하고 나서 이름을 정리합니다.</p>
<h3>저장 전에 확인하세요</h3>
<p>같은 파일 안에서 결과 이름이 겹치면 저장을 차단합니다. 필요 없는 변경은 체크를 해제하세요.
선택한 백업 위치에서 백업을 검증한 뒤 저장하고, 저장 결과를 다시 확인합니다.</p>
<h3>파일을 나누고 싶을 때</h3>
<p>자동 분할은 원하는 파일 개수를, 직접 분할은 원하는 태그 뒤 경계를 선택하세요.
용량 제한은 없으며 태그 중간은 자르지 않습니다. 분할 결과는 별도 폴더에 만들고 원본은 유지합니다.</p>'''


class RulesDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle('Aseprite Tag Tools · 검수 규칙 도움말')
        fit_window(self, 760, 720)
        layout = QVBoxLayout(self)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        from ui_help import HelpContent
        self.content = HelpContent()
        self.scroll.setWidget(self.content)
        layout.addWidget(self.scroll, 1)
        technical = QTextBrowser()
        technical.setHtml(RULES_HTML)
        technical.setMinimumHeight(150)
        technical.setMaximumHeight(240)
        self.details = DetailsDisclosure('검수 순서·알고리즘 등 기술 상세', technical)
        self.content.layout().addWidget(self.details)
        self.close_button = button('닫기', self.accept)
        layout.addWidget(self.close_button)
