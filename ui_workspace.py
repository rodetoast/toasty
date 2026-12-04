"""Work-focused widget composition, settings and explicitly saved lexicon editing."""
import os
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize, QRectF
from PyQt6.QtGui import QFont, QColor, QPainter, QPen
from PyQt6.QtWidgets import (QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QTabWidget, QMessageBox,
    QTextEdit, QScrollArea, QAbstractItemView, QFileDialog, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QComboBox, QGroupBox)

from ui_theme import apply_theme, button, fit_window, line_icon
from dictionary_rules import validate_typo_rules
from host_status import HostStatus, status_for_path, path_key


def label(text, role=None):
    widget = QLabel(text)
    widget.setWordWrap(True)
    if role:
        widget.setProperty("role", role)
    return widget


def section(layout, title, role="section"):
    row = QHBoxLayout()
    row.addWidget(label(title, role))
    row.addStretch()
    layout.addLayout(row)
    return row


class WordCellDelegate(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.setStyleSheet("QLineEdit { padding: 2px 6px; }")
        return editor

    def updateEditorGeometry(self, editor, option, index):
        editor.setGeometry(option.rect.adjusted(1, 1, -1, -1))


def configure_word_table(table):
    delegate = WordCellDelegate(table)
    table.setItemDelegate(delegate)
    probe = delegate.createEditor(table.viewport(), None, None)
    probe.ensurePolished()
    row_height = max(36, probe.minimumSizeHint().height() + 4)
    probe.deleteLater()
    table.verticalHeader().setMinimumSectionSize(row_height)
    table.verticalHeader().setDefaultSectionSize(row_height)


class FilePathDelegate(QStyledItemDelegate):
    """Display names first without changing the item's full-path identity."""
    def sizeHint(self, option, index):
        return QSize(120, 53)

    def paint(self, painter, option, index):
        styled = QStyleOptionViewItem(option)
        self.initStyleOption(styled, index)
        path = Path(index.data() or "")
        styled.text = ""
        option.widget.style().drawControl(QStyle.ControlElement.CE_ItemViewItem, styled, painter, option.widget)
        painter.save()
        rect = option.rect.adjusted(10, 5, -10, -4)
        font = QFont(option.font)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.setPen(QColor("#F5F3FF"))
        painter.drawText(rect.left(), rect.top(), rect.width(), 22, Qt.AlignmentFlag.AlignVCenter,
                         painter.fontMetrics().elidedText(path.name, Qt.TextElideMode.ElideRight, rect.width()))
        font.setWeight(QFont.Weight.Normal)
        font.setPixelSize(11)
        painter.setFont(font)
        painter.setPen(QColor("#B7B9CB"))
        painter.drawText(rect.left(), rect.top() + 23, rect.width(), 18, Qt.AlignmentFlag.AlignVCenter,
                         painter.fontMetrics().elidedText(str(path.parent), Qt.TextElideMode.ElideLeft, rect.width()))
        painter.restore()


def build_workspace(window):
    import main as m
    apply_theme()
    root = QWidget()
    window.setCentralWidget(root)
    layout = QVBoxLayout(root)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(10)
    header = section(layout, m.APP_NAME, "title")
    header.addWidget(button("도움말", window.show_help, icon=QStyle.StandardPixmap.SP_DialogHelpButton))
    header.addWidget(button("설정", window.open_settings, icon=QStyle.StandardPixmap.SP_FileDialogDetailedView))
    window.version_label = label(m.get_version_text(), "muted")
    window.version_label.hide()
    window.path_label = label(window.aseprite_path, "muted")
    window.path_label.hide()
    window.host_status = label("", "muted")
    layout.addWidget(window.host_status)
    outer = layout
    workspace_scroll = QScrollArea()
    window.workspace_scroll = workspace_scroll
    workspace_scroll.setWidgetResizable(True)
    body = QWidget()
    workspace_scroll.setWidget(body)
    outer.addWidget(workspace_scroll, 1)
    layout = QVBoxLayout(body)
    layout.setContentsMargins(0, 0, 8, 0)
    layout.setSpacing(8)
    toolbar = section(layout, "작업 파일")
    toolbar.addWidget(button("파일 추가", window.choose_files, icon=QStyle.StandardPixmap.SP_FileIcon))
    toolbar.addWidget(button("폴더 추가", window.choose_folder, icon=QStyle.StandardPixmap.SP_DirIcon))
    window.file_list = m.DropListWidget()
    window.file_list.setItemDelegate(FilePathDelegate(window.file_list))
    window.file_list.setMinimumHeight(100)
    window.file_list.setMaximumHeight(300)
    window.file_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    window.file_list.files_dropped.connect(window.add_files)
    window.file_list.itemSelectionChanged.connect(window.update_counts)
    layout.addWidget(window.file_list, 1)
    window.empty_hint = label("작업할 파일을 추가하세요\n\n파일이나 폴더를 여기에 끌어 놓거나 위의 추가 버튼을 사용하세요.\n.ase / .aseprite", "muted")
    window.empty_hint.setParent(window.file_list.viewport())
    window.empty_hint.setMargin(12)
    window.empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
    window.empty_hint.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    window.file_list.empty_hint = window.empty_hint
    counts = QHBoxLayout()
    window.file_counts = label("전체 0개 · 선택 0개", "muted")
    counts.addWidget(window.file_counts)
    counts.addStretch()
    window.remove_files_button = button("목록에서 제거", window.remove_selected_files, icon=QStyle.StandardPixmap.SP_TrashIcon)
    counts.addWidget(window.remove_files_button)
    layout.addLayout(counts)
    window.replace_toggle = button("태그 단어 바꾸기 · 0개", window.toggle_replace)
    window.replace_toggle.setIcon(line_icon("chevron-right"))
    layout.addWidget(window.replace_toggle)
    window.replace_panel = QWidget()
    rules = QVBoxLayout(window.replace_panel)
    rules.setContentsMargins(0, 0, 0, 0)
    rules.addWidget(label('여러 태그에 포함된 문자열을 바꿉니다. 현재 작업만 적용 · 대소문자 구분 · 부분 문자열도 변경', 'muted'))
    window.replace_table = QTableWidget(0, 2)
    window.replace_table.setHorizontalHeaderLabels(["찾을 단어", "바꿀 단어"])
    window.replace_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    window.replace_table.setMinimumHeight(85)
    window.replace_table.setMaximumHeight(110)
    configure_word_table(window.replace_table)
    rules.addWidget(window.replace_table)
    actions = QHBoxLayout()
    actions.addWidget(button("규칙 추가", window.add_replace_row))
    actions.addWidget(button("선택 규칙 제거", window.del_replace_row))
    rules.addLayout(actions)
    rules.addWidget(label("예: Dash → Run  |  Dash_Start → Run_Start", "section"))
    window.replace_preview = label("", "muted")
    rules.addWidget(window.replace_preview)
    rules.addWidget(label("입력한 순서대로 적용합니다. 실제 변경은 검수 리포트에서 확인하세요.", "muted"))
    layout.addWidget(window.replace_panel)
    window.replace_panel.hide()
    window.replace_table.itemChanged.connect(window.update_replace_preview)
    window.add_replace_row()
    layout = outer
    window.btn_analyze = button("태그 검수 시작 · 전체 0개", window.start_analysis, primary=True)
    window.btn_analyze.setMinimumHeight(28)
    layout.addWidget(window.btn_analyze)
    window.btn_split = button("애니메이션 파일 분할", window.open_split_dialog)
    window.btn_split.setToolTip("선택한 파일을 용량 제한 없이 태그 경계로 분할합니다.")
    layout.addWidget(window.btn_split)
    window.recent_status = label("파일을 추가해 검수를 시작하세요.", "muted")
    layout.addWidget(window.recent_status)
    window.log_toggle = button("상세 작업 기록", window.toggle_log)
    window.log_toggle.setIcon(line_icon("chevron-right"))
    layout.addWidget(window.log_toggle)
    window.log_box = QTextEdit()
    window.log_box.setReadOnly(True)
    window.log_box.setMinimumHeight(54)
    window.log_box.setMaximumHeight(135)
    window.log_box.textChanged.connect(window.update_recent_status)
    layout.addWidget(window.log_box)
    window.log_box.hide()
    window.update_counts()
    window.update_host_status()
    window.update_replace_preview()


class DictionaryDialog(QDialog):
    def __init__(self, parent, words):
        import main as m
        super().__init__(parent)
        apply_theme()
        self.setWindowTitle("태그 단어 사전")
        fit_window(self, 740, 660)
        self.current_dict = list(words)
        self.typo_rules = dict(getattr(words, "typo_rules", {}))
        layout = QVBoxLayout(self)
        section(layout, "태그 단어 사전")
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        normal = QWidget()
        normal_layout = QVBoxLayout(normal)
        self.search = QLineEdit()
        self.search.setPlaceholderText("정상 단어 검색")
        self.search.textChanged.connect(self.filter_words)
        normal_layout.addWidget(self.search)
        filters = QHBoxLayout()
        self.word_filter = QComboBox()
        self.word_filter.addItems(["전체", "기본", "사용자"])
        self.word_filter.currentIndexChanged.connect(self.filter_words)
        filters.addWidget(self.word_filter)
        self.result_count = label("", "muted")
        filters.addWidget(self.result_count)
        filters.addStretch()
        normal_layout.addLayout(filters)
        self.words = QTableWidget(0, 2)
        self.words.setHorizontalHeaderLabels(["정상 단어", "출처"])
        self.words.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.words.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.words.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.words.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        normal_layout.addWidget(self.words)
        row = QHBoxLayout()
        self.new_word = QLineEdit()
        self.new_word.setPlaceholderText("추가할 정상 단어")
        row.addWidget(self.new_word)
        row.addWidget(button("추가", self.add_word))
        self.remove_words_button = button("사용자 단어 제거", self.remove_words, icon="trash")
        self.remove_words_button.setEnabled(False)
        self.remove_words_button.setToolTip("기본 단어는 제거할 수 없습니다.")
        self.words.itemSelectionChanged.connect(self.update_word_actions)
        row.addWidget(self.remove_words_button)
        normal_layout.addLayout(row)
        normal_layout.addWidget(label("기본 단어는 정상 단어 보호를 위해 제거할 수 없습니다.", "muted"))
        self.tabs.addTab(normal, "정상 단어")
        rules_widget = QWidget()
        rules_layout = QVBoxLayout(rules_widget)
        rules_layout.addWidget(label("기본 오타 규칙 · 보호", "section"))
        self.default_rules = QTableWidget(len(m.DEFAULT_TYPO_CORRECTIONS), 2)
        self.default_rules.setHorizontalHeaderLabels(["잘못된 단어", "올바른 단어"])
        self.default_rules.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.default_rules.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.default_rules.setMaximumHeight(132)
        for row, (source, target) in enumerate(m.DEFAULT_TYPO_CORRECTIONS.items()):
            self.default_rules.setItem(row, 0, QTableWidgetItem(source))
            self.default_rules.setItem(row, 1, QTableWidgetItem(target))
        rules_layout.addWidget(self.default_rules)
        rules_layout.addWidget(label("사용자 오타 규칙 · 저장 후 계속 적용", "section"))
        self.rules = QTableWidget(0, 2)
        configure_word_table(self.rules)
        self.rules.setHorizontalHeaderLabels(["잘못된 단어", "올바른 단어"])
        self.rules.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for source, target in sorted(self.typo_rules.items()):
            self.add_rule(source, target)
        rules_layout.addWidget(self.rules)
        row = QHBoxLayout()
        row.addWidget(button("규칙 추가", lambda: self.add_rule()))
        row.addWidget(button("선택 규칙 제거", self.remove_rule))
        rules_layout.addLayout(row)
        self.tabs.addTab(rules_widget, "오타 교정 규칙")
        self.feedback = label("저장 전 변경은 검수에 반영되지 않습니다.", "muted")
        layout.addWidget(self.feedback)
        row = QHBoxLayout()
        row.addWidget(button("교정 방식 안내", self.explain_rules, icon="circle-question-mark"))
        row.addStretch()
        row.addWidget(button("취소", self.reject))
        row.addWidget(button("변경사항 저장", self.save_and_accept, primary=True))
        layout.addLayout(row)
        self.refresh_words()

    def refresh_words(self):
        import main as m
        self.current_dict = m.merge_dictionary(self.current_dict)
        self.words.setRowCount(len(self.current_dict))
        builtins = {w.casefold() for w in m.DEFAULT_DICTIONARY}
        for row, word in enumerate(sorted(self.current_dict, key=str.casefold)):
            self.words.setItem(row, 0, QTableWidgetItem(word))
            self.words.setItem(row, 1, QTableWidgetItem("기본 · 보호" if word.casefold() in builtins else "사용자"))
        self.filter_words()

    def filter_words(self):
        query = self.search.text().casefold()
        count = 0
        for row in range(self.words.rowCount()):
            source = self.words.item(row, 1)
            mode = self.word_filter.currentText()
            visible = query in self.words.item(row, 0).text().casefold() and (
                mode == '전체' or (source is not None and source.text().startswith(mode)))
            self.words.setRowHidden(row, not visible)
            count += bool(visible)
        self.result_count.setText(f"검색 결과 {count}개 / 전체 {self.words.rowCount()}개")
        self.update_word_actions()

    def update_word_actions(self):
        self.remove_words_button.setEnabled(any(self.words.item(i.row(), 1) and
            self.words.item(i.row(), 1).text() == '사용자' and not self.words.isRowHidden(i.row())
            for i in self.words.selectionModel().selectedRows()))

    def explain_rules(self):
        QMessageBox.information(self, "교정 방식 안내",
            "현재 작업 치환: 이번 검수에서 위에서 아래 순서로 적용\n"
            "영구 오타 규칙: 저장한 잘못된 단어 → 올바른 단어를 다음 검수에도 적용\n"
            "정상 단어 등록: 해당 단어를 오타로 교정하지 않도록 보호\n"
            "이번 검수 무시: 현재 리포트에서만 해당 스펠링 제안을 무시")

    def add_word(self):
        import main as m
        value = self.new_word.text().strip()
        if value.casefold() in m.LEGACY_TYPO_WORDS:
            self.feedback.setText("이 단어는 기본 오타 교정 규칙으로 이동했습니다.")
            return
        if value:
            self.current_dict.append(value)
            self.refresh_words()
            self.new_word.clear()

    def remove_words(self):
        selected = {self.words.item(i.row(), 0).text() for i in self.words.selectionModel().selectedRows()
                    if self.words.item(i.row(), 1).text() == "사용자" and not self.words.isRowHidden(i.row())}
        self.current_dict = [w for w in self.current_dict if w not in selected]
        self.refresh_words()

    def add_rule(self, source="", target=""):
        row = self.rules.rowCount()
        self.rules.insertRow(row)
        self.rules.setItem(row, 0, QTableWidgetItem(source))
        self.rules.setItem(row, 1, QTableWidgetItem(target))

    def remove_rule(self):
        row = self.rules.currentRow()
        if row >= 0:
            self.rules.removeRow(row)

    def save_and_accept(self):
        import main as m
        pairs = [(self.rules.item(r, 0).text(), self.rules.item(r, 1).text()) for r in range(self.rules.rowCount())]
        try:
            self.typo_rules = validate_typo_rules(pairs, self.current_dict, m.DEFAULT_TYPO_CORRECTIONS)
            m.save_lexicon(self.current_dict, self.typo_rules)
        except (ValueError, OSError) as exc:
            self.feedback.setText(str(exc))
            return
        self.accept()


class HostCheck(QThread):
    result = pyqtSignal(object)

    def __init__(self, path, parent):
        super().__init__(parent)
        self.path = path

    def run(self):
        import subprocess
        try:
            result = subprocess.run([self.path, "--version"], capture_output=True, text=True, timeout=8,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            message = (result.stdout.strip() or "Aseprite 실행 확인") if result.returncode == 0 else "실행 실패"
            self.result.emit(HostStatus(path_key(self.path), "success" if result.returncode == 0 else "failed",
                                       message if result.returncode == 0 else result.stderr.strip()))
        except (OSError, subprocess.TimeoutExpired) as exc:
            self.result.emit(HostStatus(path_key(self.path), "failed", str(exc)))


def settings_section(layout, title):
    group = QGroupBox()
    group.setStyleSheet('QGroupBox { margin-top: 0; padding: 2px; }')
    column = QVBoxLayout(group)
    column.addWidget(label(title, 'section'))
    layout.addWidget(group)
    return column


class SettingsDialog(QDialog):
    def __init__(self, parent):
        import main as m
        super().__init__(parent)
        self.window = parent
        self.worker = None
        self.generation = 0
        self.probe_state = status_for_path(parent.aseprite_path, getattr(parent, '_host_state', None))
        self.setWindowTitle("환경 설정")
        fit_window(self, 620, 550)
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)
        layout = QVBoxLayout(content)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.setContentsMargins(0, 0, 8, 0)
        connection = settings_section(layout, "Aseprite 연결")
        connection.addWidget(label("실행 파일 위치"))
        self.path = QLineEdit(parent.aseprite_path)
        connection.addWidget(self.path)
        row = QHBoxLayout()
        self.browse_button = button("찾기", self.browse, icon=QStyle.StandardPixmap.SP_DirOpenIcon)
        row.addWidget(self.browse_button)
        self.check = button("실행 확인", self.check_host)
        row.addWidget(self.check)
        connection.addLayout(row)
        self.status = label(self.probe_state.text, self.probe_state.role)
        connection.addWidget(self.status)
        review = settings_section(layout, "태그 검수 설정")
        review.addWidget(label("정상 단어와 등록된 오타 교정 규칙을 관리합니다.", "muted"))
        review.addWidget(button("태그 단어 사전 관리", lambda: parent.open_dict_editor(self), icon="book-open"))
        from ui_feedback import BackupOptions
        self.backup = BackupOptions(m.load_settings())
        settings_section(layout, "백업 저장 위치").addWidget(self.backup)
        info = settings_section(layout, "프로그램 정보")
        info_row = QHBoxLayout()
        info_row.addWidget(label(m.get_version_text(), "muted"), 1)
        info_row.addWidget(button("버전 정보", lambda: QMessageBox.information(self, "프로그램 정보", m.format_about_message())))
        info.addLayout(info_row)
        row = QHBoxLayout()
        self.cancel_button = button("취소", self.reject)
        self.save_button = button("설정 저장", self.save, primary=True)
        row.addWidget(self.cancel_button)
        row.addWidget(self.save_button)
        outer.addLayout(row)
        self.path.textChanged.connect(self.path_changed)

    def render_status(self):
        self.status.setText(self.probe_state.text)
        self.status.setProperty("role", self.probe_state.role)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

    def path_changed(self):
        self.generation += 1
        self.probe_state = status_for_path(self.path.text())
        self.render_status()

    def receive_probe(self, result, generation):
        if generation != self.generation or result.path != path_key(self.path.text()):
            return
        self.probe_state = result
        self.render_status()

    def enable_controls(self, enabled):
        for widget in (self.path, self.check, self.browse_button, self.save_button, self.cancel_button):
            widget.setEnabled(enabled)

    def browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "Aseprite 실행 파일", self.path.text(), "Executable (*.exe)")
        if path:
            self.path.setText(path)

    def check_host(self):
        if self.worker and self.worker.isRunning():
            return
        current = status_for_path(self.path.text())
        if current.state in ('unset', 'missing'):
            self.probe_state = current
            self.render_status()
            return
        self.enable_controls(False)
        self.probe_state = HostStatus(path_key(self.path.text()), 'checking')
        self.render_status()
        generation = self.generation
        self.worker = HostCheck(self.path.text(), self)
        self.worker.result.connect(lambda result: self.receive_probe(result, generation))
        self.worker.finished.connect(lambda: self.enable_controls(True))
        self.worker.start()

    def save(self):
        import main as m
        if self.worker and self.worker.isRunning():
            return
        path = self.path.text().strip()
        if path != self.window.aseprite_path and not os.path.isfile(path):
            self.status.setText("실행 파일을 찾을 수 없습니다.")
            return
        settings = m.load_settings()
        settings["aseprite_path"] = path
        settings.update(self.backup.values())
        try:
            import backup_policy
            if settings['backup_folder']:
                backup_policy.validate_settings(dict(settings, backup_mode='fixed'))
            m.save_settings(settings)
        except (OSError, ValueError) as exc:
            self.status.setText(str(exc))
            return
        self.window.settings = settings
        self.window.aseprite_path = path
        self.window.path_label.setText(path)
        self.window._host_state = status_for_path(path, self.probe_state)
        self.window.update_host_status()
        self.accept()

    def done(self, result):
        if self.worker and self.worker.isRunning():
            self.status.setText("실행 확인이 끝난 뒤 닫아 주세요.")
            return
        super().done(result)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            event.ignore()
        else:
            super().closeEvent(event)


