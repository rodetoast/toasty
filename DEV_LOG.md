# Aseprite Tag Master - Development Log

이 파일은 AI 개발자(Gemini)와 사용자(SOUTHPAW GAMES)가 함께 "Aseprite Tag Master"를 개발하며 어떤 기능들이 어떻게 구현되었는지 다음 작업 시 참고하기 위해 기록하는 문서입니다.

## 🛠 현재까지 구현된 핵심 기능들 (v1.0)

### 1. 코어 검수 로직 (main.py > format_tag_name)
- **CamelCase/PascalCase 보존**: 기존의 `_` 기준 분리 외에도, 대문자가 섞인 합성어(예: `UltimateAttack`)를 안전하게 분리.
- **Wordninja 연동**: 띄어쓰기 없이 소문자로만 이어진 단어(예: `powerwave`)를 인공지능 모듈(`wordninja`)을 사용해 `PowerWave`로 자동 쪼개기 및 첫 글자 대문자화 지원.
- **스펠링 교정 (Fuzzy Matching)**:
  - `thefuzz` 라이브러리를 사용하여 오타를 자동 교정 (Threshold: 85%).
  - `Die`가 `Dive`로, `Return`이 `Turn`으로 잘못 교정되는 현상을 막기 위해 **"글자 수 차이가 2글자 이상 나면 아예 다른 단어로 취급"**하는 방어 로직 추가.
  - 내장된 **200개 이상의 게임/애니메이션 전문 단어 사전**을 베이스로 사용하여 높은 정확도 보장.

### 2. Aseprite 연동 & 안전성 (Lua Scripting)
- **백그라운드 Lua 실행**: Python이 임시 `.lua` 스크립트를 생성하고, `aseprite.exe -b` 명령어로 호출하여 파일을 읽고 씁니다. 파일 손상(Binary corruption) 확률 0%.
- **Loop 태그 처리**: 태그 이름에 `_(Loop)`가 포함되어 있다면, Aseprite 태그 속성의 Repeat 횟수를 **`1`**로 강제 세팅하는 로직 적용.
- **자동 원본 백업**: 수정을 적용하기 직전, 원본 `.ase` 파일을 파일이 위치한 곳의 `.aseprite_backup/` 이라는 숨김 폴더에 자동 복사(`shutil.copy2`)하여 영구적인 데이터 유실 방지.

### 3. 사용자 인터페이스 (PyQt6)
- **모던 다크 테마 적용 (QSS)**: 전체 UI를 어두운 회색 계열과 눈에 띄는 스카이블루/코랄 색상으로 세련되게 디자인.
- **폴더 단위 드래그 앤 드롭**: 파일뿐만 아니라 **캐릭터 폴더 자체를 드롭**하면 `os.walk`를 이용해 하위 경로의 모든 `.ase` 파일을 자동으로 찾아 리스트에 추가.
- **다중 일괄 단어 치환**: 여러 개의 단어를 동시에 찾고 바꿀 수 있는 동적 테이블(Table) UI 구현. 
- **글자 잘림 버그 완벽 수정**: 검수 리포트 창 등에서 글자를 드래그하거나 복사(Ctrl+C)할 때 글씨가 잘리지 않도록 행(Row)의 기본 높이(`defaultSectionSize`)를 넉넉하게 35~40px로 세팅.

## 📦 빌드 환경 (PyInstaller)
- `pyinstaller --noconsole --onefile` 명령어로 단일 `.exe` 생성.
- `wordninja` 모듈이 의존하는 `wordninja_words.txt.gz` 파일을 `--add-data` 옵션으로 패키지 내부에 강제 포함시켜서, 다른 PC로 `.exe` 하나만 넘겨도 문제없이 구동되도록 세팅 완료.

## 🚀 다음 개발 시 참고할 만한 아이디어 (Future Works)
- UI에서 작성한 치환 규칙(Find & Replace)을 로컬 `.json` 프리셋으로 저장하고 불러오는 기능 추가
- 빈 프레임(Empty frames) 탐지 기능 추가
- 지정된 규칙에 따른 태그별 색상(Tag Color) 자동 지정

