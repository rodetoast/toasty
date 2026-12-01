# (3) Aseprite TagMaster — 구현 화면 검토

2026-12-01 · **실제 Python/PyQt6 위젯 렌더링** · Windows Qt offscreen · 합성 데이터.
HTML 디자인 시안이나 운영 EXE 캡처가 아닙니다. 창 크기는 촬영 스크립트에서 지정했습니다.

구현 소스: [3c7be759e6ab29d2a222c52af906cf51810ae9a3](https://github.com/rodetoast/toasty/commit/3c7be759e6ab29d2a222c52af906cf51810ae9a3).
설계 기준: [19bb676](../../design-references/southpaw-ui-refresh/IMPLEMENTATION_DIRECTION.md).
제품명/아이콘/app_id/운영 배포는 변경하지 않았습니다. 소스 버전 0.4.0, Build dev.

## 작업 공간과 치환

![작업 파일 중심 메인 · 100%](100/workspace.png)

![치환 편집 및 실제 변환 예시 · 100%](100/replacement.png)

전체 목록 검수와 선택 파일 분할을 구분합니다. 파일 경로는 공개 가능한 합성 예시입니다.
[좁은 창 100%](100/workspace-narrow.png) · [좁은 창 200%](200/workspace-narrow.png).

## 검수 리포트

![리포트 · 명시 오타 기본 ON, fuzzy 기본 OFF, 충돌 차단](100/report.png)

읽기 전용 비교, 복사, 원본 폴더 접근, 적용 예정 수, 실제 선택에 맞춘 일괄 체크 상태.
제안 단어 메뉴의 정상 등록은 저장 승인 후 재검수하고 선택을 안전한 기본값으로 초기화합니다.
이번 제안 무시는 이 리포트에서만 유효합니다.
[좁은 창 100%](100/report-narrow.png) · [좁은 창 200%](200/report-narrow.png).

## 사전 및 사용자 오타 규칙

![정상 단어 검색 · 기본/사용자 구분](100/dictionary.png)

![사용자 오타 규칙 편집 · 저장 전 합성 예시](100/typo-rules.png)

기존 사전 JSON 배열과 설정 경로를 유지합니다. 신규 규칙은 기존 settings.json의
typo_corrections 키에 저장합니다. 정상 단어 덮어쓰기·중복·자기 교정·연쇄·순환을 차단합니다.

## 분할

![55개 합성 태그 · 선택 경계 구분선과 프레임 비율](100/split-boundary.png)

10,000,000 bytes 및 원본 보호 정책 유지. 막대는 프레임 비율이며 용량 예측이 아닙니다.
분할 계획은 파일을 생성하지 않으며 실제 용량/검증은 실행 결과에 표시합니다.
[전체 계획 100%](100/split-manual.png) · [경계 200%](200/split-boundary.png).

## 소개 및 설정

![첫 실행/요청형 소개 · 합성 태그와 경계 예시](100/introduction.png)

![설정 · 미설정 경로와 실행 미확인 상태](100/settings.png)

설정의 실행 확인은 별도 워커에서 --version을 호출합니다. 경로 존재를 실행 성공으로
표시하지 않습니다. 기존 설정이 있는 사용자는 소개를 강제하지 않습니다.

## 검증과 남은 범위

- 신규 13개, GUI 23개, 엔진 52개 및 기존 안정성/오타 회귀 통과.
- Qt 배율 100/125/150/200% 관련 GUI 테스트, 좁은 창 실행 버튼 접근성 확인.
- 실제 Aseprite CLI 복사본 분할·저장·백업 검증 통과, 원본 SHA-256 불변.
- 테스트 전용 2MB 제한으로 작은 샘플의 분할 능력을 유지했으며 앱 기본은 10MB.
- 물리 DPI 변경·OS 네이티브 창/파일 선택기·독립 PC 사용자 입력·EXE/런처 업데이트는 미검증.
- [구현 결정·명령·독립 확인 항목](../../UI_REFRESH_IMPLEMENTATION.md).

재촬영: 소스 루트에서 `python tools/capture_ui_refresh.py --output <격리된 출력 폴더>`.
이 스크립트는 합성 데이터와 임시 설정만 사용하며 Aseprite를 실행하거나 리소스를 저장하지 않습니다.
