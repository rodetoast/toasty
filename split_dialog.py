"""Independent split UI; inspection and saving always run off the GUI thread."""

import json
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, QUrl, QSignalBlocker, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QColor, QPainter, QPen
from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QHeaderView, QLabel, QMessageBox,
                             QPushButton, QRadioButton, QTableWidget, QTableWidgetItem,
                             QTabWidget, QTextEdit, QVBoxLayout, QWidget, QStyledItemDelegate, QSpinBox,
                             QStyleOptionViewItem)
from ui_theme import apply_theme, button, line_icon
from split_diagnostics import inspection_reason

import split_engine as engine

MANUAL_MARK_ROLE = Qt.ItemDataRole.UserRole + 1
BOUNDARY_ROLE = Qt.ItemDataRole.UserRole + 2
OUTPUT_ROLE = Qt.ItemDataRole.UserRole + 3
AUTO_CUT_ROLE = Qt.ItemDataRole.UserRole + 4
AUTO_MODE_ROLE = Qt.ItemDataRole.UserRole + 5


def output_color(number):
    return QColor(("#7146BD", "#435A83", "#356B62")[(number - 1) % 3])


STATUS_LABELS = {
    "ready": "분할 가능", "invalid_output_count": "안전 경계 기준 출력 개수 초과 또는 잘못된 개수",
    "auto_success": "자동 분할 완료", "manual_success": "직접 분할 완료",
    "no_tags": "태그 없는 파일", "unsupported_structure": "지원하지 않는 파일 구조",
    "invalid_boundary": "잘못된 분할 경계", "output_conflict": "기존 출력 폴더 존재",
    "save_failed": "저장 실패", "reopen_failed": "Aseprite 재열기 실패",
    "verification_failed": "데이터 보존 검증 실패", "source_changed": "원본 파일 변경 감지",
    "invalid_input": "잘못된 입력", "io_failed": "파일 처리 실패", "publish_failed": "결과 공개 실패",
}


def tag_number_text(output):
    if output.get("tag_range"):
        a, b = output["tag_range"]
        return f"{a}~{b}"
    return ", ".join(map(str, output["tag_indices"]))


def format_result(result):
    lines = [Path(result.source).name, f"원본 경로: {result.source}", STATUS_LABELS.get(result.status, result.status)]
    if result.status in ("auto_success", "manual_success"):
        if not result.original_unchanged or not result.outputs or not all(
                o["verification"] and all(o["verification"].values()) for o in result.outputs):
            return "데이터 보존 검증 실패: 완료 결과의 검증 정보가 없습니다."
        lines.append(f"생성 파일 수: {len(result.outputs)}")
        for output in result.outputs:
            first, last = output["frame_range"]
            lines.extend([f"{Path(output['path']).name}: {output['bytes']:,} bytes",
                          f"태그 번호 {tag_number_text(output)} / 원본 프레임 {first}~{last} / 검증 성공"])
        lines.extend(["모든 결과 파일이 데이터 검증을 통과했습니다.",
                      f"출력 폴더: {Path(result.outputs[0]['path']).parent}", "원본 SHA-256 불변 확인"])
        if result.details.get("cleanup_warning"):
            lines.append(f"임시 폴더 정리 경고: {result.details['cleanup_warning']}")
            lines.append(result.details.get("staging_path", ""))
    else:
        reason = inspection_reason(result)
        if reason:
            lines.append(reason)
            lines.append("검사 상세")
        if result.message:
            lines.append(result.message)
        details = result.details
        if "tag_name" in details:
            lines.append(f"태그: {details['tag_name']} / {details.get('bytes', 0):,} bytes")
        for item in details.get("oversized_ranges", []):
            a, b = item["tag_range"]
            lines.append(f"초과 구간: 태그 {a}~{b} / {item['bytes']:,} bytes")
        extra = {k: v for k, v in details.items() if k not in
                 ("tags", "sha256_before", "sha256_after", "oversized_ranges")}
        if extra:
            lines.append(json.dumps(extra, ensure_ascii=False, indent=2))
    return "\n".join(lines)


