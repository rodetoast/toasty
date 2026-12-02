# 카드형 검수 도움말 및 소개 — 2026-12-02

v0.4.0 개발 소스, [구현7133619](https://github.com/rodetoast/toasty/commit/713361913f59857ffb5e7796c8a5df9b01d34843).
[승인 시안88667c7](../../design-references/help-visual-20261202/README.md)과 실제 Qt 구현을 구분합니다.
시안 HTML의 로컬 브라우저 열기는 도구 보안 정책으로 차단돼 **브라우저 렌더 확인 미완료**입니다.
HTML/CSS 원문 구조를 참조했으며 아래는 실제 PyQt6 위젯 캡처입니다.

## 실제 화면

| 화면 | 100% | 200% |
| --- | --- | --- |
| 3개 규칙 카드·전후 비교 | [보기](100/rules-top.png) | [보기](200/rules-top.png) |
| 선택 상태 안내 | [보기](100/rules-selection.png) | [보기](200/rules-selection.png) |
| 백업·단어 바꾸기·분할 | [보기](100/rules-bottom.png) | [보기](200/rules-bottom.png) |
| 펼친 기술 상세 | [보기](100/rules-technical.png) | [보기](200/rules-technical.png) |
| 좁은 창 380×560 / 세로 비교 | [보기](100/rules-narrow.png) | [보기](200/rules-narrow.png) |
| 기존 그래픽을 활용한 소개 | [보기](100/introduction-top.png) | [보기](200/introduction-top.png) |
| 소개의 규칙별 목적 | [보기](100/introduction-purposes.png) | [보기](200/introduction-purposes.png) |

![규칙 카드](100/rules-top.png)

![좁은 창](100/rules-narrow.png)

![처음 사용하는 직원용 소개](100/introduction-purposes.png)

전후 패널의 배경과 화살표, 규칙의 목적을 구분했습니다. 넓은 창은 좌우 비교, 좁은 창은
상하 비교이며 하단 닫기는 고정입니다. 선택 상태의 결합 이슈 예외·정상 단어 보호·이번 검수
무시와 기술 상세는 그대로 설명합니다. 캡처의 충돌 표식은 기존 SVG로 폰트 누락을 피합니다.

## 검증과 미검증

- 관련13개(신규 도움말5 + 기존 제품/최종UX8) 통과, 신규5개200% 통과, 문법 검사 통과.
- 실제 formatter 결과와 카드 예시 비교, 독립 카드4개, 좁은 비교 세로 전환, 가로 스크롤 없음,
  닫기 접근, 기술 접기/펼치기, 소개의 그래픽/목적, 사용자 파일 미생성 확인.
- 임시 설정/합성 자료만 사용했습니다. 기존 엔진·백업·사전·교정 규칙을 수정하지 않았으므로
  전체 회귀/실제 Aseprite 저장은 반복하지 않았습니다.
- 독립 Windows 물리 입력/DPI와 패키지 검증은 미실시. 시안 브라우저 렌더 미검증은 위와 같으며
  Qt 캡처의 시각 검토와 혼동하지 않습니다. 빌드·버전·운영 배포 변경 없음.

GPT 첨부용 합본(원본 화면 크기 유지): [도움말](review-sheet-1.png) · [소개/좁은 창](review-sheet-2.png).

[구현/보존 범위](../../HELP_VISUAL_IMPLEMENTATION.md) · [개발 상태](../../PROJECT_STATUS.md).
