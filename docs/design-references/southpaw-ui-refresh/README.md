# (3) Aseprite TagMaster — PS2ASE UI/UX 개선 인계

2026-12-01 · TagMaster 담당 GPT의 기획·설계 참고 자료. **구현 완료, 최종 디자인 확정, 버전 변경 또는 배포 승인 아님.**
사용자 요청: (1) Photoshop ↔ Aseprite에서 개선한 시각 스타일 및 UX 원칙을 다른 도구에도 적용하며, 첫 대상으로 (3) Aseprite TagMaster를 선정했다. 담당 GPT가 현재 TagMaster를 분석하고 적절한 설계를 결정한 다음 Codex에 전달한다.

- 공통 시각·UX 기준: [Southpaw Tool UI Design Guide](https://github.com/rodetoast/southpaw-development-hub/blob/main/docs/TOOL_UI_DESIGN_GUIDE.md)
- 대상 소스: [48c6eec](https://github.com/rodetoast/toasty/commit/48c6eec3f7324cd34cb5ea62c72246fdd441b6a9), 개발 브랜치 `codex/migration-checkpoint-20261117`, 현재 0.4.0, Python/PyQt6 Widgets.
- 참고 제품: (1) Photoshop ↔ Aseprite, 0.3.7 운영 소스 [ac0d5d9](https://github.com/rodetoast/PS2ASE/blob/ac0d5d96c4f33859f18e191e3eef63cc280fd1f2/bridge_ui.py). 런처 → PS2ASE → 각 도구로 공통 스타일을 확장하되 기존 도구의 실제 기능과 작업 특성을 유지한다.
- 이 문서의 TagMaster 평가는 원격 소스 확인 기준이다. GPT가 현재 TagMaster를 실행하거나 화면을 캡처한 것은 아니다. 로컬 미반영 작업 및 최신 상태는 담당 GPT/Codex가 다시 확인한다.

## 1. 참고 화면과 읽는 순서

![PS2ASE 실제 소스 UI: 보라색 기본 동작, 상태, 편집 구획](https://raw.githubusercontent.com/rodetoast/PS2ASE/ac0d5d96c4f33859f18e191e3eef63cc280fd1f2/docs/ui-reviews/launcher-system/workspace-copied.png)

위는 PS2ASE의 실제 격리 Qt 구현 화면이며 TagMaster 시안이 아니다. [공통 테마 적용 기록](https://github.com/rodetoast/PS2ASE/blob/ac0d5d96c4f33859f18e191e3eef63cc280fd1f2/docs/ui-reviews/launcher-system/README.md) · [실제 설정 화면](https://github.com/rodetoast/PS2ASE/blob/ac0d5d96c4f33859f18e191e3eef63cc280fd1f2/docs/ui-reviews/launcher-system/workspace-settings.png) · [좁은 창 200%](https://github.com/rodetoast/PS2ASE/blob/ac0d5d96c4f33859f18e191e3eef63cc280fd1f2/docs/ui-reviews/launcher-system/workspace-narrow-200.png).

![PS2ASE 첫 실행 소개의 실제 구현: 짧은 설명과 기능 비교, 설정 시작/바로 작업](https://raw.githubusercontent.com/rodetoast/PS2ASE/ac0d5d96c4f33859f18e191e3eef63cc280fd1f2/docs/ui-reviews/onboarding-guidance-followup/introduction.png)

[첫 실행 개선 및 시각 도움말](https://github.com/rodetoast/PS2ASE/blob/ac0d5d96c4f33859f18e191e3eef63cc280fd1f2/docs/ui-reviews/onboarding-guidance-followup/README.md) · [크기에 반응하는 미리보기](https://github.com/rodetoast/PS2ASE/blob/ac0d5d96c4f33859f18e191e3eef63cc280fd1f2/docs/ui-reviews/onboarding-guidance-followup/preview-default.png). 실제 RC2 EXE의 [초기 설정 검증 화면과 로그](https://github.com/rodetoast/southpaw-development-hub/blob/f475f5abf0b4322d8457dd726bb7d25b117c9db4/evidence/ps2ase/0.3.7-rc2-windows/README.md)도 참조 가능. 과거 설계 시안과 실제 구현·검증 결과를 구분한다.

## 2. 대상의 실제 구조

| 기존 구성 | 위치 | 개선 검토 사항 |
| --- | --- | --- |
| 메인, 파일 드롭/목록, 치환, 로그, 경로·사전·버전 | [main.py](https://github.com/rodetoast/toasty/blob/48c6eec3f7324cd34cb5ea62c72246fdd441b6a9/main.py) MainWindow / DropListWidget | 현재 상단 설정 그룹과 여러 큰 고정 버튼, 회색/녹색 QSS, 이모지 아이콘. 파일·검수 중심 위계와 공통 스타일로 개선 |
| 검수 결과 및 적용 | main.py ReportDialog | 기존/새 태그·이슈·파일·적용 체크 표가 핵심. 원본/변경 비교와 선택 수, 긴 문자열, 위험 상태, 안전한 저장 경계 |
| 파일 용량 검사/분할 | [split_dialog.py](https://github.com/rodetoast/toasty/blob/48c6eec3f7324cd34cb5ea62c72246fdd441b6a9/split_dialog.py), [split_engine.py](https://github.com/rodetoast/toasty/blob/48c6eec3f7324cd34cb5ea62c72246fdd441b6a9/split_engine.py) | 별도 다이얼로그, 파일/태그 표, 자동/직접 모드, 계획·실행 결과. 독립 회색/녹색 스타일 정리 및 정보 위계 개선 |
| 사전·설정 | main.py DictEditorDialog, load/save_settings, load/save_dictionary | 설정과 사전 저장·취소 및 경로 검증의 실제 상태 표시; 기존 저장 계약 유지 |
| 안정성 | main.py AnalysisThread, ApplyThread, split_engine 및 기존 시험 | UI의 상태/안전 UX를 개선하되 분석·저장·분할 알고리즘을 불필요하게 바꾸지 않음 |

PyQt6 기반을 유지한다. PS2ASE는 PySide6, 런처는 QML이므로 코드를 통째로 복제하지 않는다. 공통 토큰과 의미적 UI 역할을 재사용하고 각 프레임워크 API에 맞게 적용한다.

## 3. TagMaster에 적합한 디자인 방향 (설계 제안)

### 메인 작업 공간

- 파일 목록에 넓은 공간을 할당한다. 헤더는 제품명/보조 버전, 도움말·설정 접근을 제공. Aseprite 경로 존재/실행 가능/미확인 등 실제 상태를 바로 볼 수 있게 하되 긴 전체 경로와 버전 정보는 세부 설정에 둔다.
- 파일/폴더 드롭, 중복 제거, 선택 항목 제거 유지. 빈 상태에는 지원 확장자와 다음 행동을 안내. 파일 추가 버튼은 현재 수집 로직을 안전하게 재사용할 수 있으면 검토. '목록에서 제거'와 디스크 삭제를 혼동하지 않게 한다.
- Find/Replace 치환은 선택 사항임을 명확히 하고 행 추가/삭제/편집·값 보존. 작업 중인 테이블이 불필요하게 좁아지지 않게 한다.
- 기본 동작: **검수 리포트 보기**(읽기 전용 분석). 보조 동작: **파일 용량 검사 및 분할**. 기준 소스의 검수 대상은 불러온 전체 파일, 분할 대상은 파일 목록의 선택 항목이다. 범위를 UI에 명시하고 동작을 임의 변경하지 않는다.
- 최근 작업 상태와 상세 로그를 구분. 정상 상태는 담백하게, 오류/부분 실패는 가려지지 않게. 자동 타이머 안내 및 불필요한 모달 금지.

### 검수 리포트

- 파일/태그/이슈·분석 실패 요약과 현재 적용 예정 파일/태그 수를 표시할 수 있게 한다. 표에 충분한 폭을 배정하며 열 너비, 복사, 전체 경로 툴팁, 긴 태그의 생략/확장/스크롤을 검토한다. 같은 이름의 다른 파일을 구분한다.
- 기존 5개 열(적용·파일·기존 태그·새 태그·이슈)을 보존. 선택, 변경 전후, 명시적 교정/스펠링 제안/Repeat/충돌을 텍스트와 상태색으로 구분. 모든 이슈를 동일하게 빨간색으로 처리하지 않는다.
- 기존 이슈별 체크는 표시 필터가 아니라 일괄 선택/해제 기능이다. 의미를 유지하면서 줄바꿈·체크 상태를 개선. 충돌은 적용 불가, fuzzy 제안은 기본 미선택 유지. 표 정렬/필터가 필요하면 안정적인 파일·태그 식별과 선택 연결을 보존.
- 기존 결과 표는 직접 편집이 저장 데이터와 연결되지 않을 수 있으므로 현재 소스를 확인 후 읽기 전용 표/복사 가능으로 명확히 하는 것을 검토. 치환 테이블의 편집은 보존.
- 적용 직전 파일 수·태그 수·원본 저장·백업 위치·백업 실패 시 저장 중단을 확인. 승인 전 저장 금지, 취소 접근성 유지. 저장 결과와 실제 검증을 분리하고 실패 원인 제공.

### 파일 용량 검사 및 분할

- 자동/직접 분할을 명확한 배타 선택으로 표시. 자동은 검사한 파일 목록, 직접은 선택 파일 하나. 기존 파일/태그 표와 '이 태그 뒤 분할', 태그 순서/범위 유지. 선택 파일과 분할 경계를 서로 혼동하지 않게 한다.
- 기준 소스 `MAX_FILE_SIZE = 10_000_000` bytes. 표시값은 엔진에서 가져온다. 이번 UI 개선으로 용량 제한이나 분할 정책을 바꾸지 않는다.
- 자동 분할 계획은 초기 제안, 직접 분할도 저장 전 용량 미확정. 최종 출력 수/크기/데이터 검증은 실제 결과만 표시. 원본 유지, 별도 `_split` 출력, 기존 경계·순서·충돌 차단 및 실패 처리 보존.
- 상세 계획과 결과 탭, 작업 중 상태, 출력 폴더 열기/닫기/실행의 역할을 구분. 기존 작업 중 닫기 차단과 안전한 실행 확인 보존. 실제 취소 지원이 없다면 가짜 취소 버튼을 만들지 않는다.

### 초기 소개·설정·도움말

- PS2ASE처럼 처음에 '무엇을 할 수 있는지' 짧은 시각 예시와 '바로 작업/설정' 선택을 제공하는 방안을 검토. TagMaster는 합성 태그의 검수 전후 비교, 선택 적용과 백업, 별도 분할 기능 설명이면 충분하다.
- Aseprite CLI 경로가 필요할 때만 필요한 설정 안내. 이미 정상 설정된 사용자에게 첫 실행 가이드를 반복 강제하지 않는다. 도움말에서 다시 열기 가능.
- 툴팁/도움말은 실제 검수·분할 규칙에 맞는 예시로 구성. 작업 파일 자동 변경 금지. 실습을 구현하는 경우 안전한 합성 복사본, 읽기 전용 검수부터 사용.
- PS2ASE의 Photoshop/JSX/Trust/F4/F5/클립보드/전송/레이어 편집은 TagMaster 기능이 아니므로 가져오지 않는다. 4단계 가이드를 무조건 복제하지 않는다. 새 언어, 대형 기능 추가, 파일 형식·저장 계약 변경은 별도 결정.

## 4. 범위와 검증

- 공통 테마: Pretendard Variable(OFL 동봉, OS fallback), #151822 canvas / #202432 panel / #393e51 border / #F5F3FF text / #B7B9CB muted / #7146BD primary / #302743 selection / #C5B6FF focus. 메인·ReportDialog·DictEditorDialog·SplitDialog·확인창의 QSS와 팔레트 일관성. 표와 체크박스 상태는 특히 확인. 이모지는 필요한 경우 단색 아이콘+라벨로 대체. 기존 앱 아이콘과 공식 회사 심볼의 역할 구분.
- 기존 `tag-master`, `AsepriteTagMaster.exe`, `settings.json`, `custom_dictionary.json` 위치/내용, 태그 규칙·사전·치환·Repeat, 백업·분할·런처 호환성을 유지한다. 실제 Aseprite 읽기/저장 및 분할은 격리 합성 파일에서 시험한다.
- 담당 GPT가 우선순위, 레이아웃, 도입 범위를 결정한 후 Codex 구현 지시. 개발 PC는 소스/CLI/자동 검증, 필요한 실제 GUI는 테스트 PC. 현재 화면과 변경 화면을 동일 조건에서 비교하고, 대표 작업 상태·좁은 창/100~200% DPI·표 편집·키보드 포커스·작업 오류를 확인. 관련 기존 테스트를 재사용한다.
- 실제 구현 증거는 `docs/ui-reviews/`, 의미 있는 변경은 PROJECT_STATUS와 중앙 허브에 반영. 지금은 설계 참고 자료 등록만 수행한다. 제품 코드/운영 배포는 변경하지 않았으며 최종 디자인 확정·신규 EXE 빌드는 별도 단계다.