class SplitWorker(QThread):
    progress = pyqtSignal(int, str)
    result_ready = pyqtSignal(int, object)

    def __init__(self, jobs, aseprite_path, *, inspect=False, mode="auto", boundaries=None, output_count=2, parent=None):
        super().__init__(parent)
        self.jobs = list(jobs)
        self.aseprite_path = aseprite_path
        self.inspect_only = inspect
        self.mode = mode
        self.boundaries = list(boundaries or [])
        self.output_count = output_count

    def run(self):
        for index, path, digest in self.jobs:
            self.progress.emit(index, "읽기 전용 검사 중" if self.inspect_only else "분할 및 검증 중")
            try:
                if self.inspect_only:
                    result = engine.inspect_file(path, self.aseprite_path, include_small=True)
                else:
                    result = engine.split_file(path, self.aseprite_path, mode=self.mode,
                                               boundaries=self.boundaries, output_count=self.output_count, expected_sha256=digest)
            except Exception as exc:
                result = engine.SplitResult("io_failed", str(path), str(exc))
            self.result_ready.emit(index, result)


class FrameRangeBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ranges = []
        self.setMinimumHeight(46)
        self.setAccessibleName("분할 계획 프레임 구간")

    def set_ranges(self, files):
        self.ranges = [item['frame_range'] for item in files]
        self.setToolTip("프레임 비율 · 실제 용량 비율 아님\n" + " / ".join(f"{a}~{b}" for a, b in self.ranges))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        total = sum(b - a + 1 for a, b in self.ranges)
        if not total:
            return
        left = 0
        covered = 0
        for index, (a, b) in enumerate(self.ranges):
            covered += b - a + 1
            right = round(self.width() * covered / total)
            painter.fillRect(left, 4, max(0, right - left - 2), 34, output_color(index + 1))
            painter.setPen(QColor("#F5F3FF"))
            if right - left > 85:
                painter.drawText(left, 4, right - left - 2, 34, Qt.AlignmentFlag.AlignCenter, f"_{index + 1} · {a}~{b}")
            left = right


class BoundaryDelegate(QStyledItemDelegate):
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if index.column() == 0 and index.data(AUTO_MODE_ROLE):
            option.features &= ~QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        output = index.data(OUTPUT_ROLE)
        if output and index.column() == 0:
            rect = option.rect
            painter.fillRect(rect.left(), rect.top(), 4, rect.height(), output_color(output))
        manual_mark = index.data(MANUAL_MARK_ROLE)
        if manual_mark or index.data(AUTO_CUT_ROLE):
            painter.save()
            painter.setPen(QPen(QColor("#9F87E4"), 2, Qt.PenStyle.DashLine) if manual_mark
                           else QPen(output_color(output), 2))
            painter.drawLine(option.rect.bottomLeft(), option.rect.bottomRight())
            painter.restore()


