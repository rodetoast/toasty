# Aseprite Tag Tools — 확정 제품명·아이콘 및 최종 UX

2026-12-02 · v0.4.0 개발 소스 · [구현8c8c85a](https://github.com/rodetoast/toasty/commit/8c8c85ab80359cd5f472e7eea0ba05c9ecb87db9).
실제 Python/PyQt6 위젯 캡처이며 HTML 시안이 아닙니다. 사용자 경로/표는 합성 예제입니다.
고정 백업 경로는 미저장 편집 예시이며 캡처 작업은 리소스를 저장하지 않습니다.

## 주요 화면

| 변경 | 100% | 200% |
| --- | --- | --- |
| 제품명·메인 | [메인](100/workspace.png) · [좁은 화면](100/workspace-narrow.png) | [보기](200/workspace.png) |
| 직접 모드: 자동 개수 숨김 | [보기](100/split-manual.png) | [보기](200/split-manual.png) |
| 자동 모드: 개수 유지 | [보기](100/split-auto.png) | [보기](200/split-auto.png) |
| 간결한 환경 설정 | [보기](100/settings.png) | [보기](200/settings.png) |
| 백업 위치 편집 | [보기](100/backup-settings-editing.png) | [보기](200/backup-settings-editing.png) |
| 저장 확인: 집계·위치·보호 | [보기](100/save-confirmation.png) | [보기](200/save-confirmation.png) |
| 처음 사용하는 직원용 소개 | [보기](100/introduction.png) | [보기](200/introduction.png) |
| 예시 중심 도움말 | [보기](100/rules-help.png) | [보기](200/rules-help.png) |
| 펼친 기술 상세 | [보기](100/rules-technical.png) | [보기](200/rules-technical.png) |
| 기존 검수 리포트 | [보기](100/report.png) | [보기](200/report.png) |

![확정 아이콘 크기 비교](icon-sizes.png)

밝은/어두운 배경의 자연 픽셀 크기 비교입니다. 16~20px는 세부 획이 작아지지만 목록+체크
실루엣은 유지됩니다. 작은 크기 가독성을 이유로 원본을 다시 그리거나 색을 바꾸지 않았습니다.
첨부 원본은 그대로 보존했고, ICO9 크기·투명 PNG/launcher256은 별도 리소스입니다.

![소개](100/introduction.png)

![저장 확인](100/save-confirmation.png)

## 검증과 범위

- 관련64개 통과, 설정 추가 검사 후 신규8개100/200% 통과. 기존 안정성/오타/문법 통과.
- 실제 Windows Qt 창9종 DWM dark=1과 WM_GETICON 큰/작은 핸들 확인. 캡처는 offscreen이므로
  OS 프레임/작업표시줄을 수동 시각 검수했다고 주장하지 않습니다.
- EXE 이름·리소스 포함·아이콘 spec 계약은 빌드 없이 검사했습니다. 실제 EXE/Explorer 캐시/
  런처 아이콘은 향후 별도 승인 빌드에서 확인합니다. 운영 카탈로그/버전/배포 변경 없음.
- 기존 분할·백업·저장·사전 정책 코드와 원본 리소스는 변경하지 않았습니다. 이전 실제 복사본
  저장 검증을 재사용했습니다. worktree 배치의 자체 venv 생성 실패와 공유 venv 검사 성공은
  [상세 기록](../../PRODUCT_IDENTITY_IMPLEMENTATION.md)에 구분했습니다.

GPT 첨부 대체용 합본(원본 화면 크기 유지): [1](review-sheet-1.png) · [2](review-sheet-2.png) ·
[3](review-sheet-3.png). 직접 GitHub 열람이 가능하면 위 원본 갤러리를 우선 사용하세요.

[원본 디자인·해시](../../design-references/product-identity-20261202/README.md) ·
[현재 개발 상태](../../PROJECT_STATUS.md).
