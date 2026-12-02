# 검수 판단과 컴팩트 작업창

2026-12-02 · Aseprite Tag Tools v0.4.0 개발판 · [구현과 검증](../../REVIEW_DECISION_UX.md)

실제 Qt 위젯, 공개 가능한 합성 태그와 경로만 사용했습니다. Qt 화면 캡처에서 리포트와
팝업은 대표 논리 크기로 맞췄습니다. 기본 크기는 별도로 실제 Windows에서 확인했습니다.

| 화면 | 100% | 200% |
| --- | --- | --- |
| 컴팩트 메인 | [보기](100/compact-workspace.png) | [보기](200/compact-workspace.png) |
| 치환과 작업 기록을 펼친 메인 | [보기](100/compact-expanded.png) | [보기](200/compact-expanded.png) |
| 미확인 안내와 행 버튼 | [보기](100/review-pending.png) | [보기](200/review-pending.png) |
| 표기 선택 팝업과 추가 범위 | [보기](100/name-popup.png) | [보기](200/name-popup.png) |
| 스펠링 유지·사전/무시 선택 | [보기](100/spelling-popup.png) | [보기](200/spelling-popup.png) |
| 판단 완료와 충돌 상태 | [보기](100/review-resolved.png) | [보기](200/review-resolved.png) |
| 좁은 리포트 | [보기](100/review-narrow.png) | [보기](200/review-narrow.png) |

![표기 선택 팝업](100/name-popup.png)

![판단 상태가 반영된 리포트](100/review-resolved.png)