class IntroductionDiagram(QWidget):
    """Synthetic workflow illustration; no files or resources are processed."""
    def __init__(self, parent=None, *, split_only=False):
        super().__init__(parent)
        self.split_only = split_only
        self.setMinimumSize(290, 165 if split_only else 410)
        self.setAccessibleName("검수 전후 태그 비교, 선택 적용과 백업, 태그 경계 분할 합성 예시")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.split_only:
            painter.translate(0,-245)
        width = self.width()
        gap = 30
        half = (width - gap) / 2

        def box(rect, color="#202432"):
            painter.setPen(QPen(QColor("#393E51"), 1))
            painter.setBrush(QColor(color))
            painter.drawRoundedRect(rect, 6, 6)

        def text(rect, value, color="#F5F3FF", weight=QFont.Weight.Normal):
            font = QFont(self.font())
            font.setWeight(weight)
            painter.setFont(font)
            painter.setPen(QColor(color))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, value)

        left = QRectF(1, 1, half - 1, 205)
        right = QRectF(half + gap, 1, half - 1, 205)
        if not self.split_only:
            box(left)
            box(right)
            text(QRectF(0, 6, half, 26), "검수 전", "#B7B9CB", QFont.Weight.DemiBold)
            text(QRectF(half + gap, 6, half, 26), "변경 제안", "#B7B9CB", QFont.Weight.DemiBold)
        for row, (before, after) in enumerate(() if self.split_only else (("idle", "Idle"), ("Attck", "Attack"), ("walk_start", "Walk_Start"),
                                             ("Idle_(Loop) · Repeat 0", "Idle_(Loop) · Repeat 1"))):
            y = 39 + row * 39
            text(QRectF(12, y, half - 24, 30), before)
            target = QRectF(half + gap + 9, y, half - 18, 30)
            box(target, "#302743")
            text(target, "✓  " + after, "#C5B6FF")
        if not self.split_only:
            text(QRectF(half, 64, gap, 40), "→", "#C5B6FF")
            text(QRectF(0, 210, width, 32), "선택한 변경 → 백업 성공 → 원본 저장", "#B7B9CB")
        text(QRectF(0, 253, width, 28), "태그 경계에서 분할", weight=QFont.Weight.DemiBold)
        for index, name in enumerate(("Idle", "Walk", "Attack", "End")):
            rect = QRectF(index * width / 4 + 2, 286, width / 4 - 4, 38)
            box(rect, "#435A83" if index < 2 else "#7146BD")
            text(rect, name)
        painter.setPen(QPen(QColor("#C5B6FF"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(round(width / 2), 279, round(width / 2), 331)
        text(QRectF(0, 324, half, 28), "↓", "#C5B6FF")
        text(QRectF(half + gap, 324, half, 28), "↓", "#C5B6FF")
        for rect, value in ((QRectF(1, 355, half - 1, 45), "Character_1\nIdle · Walk"),
                            (QRectF(half + gap, 355, half - 1, 45), "Character_2\nAttack · End")):
            box(rect, "#302743")
            text(rect, value)


class IntroductionDialog(QDialog):
    def __init__(self, parent):
        import main as m
        super().__init__(parent)
        self.setWindowTitle(f"{m.APP_NAME} 소개")
        fit_window(self, 640, 530)
        layout = QVBoxLayout(self)
        section(layout, m.APP_NAME, "title")
        layout.addWidget(label("애니메이션 태그를 검수하고, 원하는 태그 사이에서 파일을 나누세요.", "muted"))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        explanation = QVBoxLayout(content)
        explanation.setContentsMargins(0,0,8,0)
        from ui_help import HELP_STYLE, RuleCard
        content.setStyleSheet(HELP_STYLE)
        explanation.setAlignment(Qt.AlignmentFlag.AlignTop)
        explanation.addWidget(RuleCard('01', '태그 검수', 'attack_end', 'Attack_End',
            '이름, 오타, 반복 설정을 확인하고 원하는 변경만 선택해 저장합니다.'))
        explanation.addWidget(label('02  애니메이션 파일 분할', 'section'))
        explanation.addWidget(IntroductionDiagram(split_only=True))
        explanation.addWidget(label('선택한 태그 경계에서 나누고, 원본은 유지합니다.', 'muted'))
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        layout.addWidget(label('원본을 수정하기 전에 백업합니다. 자세한 사용법은 메인 화면의 도움말에서 확인하세요.', 'success'))
        row = QHBoxLayout()
        row.addWidget(button("바로 작업하기", self.accept))
        settings = button("초기 설정", self.open_settings_after_intro, primary=True)
        row.addWidget(settings)
        layout.addLayout(row)

    def open_settings_after_intro(self):
        from PyQt6.QtCore import QTimer
        parent = self.parentWidget()
        self.accept()
        QTimer.singleShot(0, parent.open_settings)
