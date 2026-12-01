"""Session-only executable probe state, bound to the exact normalized path."""
import os
from dataclasses import dataclass


def path_key(path):
    return os.path.normcase(os.path.abspath(path)) if path.strip() else ""


@dataclass(frozen=True)
class HostStatus:
    path: str
    state: str
    detail: str = ""

    @property
    def text(self):
        return {"unset": "미설정 · Aseprite 실행 파일을 지정해 주세요.",
                "missing": "경로 없음 · 실행 파일을 찾을 수 없습니다.",
                "unverified": "경로 존재 · 실행 미확인",
                "checking": "실행 확인 중…",
                "success": "실행 확인: 응답 확인 완료",
                "failed": "실행 확인 실패"}[self.state] + (" · " + self.detail if self.detail else "")

    @property
    def role(self):
        return "success" if self.state == "success" else "warning" if self.state in ("missing", "failed") else "muted"


def status_for_path(path, previous=None):
    key = path_key(path)
    if not key:
        return HostStatus(key, "unset")
    if not os.path.isfile(path):
        return HostStatus(key, "missing")
    if previous and previous.path == key and previous.state in ("success", "failed"):
        return previous
    return HostStatus(key, "unverified")
