# Windows 실사용 개선 화면

2026-12-02 · Aseprite Tag Tools v0.4.0 개발 소스 · [구현·검증 범위](../../USABILITY_CLEANUP_IMPLEMENTATION.md)

실제 PyQt6 화면입니다. 공개 가능한 합성 파일명과 격리 설정만 사용했습니다.
고정 백업 화면의 경로는 표시용 예시이고, 분할 진단은 합성 태그 범위를 실제 검사기에 전달한 결과입니다.
캡처에서는 파일을 저장하거나 기존 설정을 변경하지 않습니다.

| 화면 | 100% | 200% |
| --- | --- | --- |
| 빈 파일 목록 | [보기](100/workspace-empty.png) | [보기](200/workspace-empty.png) |
| 좁은 작업창·치환 예시 | [보기](100/workspace-narrow.png) | [보기](200/workspace-narrow.png) |
| 설정·사전·고정 경로 | [보기](100/settings.png) | [보기](200/settings.png) |
| 원본 옆 백업 | [보기](100/save-local.png) | [보기](200/save-local.png) |
| 고정 위치 백업 | [보기](100/save-fixed.png) | [보기](200/save-fixed.png) |
| 겹치는 태그 진단 | [보기](100/split-diagnostic.png) | [보기](200/split-diagnostic.png) |
| 간소화된 최초 소개 | [보기](100/introduction.png) | [보기](200/introduction.png) |
| 같은 창의 도움말 주제 목록 | [보기](100/help-topics.png) | [보기](200/help-topics.png) |
| 검수 전후 카드 | [보기](100/help-review.png) | [보기](200/help-review.png) |

![환경 설정](100/settings.png)

![백업 방식 선택](100/save-fixed.png)

![분할 거부 사유](100/split-diagnostic.png)

Windows 네이티브 제목·아이콘 핸들·그룹 ID와 스크롤바의 비중첩 위치는 별도 실창 검사로 확인했습니다.
위 Qt 캡처에는 Windows 작업표시줄이 없으므로 작업표시줄 시각 검증 증거가 아닙니다.