## 2026-12-01 — UI/UX 개발 소스 (운영 배포 아님)

사용자 승인 기준 19bb676, 구현 소스 3c7be75. 원본 dirty 폴더를 유지하고
codex/tagmaster-ui-refresh-20261201에서 작업했다. 공통 테마·작업 공간·리포트·사전/사용자 오타 규칙·
분할 표현·소개/설정을 개선했다. [결정/호환성/검증](docs/UI_REFRESH_IMPLEMENTATION.md),
[실제 Qt 화면](docs/ui-reviews/southpaw-refresh/README.md), [현재 상태](docs/PROJECT_STATUS.md)를 참조한다.
신규13/GUI23/엔진52 및 관련 회귀, 임시 복사본 실제 Aseprite 저장/백업/분할 검증 통과.
물리 Windows 독립 실사용·새 EXE·런처 업데이트는 미검증. 제품 버전0.4.0·이름·아이콘·운영 배포 유지.

### 2차 완성도 — 2026-12-01

승인 cc2ab0d, 소스8597d1b. [구현/검증](docs/UI_POLISH_IMPLEMENTATION.md),
[화면](docs/ui-reviews/southpaw-polish/README.md). Pretendard/OFL와 선형 아이콘 내장,
체크 표식, 실제 Repeat/리포트·사전·계획표·그래픽 소개 및 경로/요청 세대 기반 실행 상태 개선.
신규11/GUI23의 100~200%, UI13/안정성 및 실제 --version 응답 확인. 기존 엔진/호스트 저장
검증은 재사용했고 후보 빌드·버전·제품명/아이콘·운영 배포는 변경하지 않았다.

## 2026-12-02 — 사용자 피드백 반영 (개발 소스)

승인8b8b808, 구현7a61ed2. 용량 제한 대신 자동 개수/직접 경계 분할, SHA 검증·원본별
매핑이 있는 고정 백업, 저장 확인/설정 연동, 정확한 규칙 도움말·소개·단어 바꾸기 안내 및
DWM 다크 캡션을 추가했다. [전체 결정/검증/미검증](docs/USER_FEEDBACK_IMPLEMENTATION.md),
[Qt 화면](docs/ui-reviews/user-feedback-20261202/README.md). 엔진52/GUI23/UI13/polish11와
신규10/안정성/문법 검사 통과. 신규10·GUI23은200%에서도 통과. 실제 임시 복사본 자동3개·
직접4개 분할과 동명 파일 고정 백업/저장 재검증, 원본 SHA 불변, native 창9종 DWM 조회 확인.
기존 교정 정책은 변경하지 않았다. 의심 단어/연결 표기/Loop 확대 결정, 실제 네트워크 ACL·
독립 PC 수동 시각 검수·패키지 검증은 미완료. 제품 버전/명칭/아이콘·운영 EXE/ZIP은 유지.

### 확정 제품명·아이콘 및 최종 UX

후속 사용자 승인으로 표시명 Aseprite Tag Tools와 최종 PNG를 적용했다(구현8c8c85a).
원본 바이트/투명도를 보존하고 ICO9해상도·런처PNG로 변환, 앱/다이얼로그 기본 아이콘 및
향후 EXE spec 연결. app_id/tag-master·EXE명·기존 사용자 경로/교정/자유 분할/백업 계약 유지.
직접 모드 개수 행 숨김, 설정 공백, 저장 확인 정보 구분, 예시 도움말/소개와 접는 기술 상세 개선.
[상세 검증/미검증](docs/PRODUCT_IDENTITY_IMPLEMENTATION.md),
[Qt 화면 및 자연 크기 아이콘](docs/ui-reviews/product-identity-20261202/README.md).
관련64개 및 신규8개100/200%, 안정성/오타/문법 통과, Windows 창9종 실제 큰/작은 아이콘
핸들·DWM 확인. worktree 배치 실행은 자체 venv 생성 실패; 기존 UI_TEST의 공유 venv로
의존성/main import 검증했다. 운영 제품/버전/빌드/ZIP/카탈로그는 변경하지 않았다.

