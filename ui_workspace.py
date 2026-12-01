"""Work-focused widget composition, settings and explicitly saved lexicon editing."""
import os
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QTabWidget, QMessageBox,
    QTextEdit, QScrollArea, QAbstractItemView, QFileDialog, QStyle)

from ui_theme import apply_theme, button, fit_window
from dictionary_rules import validate_typo_rules


def label(text, role=None):
    widget = QLabel(text)
    widget.setWordWrap(True)
    if role:
        widget.setProperty("role", role)
    return widget


def section(layout, title):
    row = QHBoxLayout()
    row.addWidget(label(title, "title"))
    row.addStretch()
    layout.addLayout(row)
    return row


def build_workspace(window):
    import main as m
    apply_theme()
    root = QWidget()
    window.setCentralWidget(root)
    layout = QVBoxLayout(root)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(10)
    header = section(layout, m.APP_NAME)
    header.addWidget(button("도움말", window.show_introduction, icon=QStyle.StandardPixmap.SP_DialogHelpButton))
    header.addWidget(button("설정", window.open_settings, icon=QStyle.StandardPixmap.SP_FileDialogDetailedView))
    window.version_label = label(m.get_version_text(), "muted")
    window.version_label.hide()
    window.path_label = label(window.aseprite_path, "muted")
    window.path_label.hide()
    window.host_status = label("", "muted")
    layout.addWidget(window.host_status)
    outer = layout
    window.workspace_scroll = QScrollArea()
    window.workspace_scroll.setWidgetResizable(True)
    body = QWidget()
    window.workspace_scroll.setWidget(body)
    outer.addWidget(window.workspace_scroll, 1)
    layout = QVBoxLayout(body)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(10)
    toolbar = section(layout, "작업 파일")
    toolbar.addWidget(button("파일 추가", window.choose_files, icon=QStyle.StandardPixmap.SP_FileIcon))
    toolbar.addWidget(button("폴더 추가", window.choose_folder, icon=QStyle.StandardPixmap.SP_DirIcon))
    window.file_list = m.DropListWidget()
    window.file_list.setMinimumHeight(100)
    window.file_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    window.file_list.files_dropped.connect(window.add_files)
    window.file_list.itemSelectionChanged.connect(window.update_counts)
    layout.addWidget(window.file_list, 1)
    window.empty_hint = label(".ase / .aseprite 파일 또는 폴더를 놓으세요", "muted")
    layout.addWidget(window.empty_hint)
    counts = QHBoxLayout()
    window.file_counts = label("전체 0개 · 선택 0개", "muted")
    counts.addWidget(window.file_counts)
    counts.addStretch()
    counts.addWidget(button("목록에서 제거", window.remove_selected_files, icon=QStyle.StandardPixmap.SP_TrashIcon))
    layout.addLayout(counts)
    window.replace_toggle = button("사용자 지정 단어 치환 · 0개", window.toggle_replace)
    layout.addWidget(window.replace_toggle)
    window.content_scroll = QScrollArea()
    window.content_scroll.setWidgetResizable(True)
    window.content_scroll.setMaximumHeight(255)
    window.replace_panel = QWidget()
    rules = QVBoxLayout(window.replace_panel)
    rules.setContentsMargins(0, 0, 0, 0)
    window.replace_table = QTableWidget(0, 2)
    window.replace_table.setHorizontalHeaderLabels(["찾을 단어", "바꿀 단어"])
    window.replace_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    window.replace_table.setMinimumHeight(85)
    window.replace_table.setMaximumHeight(110)
    window.replace_table.verticalHeader().setDefaultSectionSize(32)
    rules.addWidget(window.replace_table)
    actions = QHBoxLayout()
    actions.addWidget(button("규칙 추가", window.add_replace_row))
    actions.addWidget(button("선택 규칙 제거", window.del_replace_row))
    rules.addLayout(actions)
    window.replace_example = QLineEdit("chase_attck_End")
    window.replace_example.setPlaceholderText("변환 예시 태그")
    window.replace_example.textChanged.connect(window.update_replace_preview)
    rules.addWidget(window.replace_example)
    window.replace_preview = label("", "muted")
    rules.addWidget(window.replace_preview)
    window.content_scroll.setWidget(window.replace_panel)
    layout.addWidget(window.content_scroll)
    window.content_scroll.hide()
    window.replace_table.itemChanged.connect(window.update_replace_preview)
    window.add_replace_row()
    layout.addWidget(button("태그 단어 사전", window.open_dict_editor))
    layout = outer
    window.btn_analyze = button("태그 검수 시작 · 전체 0개", window.start_analysis, primary=True)
    window.btn_analyze.setMinimumHeight(28)
    layout.addWidget(window.btn_analyze)
    window.btn_split = button("파일 용량 검사 및 분할", window.open_split_dialog)
    window.btn_split.setToolTip("선택한 파일만 용량 검사 및 분할합니다.")
    layout.addWidget(window.btn_split)
    window.recent_status = label("파일을 추가해 검수를 시작하세요.", "muted")
    layout.addWidget(window.recent_status)
    window.log_toggle = button("상세 작업 기록", window.toggle_log)
    layout.addWidget(window.log_toggle)
    window.log_box = QTextEdit()
    window.log_box.setReadOnly(True)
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
        row.addWidget(button("사용자 단어 제거", self.remove_words))
        normal_layout.addLayout(row)
        self.tabs.addTab(normal, "정상 단어")
        rules_widget = QWidget()
        rules_layout = QVBoxLayout(rules_widget)
        rules_layout.addWidget(label("기본 규칙: Attck → Attack · Recovry → Recovery · Chanelling → Channeling", "muted"))
        self.rules = QTableWidget(0, 2)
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
        row.addStretch()
        row.addWidget(button("취소", self.reject))
        row.addWidget(button("변경사항 저장", self.save_and_accept, primary=True))
        layout.addLayout(row)
        self.refresh_words()

    def refresh_words(self):
        import main as m
        self.current_dict = m.normalize_words(m.DEFAULT_DICTIONARY + self.current_dict)
        self.words.setRowCount(len(self.current_dict))
        builtins = {w.casefold() for w in m.DEFAULT_DICTIONARY}
        for row, word in enumerate(sorted(self.current_dict, key=str.casefold)):
            self.words.setItem(row, 0, QTableWidgetItem(word))
            self.words.setItem(row, 1, QTableWidgetItem("기본" if word.casefold() in builtins else "사용자"))
        self.filter_words()

    def filter_words(self):
        query = self.search.text().casefold()
        for row in range(self.words.rowCount()):
            self.words.setRowHidden(row, query not in self.words.item(row, 0).text().casefold())

    def add_word(self):
        value = self.new_word.text().strip()
        if value:
            self.current_dict.append(value)
            self.refresh_words()
            self.new_word.clear()

    def remove_words(self):
        selected = {self.words.item(i.row(), 0).text() for i in self.words.selectionModel().selectedRows()
                    if self.words.item(i.row(), 1).text() == "사용자"}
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
    result = pyqtSignal(str)

    def __init__(self, path, parent):
        super().__init__(parent)
        self.path = path

    def run(self):
        import subprocess
        try:
            result = subprocess.run([self.path, "--version"], capture_output=True, text=True, timeout=8,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            message = (result.stdout.strip() or "Aseprite 실행 확인") if result.returncode == 0 else "실행 실패"
            self.result.emit("실행 확인: " + message if result.returncode == 0 else "실행 실패: " + result.stderr.strip())
        except (OSError, subprocess.TimeoutExpired) as exc:
            self.result.emit("실행 확인 실패: " + str(exc))


class SettingsDialog(QDialog):
    def __init__(self, parent):
        import main as m
        super().__init__(parent)
        self.window = parent
        self.worker = None
        self.setWindowTitle("환경 설정")
        fit_window(self, 620, 480)
        layout = QVBoxLayout(self)
        section(layout, "환경 설정")
        layout.addWidget(label("Aseprite 실행 파일"))
        self.path = QLineEdit(parent.aseprite_path)
        self.path.textChanged.connect(lambda: self.status.setText("경로 변경됨 · 실행 미확인"))
        layout.addWidget(self.path)
        row = QHBoxLayout()
        self.browse_button = button("찾기", self.browse, icon=QStyle.StandardPixmap.SP_DirOpenIcon)
        row.addWidget(self.browse_button)
        self.check = button("실행 확인", self.check_host)
        row.addWidget(self.check)
        layout.addLayout(row)
        self.status = label("경로 존재 · 실행 미확인" if os.path.isfile(parent.aseprite_path) else "실행 파일을 지정해 주세요.", "muted")
        layout.addWidget(self.status)
        layout.addWidget(button("태그 단어 사전", parent.open_dict_editor))
        layout.addWidget(label("태그 저장: 원본 옆 .aseprite_backup 백업 후 저장·검증\n분할: 원본 유지 · 별도 _split 폴더 · 파일당 10,000,000 bytes", "muted"))
        layout.addWidget(label(m.get_version_text(), "muted"))
        layout.addWidget(button("버전 정보", parent.show_about))
        layout.addStretch()
        row = QHBoxLayout()
        row.addWidget(button("취소", self.reject))
        row.addWidget(button("설정 저장", self.save, primary=True))
        layout.addLayout(row)

    def browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "Aseprite 실행 파일", self.path.text(), "Executable (*.exe)")
        if path:
            self.path.setText(path)

    def check_host(self):
        if self.worker and self.worker.isRunning():
            return
        self.check.setEnabled(False)
        self.path.setEnabled(False)
        self.browse_button.setEnabled(False)
        self.status.setText("실행 확인 중…")
        self.worker = HostCheck(self.path.text(), self)
        self.worker.result.connect(self.status.setText)
        self.worker.finished.connect(lambda: self.check.setEnabled(True))
        self.worker.finished.connect(lambda: self.path.setEnabled(True))
        self.worker.finished.connect(lambda: self.browse_button.setEnabled(True))
        self.worker.start()

    def save(self):
        import main as m
        if self.worker and self.worker.isRunning():
            return
        path = self.path.text().strip()
        if not os.path.isfile(path):
            self.status.setText("실행 파일을 찾을 수 없습니다.")
            return
        settings = m.load_settings()
        settings["aseprite_path"] = path
        try:
            m.save_settings(settings)
        except OSError as exc:
            self.status.setText(str(exc))
            return
        self.window.settings = settings
        self.window.aseprite_path = path
        self.window.path_label.setText(path)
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


class IntroductionDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Aseprite Tag Master 소개")
        fit_window(self, 600, 460)
        layout = QVBoxLayout(self)
        section(layout, "Aseprite Tag Master")
        layout.addWidget(label("태그 검수", "title"))
        layout.addWidget(label("idle → Idle\nAttck → Attack\nIdle_(Loop) · Repeat 0 → 1"))
        layout.addWidget(label("선택한 변경만 적용 · 백업 후 원본 저장", "muted"))
        layout.addSpacing(16)
        layout.addWidget(label("태그 경계 분할", "title"))
        layout.addWidget(label("[ Idle | Walk ]  /  [ Attack | End ]"))
        layout.addWidget(label("각 결과 10MB 이하 검증 · 원본 유지 · 별도 _split 폴더", "muted"))
        layout.addStretch()
        row = QHBoxLayout()
        row.addWidget(button("바로 작업하기", self.accept))
        row.addWidget(button("초기 설정", lambda: (self.accept(), parent.open_settings()), primary=True))
        layout.addLayout(row)