class SplitDialog(QDialog):
    log_signal = pyqtSignal(str)

    def __init__(self, parent, files, aseprite_path, *, auto_inspect=True):
        super().__init__(parent)
        apply_theme()
        self.setWindowTitle("애니메이션 파일 분할")
        available = self.screen().availableGeometry()
        self.resize(min(1060, available.width() - 40), min(820, available.height() - 60))
        self.files = list(dict.fromkeys(str(Path(f).resolve()) for f in files))
        self.aseprite_path = aseprite_path
        self.records = {}
        self.results = {}
        self.worker = None
        self.busy = False
        self._populating = False
        self._tag_file_index = None
        self._file_boundaries = {}
        self._selected_groups = []
        outer = QVBoxLayout(self)
        content = QWidget()
        outer.addWidget(content, 1)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        self.file_table = QTableWidget(len(self.files), 5)
        self.file_table.setHorizontalHeaderLabels(["파일명", "실제 용량 (bytes)", "상태", "태그 수", "프레임 수"])
        self.file_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.file_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.file_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.file_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 5):
            self.file_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.file_table.setMaximumHeight(min(170, 40 + len(self.files) * 34))
        for row, path in enumerate(self.files):
            for col, text in enumerate([Path(path).name, "검사 대기", "검사 대기", "-", "-"]):
                item = QTableWidgetItem(text)
                item.setToolTip(path)
                self.file_table.setItem(row, col, item)
        self.file_table.currentCellChanged.connect(self._select_file)
        layout.addWidget(self.file_table)
        self.info_label = QLabel("용량 제한 없음 · 원본 유지 · 태그 경계에서 분할")
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)
        modes = QHBoxLayout()
        self.auto_radio = QRadioButton("자동 분할")
        self.manual_radio = QRadioButton("직접 분할")
        self.auto_radio.setText("자동 분할 · 대상 목록")
        self.manual_radio.setText("직접 분할 · 현재 파일")
        self.auto_radio.setChecked(True)
        self.manual_radio.setToolTip("선택한 파일 하나를 직접 분할합니다.")
        self.auto_radio.setToolTip("목록의 파일들을 자동 분할합니다.")
        self.auto_radio.toggled.connect(self.update_preview)
        self.manual_radio.toggled.connect(self.update_preview)
        modes.addWidget(self.auto_radio)
        modes.addWidget(self.manual_radio)
        modes.addStretch()
        layout.addLayout(modes)
        self.auto_count_area = QWidget()
        count_row = QHBoxLayout(self.auto_count_area)
        count_row.setContentsMargins(0, 0, 0, 0)
        count_row.addWidget(QLabel("자동 출력 파일 수 · 파일마다 적용"))
        self.output_count = QSpinBox()
        self.output_count.setRange(2, 65535)
        self.output_count.setValue(2)
        self.output_count.setFixedWidth(90)
        self.output_count.setMinimumHeight(30)
        self.output_count.valueChanged.connect(self.update_preview)
        count_row.addWidget(self.output_count)
        count_row.addWidget(QLabel("파일별 안전 경계 기준 · 초과 시 이유 표시"))
        layout.addWidget(self.auto_count_area)
        self.tag_table = QTableWidget(0, 6)
        self.tag_table.setObjectName("splitTagTable")
        self.tag_table.verticalHeader().hide()
        self.file_table.verticalHeader().hide()
        self.tag_table.verticalHeader().setDefaultSectionSize(29)
        self.tag_table.setItemDelegate(BoundaryDelegate(self.tag_table))
        self.tag_table.setHorizontalHeaderLabels(["이 태그 뒤 분할", "순번", "태그 이름", "시작", "종료", "프레임 수"])
        self.tag_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tag_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        for col in (0, 1, 3, 4, 5):
            self.tag_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.tag_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tag_table.setColumnWidth(0, 132)
        self.tag_table.itemChanged.connect(self.update_preview)
        layout.addWidget(self.tag_table, 2)
        self.frame_bar = FrameRangeBar(self)
        layout.addWidget(self.frame_bar)
        layout.addWidget(QLabel("프레임 비율 · 용량 제한 없음 · 원본 유지 / 별도 _split 폴더"))
        self.tabs = QTabWidget()
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setMaximumHeight(150)
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        plan_widget = QWidget()
        plan_layout = QVBoxLayout(plan_widget)
        self.plan_status = QLabel("읽기 전용 검사 대기")
        self.plan_status.setTextFormat(Qt.TextFormat.PlainText)
        self.plan_status.setWordWrap(True)
        plan_layout.addWidget(self.plan_status)
        self.plan_table = QTableWidget(0, 4)
        self.plan_table.setHorizontalHeaderLabels(["출력 파일", "원본 태그 번호", "원본 프레임", "용량"])
        self.plan_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.plan_table.verticalHeader().hide()
        self.plan_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 4):
            self.plan_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        plan_layout.addWidget(self.plan_table)
        self.detail_toggle = button("상세 태그 목록", self.toggle_plan_details, icon="chevron-right")
        plan_layout.addWidget(self.detail_toggle)
        plan_layout.addWidget(self.preview_text)
        self.preview_text.hide()
        self.tabs.addTab(plan_widget, "분할 계획")
        self.tabs.addTab(self.result_text, "실행 결과")
        self.tabs.setMaximumHeight(300)
        self.tabs.currentChanged.connect(self.resize_plan_region)
        layout.addWidget(self.tabs, 1)
        self.progress_label = QLabel("읽기 전용 검사 대기")
        outer.addWidget(self.progress_label)
        buttons = QHBoxLayout()
        self.execute_button = QPushButton("분할 실행")
        self.execute_button.setProperty("role", "primary")
        self.execute_button.clicked.connect(self.execute)
        self.folder_button = QPushButton("결과 폴더 열기")
        self.folder_button.clicked.connect(self.open_folder)
        self.close_button = QPushButton("닫기")
        self.close_button.clicked.connect(self.reject)
        buttons.addWidget(self.folder_button)
        buttons.addStretch()
        buttons.addWidget(self.execute_button)
        buttons.addWidget(self.close_button)
        outer.addLayout(buttons)
        self.folder_button.setEnabled(False)
        self.execute_button.setEnabled(False)
        if self.files:
            self.file_table.selectRow(0)
        if auto_inspect and self.files:
            self.start_inspection()

    def start_inspection(self):
        jobs = [(i, path, None) for i, path in enumerate(self.files)]
        self._start_worker(SplitWorker(jobs, self.aseprite_path, inspect=True, parent=self))

    def toggle_plan_details(self):
        self.preview_text.setVisible(not self.preview_text.isVisible())
        self.detail_toggle.setIcon(line_icon('chevron-down' if self.preview_text.isVisible() else 'chevron-right'))
        self.resize_plan_region()

    def resize_plan_region(self, *args):
        self.tabs.setMaximumHeight(450 if self.preview_text.isVisible() and self.tabs.currentIndex() == 0 else
                                  340 if self.tabs.currentIndex() == 1 else 300)

    def _start_worker(self, worker):
        if self.busy:
            return
        self.worker = worker
        self.busy = True
        self._enable_controls()
        worker.progress.connect(self._progress)
        worker.result_ready.connect(self._receive_result)
        worker.finished.connect(self._finished)
        worker.start()

    def _progress(self, index, text):
        self.file_table.item(index, 2).setText(text)
        self.progress_label.setText(f"{index + 1}/{len(self.files)}: {Path(self.files[index]).name} - {text}")

    def _receive_result(self, index, result):
        if self.worker.inspect_only:
            self.records[index] = result
            for col, key in ((1, "bytes"), (3, "tag_count"), (4, "frame_count")):
                value = result.details.get(key)
                self.file_table.item(index, col).setText(f"{value:,}" if value is not None else "-")
        else:
            self.results[index] = result
            self.log_signal.emit(f"{Path(result.source).name}: {STATUS_LABELS.get(result.status, result.status)}")
        state = ("안전 경계 없음" if result.status == "ready" and result.details.get("max_outputs") == 1
                 else STATUS_LABELS.get(result.status, result.status))
        self.file_table.item(index, 2).setText(state)
        self.file_table.item(index, 2).setToolTip(inspection_reason(result))
        self._render_results()
        if index == self.current_index():
            self._select_file()

    def _finished(self):
        self.busy = False
        self.progress_label.setText("읽기 전용 검사 완료" if self.worker.inspect_only else "파일별 처리 완료")
        self._enable_controls()
        self.update_preview()
        if not self.worker.inspect_only:
            self.tabs.setCurrentWidget(self.result_text)

    def current_index(self):
        return self.file_table.currentRow()

    def boundaries(self):
        return [row + 1 for row in range(self.tag_table.rowCount())
                if self.tag_table.item(row, 0).data(BOUNDARY_ROLE)[0] == "safe"
                and self.tag_table.item(row, 0).checkState() == Qt.CheckState.Checked]

    def _select_file(self, *args):
        index = self.current_index()
        record = self.records.get(index)
        if self._tag_file_index is not None:
            self._file_boundaries[self._tag_file_index] = self.boundaries()
        if record is None:
            self._selected_groups = []
            self._populating = True
            self.tag_table.setRowCount(0)
            self._tag_file_index = None
            self._populating = False
            self.preview_text.clear()
            self.plan_table.setRowCount(0)
            self.plan_status.setText("읽기 전용 검사 대기")
            self.frame_bar.set_ranges([])
            self._enable_controls()
            return
        self._populating = True
        old_boundaries = self._file_boundaries.get(index, [])
        self._tag_file_index = index
        tags = record.details.get("tags", [])
        self._selected_groups = (engine.validate_tags(record.details["frame_count"], tags)
                                 if record.status == "ready" else [])
        rows = engine.boundary_rows(tags, self._selected_groups) if self._selected_groups else {}
        self.tag_table.setRowCount(len(tags))
        for row, tag in enumerate(tags):
            availability, blocker = rows.get(row + 1, ("end", None))
            edge = tag["last"]
            if availability == "crossing":
                crossing = tags[blocker - 1]
                description = f"{edge}프레임 뒤 불가 · {crossing['name']} ({crossing['first']}~{crossing['last']}) 태그를 가로지릅니다."
                status = "겹침 · 불가"
            elif availability == "safe":
                description = f"안전 경계 · {edge}프레임 뒤"
                status = f"가능 · {edge} 뒤"
            elif availability == "duplicate":
                description = f"{edge}프레임 뒤는 같은 위치의 '가능' 행에서 선택합니다."
                status = "같은 경계"
            else:
                description = "파일이 끝나는 지점은 분할할 수 없습니다."
                status = "파일 끝"
            check = QTableWidgetItem(status)
            check.setData(BOUNDARY_ROLE, (availability, status, description, edge))
            check.setToolTip(description)
            flags = Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsSelectable
            if availability == "safe":
                flags |= Qt.ItemFlag.ItemIsEnabled
            check.setFlags(flags)
            check.setCheckState(Qt.CheckState.Checked if availability == "safe" and row + 1 in old_boundaries else Qt.CheckState.Unchecked)
            self.tag_table.setItem(row, 0, check)
            for col, value in enumerate([row + 1, tag["name"], tag["first"], tag["last"],
                                         tag["last"] - tag["first"] + 1], 1):
                item = QTableWidgetItem(str(value))
                item.setToolTip(f"{value}\n{description}")
                self.tag_table.setItem(row, col, item)
        d = record.details
        groups = [f"{g['first']}~{g['last']}" for g in self._selected_groups if len(g["indices"]) > 1]
        group_text = ("\n겹침 묶음 (프레임): " + ", ".join(groups[:5]) + (" …" if len(groups)>5 else "")) if groups else ""
        self.info_label.setToolTip(", ".join(groups))
        self.info_label.setText(f"{Path(record.source).name} | 실제 용량: {d.get('bytes', 0):,} bytes | "
                                "용량 제한 없음 | "
                                f"태그: {d.get('tag_count', '-')} | 프레임: {d.get('frame_count', '-')} | "
                                f"최대 출력: {len(self._selected_groups) or '-'}개{group_text}")
        self._populating = False
        self.update_preview()

    def update_preview(self, *args):
        if self._populating:
            return
        self.frame_bar.set_ranges([])
        self.plan_table.setRowCount(0)
        record = self.records.get(self.current_index())
        if record is None:
            return
        files = []
        if record.status != "ready":
            self.preview_text.setPlainText(format_result(record))
            self.plan_status.setText(inspection_reason(record) or STATUS_LABELS.get(record.status, record.status))
            self.detail_toggle.setText("검사 상세")
            self.plan_table.hide()
        else:
            self.detail_toggle.setText("상세 태그 목록")
            self.plan_table.show()
            try:
                if len(self._selected_groups) == 1:
                    raise engine.SplitFailure("invalid_boundary", "안전한 분할 경계가 없습니다. 최대 출력 1개입니다.")
                plan = engine.preview_plan(record.source, record.details["tags"], record.details["frame_count"],
                                           mode="manual" if self.manual_radio.isChecked() else "auto",
                                           boundaries=self.boundaries(), output_count=self.output_count.value())
                lines = [f"{'직접' if self.manual_radio.isChecked() else '자동'} 분할: {len(plan['files'])}개 구간 · 실행과 동일한 계획"]
                files = plan['files']
                self.frame_bar.set_ranges(files)
                self.plan_status.setText(lines[0])
                self.plan_table.setRowCount(len(plan['files']))
                self.plan_table.setMaximumHeight(min(220, 40 + len(plan['files']) * 32))
                for row, output in enumerate(plan['files']):
                    first, last = output['frame_range']
                    ids = tag_number_text(output)
                    short_ids = ids if len(ids) <= 34 else f"{len(output['tag_indices'])}개 · 번호 펼쳐 보기"
                    for col, text in enumerate((output['name'], short_ids, f"{first}~{last}", "저장 후 확인")):
                        item = QTableWidgetItem(text)
                        item.setToolTip(ids + "\n" + ", ".join(output['tag_names']))
                        self.plan_table.setItem(row, col, item)
                for output in plan["files"]:
                    first, last = output["frame_range"]
                    lines.extend([f"\n{output['name']} | 태그 번호 {tag_number_text(output)} | 프레임 {first}~{last}",
                                  "용량: 저장 후 확인", ", ".join(output["tag_names"])])
                self.preview_text.setPlainText("\n".join(lines))
            except engine.SplitFailure as exc:
                self.preview_text.setPlainText(str(exc))
                self.plan_status.setText(self.preview_text.toPlainText())
        self._render_tag_plan(files)
        self._enable_controls()

    def _render_tag_plan(self, files):
        manual = self.manual_radio.isChecked()
        assignments = {tag_index: (number, output["frame_range"])
                       for number, output in enumerate(files, 1)
                       for tag_index in output["tag_indices"]} if not manual else {}
        with QSignalBlocker(self.tag_table):
            self.tag_table.horizontalHeaderItem(0).setText("이 태그 뒤 분할" if manual else "출력 구간")
            for row in range(self.tag_table.rowCount()):
                item = self.tag_table.item(row, 0)
                availability, status, description, edge = item.data(BOUNDARY_ROLE)
                output, frame_range = assignments.get(row + 1, (None, None))
                cut = bool(output and output < len(files) and availability == "safe" and edge == frame_range[1])
                if not manual:
                    status = f"출력 {output}" if output else "계획 없음"
                    if cut:
                        status += " · 경계"
                    if output:
                        first, last = frame_range
                        description = f"출력 {output} · 원본 {first}~{last}프레임\n{description}"
                item.setText(status)
                item.setToolTip(description)
                item.setData(AUTO_MODE_ROLE, not manual)
                marked = manual and availability == "safe" and item.checkState() == Qt.CheckState.Checked
                for col in range(self.tag_table.columnCount()):
                    cell = self.tag_table.item(row, col)
                    cell.setData(OUTPUT_ROLE, output)
                    cell.setData(AUTO_CUT_ROLE, cut)
                    cell.setData(MANUAL_MARK_ROLE, marked)
                    if col:
                        cell.setToolTip(f"{cell.text()}\n{description}")

    def _lock_boundary_edits(self):
        manual = self.manual_radio.isChecked()
        with QSignalBlocker(self.tag_table):
            for row in range(self.tag_table.rowCount()):
                item = self.tag_table.item(row, 0)
                safe = item.data(BOUNDARY_ROLE)[0] == "safe"
                flags = Qt.ItemFlag.ItemIsSelectable
                if not manual or safe:
                    flags |= Qt.ItemFlag.ItemIsEnabled
                if manual and safe and not self.busy:
                    flags |= Qt.ItemFlag.ItemIsUserCheckable
                item.setFlags(flags)

    def _enable_controls(self):
        self.auto_radio.setEnabled(not self.busy)
        self.auto_count_area.setVisible(self.auto_radio.isChecked())
        self.output_count.setEnabled(not self.busy and self.auto_radio.isChecked())
        selected = self.records.get(self.current_index())
        self.manual_radio.setEnabled(not self.busy and selected is not None and selected.status == "ready" and len(self._selected_groups) > 1)
        self.close_button.setEnabled(not self.busy)
        self._lock_boundary_edits()
        can_execute = any(r.status == "ready" and r.details.get("max_outputs", len(r.details.get("tags", ()))) > 1
                          for r in self.records.values())
        if self.manual_radio.isChecked():
            can_execute = selected is not None and selected.status == "ready" and bool(self.boundaries())
        self.execute_button.setEnabled(not self.busy and can_execute)
        result = self.results.get(self.current_index())
        self.folder_button.setEnabled(not self.busy and result is not None and bool(result.outputs)
                                      and result.status in ("auto_success", "manual_success"))

    def execute(self):
        if self.busy or not self.execute_button.isEnabled():
            return
        manual = self.manual_radio.isChecked()
        jobs = [(i, r.source, r.details.get("sha256_before")) for i, r in sorted(self.records.items())
                if r.status == "ready" and (not manual or i == self.current_index())]
        message = "\n".join(f"{Path(path).name}: {self.records[i].details['bytes']:,} bytes" for i, path, _ in jobs)
        message += (f"\n\n분할 방식: {'직접 분할' if manual else '자동 분할'}\n" +
                    (f"파일별 출력 개수: {self.output_count.value()}개\n" if not manual else f"선택 경계: {self.boundaries()}\n") +
                    "원본 파일은 변경되지 않습니다.\n결과는 각 원본의 별도 _split 폴더에 저장됩니다.")
        confirmation = QMessageBox(self)
        confirmation.setWindowTitle("분할 실행 확인")
        confirmation.setIcon(QMessageBox.Icon.Question)
        confirmation.setText(message)
        run_button = confirmation.addButton("실행", QMessageBox.ButtonRole.AcceptRole)
        cancel_button = confirmation.addButton("취소", QMessageBox.ButtonRole.RejectRole)
        confirmation.setDefaultButton(cancel_button)
        confirmation.exec()
        if confirmation.clickedButton() != run_button:
            return
        self.results.clear()
        self._render_results()
        for index, _, _ in jobs:
            self.file_table.item(index, 2).setText("처리 대기")
        self._start_worker(SplitWorker(jobs, self.aseprite_path, mode="manual" if manual else "auto",
                                      boundaries=self.boundaries(), output_count=self.output_count.value(), parent=self))

    def _render_results(self):
        lines = []
        for index, record in sorted(self.records.items()):
            result = self.results.get(index, record)
            if result.status == "ready":
                continue
            lines.append(f"원본 용량: {record.details.get('bytes', 0):,} bytes\n{format_result(result)}")
        self.result_text.setPlainText("\n\n".join(lines))

    def open_folder(self):
        result = self.results.get(self.current_index())
        if result and result.outputs and result.status in ("auto_success", "manual_success"):
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(result.outputs[0]["path"]).parent)))

    def reject(self):
        if self.busy:
            self.notify_busy_close()
        else:
            super().reject()

    def accept(self):
        if self.busy:
            self.notify_busy_close()
        else:
            super().accept()

    def done(self, result):
        if self.busy:
            self.notify_busy_close()
        else:
            super().done(result)

    def notify_busy_close(self):
        self.progress_label.setText("작업 중에는 종료할 수 없습니다. 작업 완료 후 닫아 주세요.")

    def closeEvent(self, event):
        if self.busy:
            self.notify_busy_close()
            event.ignore()
        else:
            super().closeEvent(event)