### 시각 도움말 후속 — 2026-12-02

추가 디자인88667c7 승인으로 구현7133619. 단일 텍스트 도움말 대신 독립 규칙 카드·전후
패널·화살표·선택 안내/백업/분할 그림·접힌 기술 상세, 소개의 규칙별 목적을 구성했다.
관련13개/신규5개200%·문법 통과, 좁은 창 세로 배치·스크롤·닫기 접근 확인. 기존 엔진과
교정 정책/백업/사용자 설정 및 이미 완료한 다른 화면은 그대로다. 시안의 로컬 HTML 브라우저
열기는 보안 정책 차단, 원문만 확인했다. 실제 Qt100/200% 캡처와 검증/미검증을
[화면 기록](docs/ui-reviews/help-visual-20261202/README.md) 및
[구현 기록](docs/HELP_VISUAL_IMPLEMENTATION.md)에 분리했다. 버전·빌드·운영 변경 없음.

### Windows 실사용 9개 피드백 — 2026-12-02

기준3695d22. 설정·사전, 작업별 백업 선택, 빈 목록, 치환 예시, 구체적 분할 진단,
개발판 Shell 그룹과 창 제목, 단순 소개/주제별 도움말, 스크롤 공간을 개선했다.
관련117개·200%11개·실제 임시 복사본 저장/분할 및 Windows 속성 확인.
[검증·중첩 태그 검토](docs/USABILITY_CLEANUP_IMPLEMENTATION.md) ·
[실제 화면](docs/ui-reviews/usability-cleanup-20261202/README.md). 기존 교정·보호·출력
검증과 패키지 식별자는 유지. 작업표시줄 아이콘 최종 시각 확인/빌드/운영 변경 없음.

### 중첩·겹침 태그 분할 — 2026-12-02

사용자가 소스판 Windows 실사용과 작업표시줄 아이콘 정상 표시를 확인했다. 기준 07636f7.
겹침 연결 성분/안전 경계, 프레임 범위·원본 태그 번호, 실제 청크 순서/속성 재열기 검증을
추가했다. 실제 합성 및 기존 임시 복사본 통과; 호스트가 출력 내부 태그 순서를 바꾸면
미공개. [검증 상세](docs/NESTED_TAG_SPLIT_IMPLEMENTATION.md) ·
[실제 화면](docs/ui-reviews/nested-tag-split/README.md). 버전·빌드·운영 변경 없음.

### 태그 검수 정확도 — 2026-12-02

f21d9d2에서 기본 사전 중복·확정 오타를 정리하고 사용자 사전 호환을 유지했다. 숫자·밑줄과
특수 표기를 보호하며 애매한 표기는 리포트에서 변경/유지/건너뛰기를 결정한다.
[전후 및 검증](docs/TAG_REVIEW_ACCURACY.md) · [실제 화면](docs/ui-reviews/tag-review-accuracy/README.md).
관련60개+200%7개·안정성·실제 합성 복사본 재열기/백업 검증 통과. 중첩 수동 검증 보류,
버전/빌드/운영 변경 없음.

### 검수 판단 팝업과 컴팩트 메인 — 2026-12-02

97fe388 승인. 행별 모달 판단·미확인 동일 후보의 선택적 추가 적용·재판단·상태 색/문구,
미확인 저장 차단과 최종 적용/백업 분리를 적용했다. Windows 메인440×760/리포트1200×800,
팝업 네이티브 다크 속성 및 아이콘 확인. 관련57개+200%7개, 안정성 및 실제 합성 저장 통과.
[검증](docs/REVIEW_DECISION_UX.md) · [화면](docs/ui-reviews/review-decision-ux/README.md).
기존 교정/분할/백업과 버전/운영 유지, 빌드 없음.
