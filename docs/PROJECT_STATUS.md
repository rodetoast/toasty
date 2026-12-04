# Aseprite Tag Tools 개발 현황

확인일 2026-12-04 · 기본 브랜치 `main` · [UI 개발 브랜치](https://github.com/rodetoast/toasty/tree/codex/tagmaster-ui-refresh-20261201)

애니메이터가 Aseprite 태그 이름과 속성을 규칙에 맞춰 일괄 검수·수정합니다.

- 개발 제품 표시명 **Aseprite Tag Tools** (이전 AsepriteTagMaster) · 런처 app_id `tag-master`
- 기술 구성 Python, PyQt6, Aseprite Lua, PyInstaller
- 구현 기능 파일 일괄 불러오기, 규칙·사전 기반 검수, 변경 미리보기와 개별 적용 선택

## 배포 상태

**운영 0.5.0** · `0.5.0-rc4-e2a5608` · `tag-master--0.5.0-rc4-e2a5608.zip` (onefile) · 실행 파일 `AsepriteTagMaster.exe`. [Rod 운영 카탈로그18](https://github.com/rodetoast/creative-group-releases/releases/tag/rodetoast-catalog-000018)

**운영에 사용한 원본 RC4** · `0.5.0-rc4-e2a5608` · 빌드 커밋 `e2a5608b9aa315d1899d8292294381e21acbf92a`.
[RC3 독립 검증](https://github.com/rodetoast/southpaw-development-hub/issues/4#issuecomment-7403095023)에서 기동·EXE 속성·취소·선택·검수는 통과했으나 두 레이블이 영어로 남았습니다.
RC4는 Qt 재번역 이후에도 명시 레이블을 복구하도록 변경했습니다. 열린 모달에서 RC3 방식의 실패를 네 진입점에서 재현했고, RC4 관련 소스 14개·Windows Qt 150% 6개 및 패키지 검사가 통과했습니다.
RC4 독립 Windows 검증을 통과했고 이슈 #4를 종료했습니다. [독립 검증](https://github.com/rodetoast/southpaw-development-hub/issues/4#issuecomment-7403819988) · [RC4 인계](https://github.com/rodetoast/toasty/blob/f75f12ec10c7e686954d1559b75dedb0d0027faa/docs/releases/V0.5.0_RC4_HANDOFF.ko.md) · [표준 노트](https://github.com/rodetoast/toasty/blob/e2a5608b9aa315d1899d8292294381e21acbf92a/docs/release-notes/0.5.0.md).
런처 0.2.3·0.2.4에서 0.4.0 → RC4 업데이트 및 사전·설정·로그 보존을 격리 Windows에서 확인했습니다. 0.2.4에서 원본 RC4 EXE의 주 창 실행과 정상 종료를 확인했습니다. [Rod18 배포 전 검증](https://github.com/rodetoast/creative-group-launcher/blob/codex/workspace-refinement-20261125/docs/UPDATE_DIALOG_0.2.4.ko.md#rod18-통합-후보-확정).
정식 Rod18의 RC4 ZIP SHA-256 `61c2737694f28cbde950d807c8440a063bb4a76f9bda64f4a5bb8a0e120f5908`. 공개 자산·운영 서명·순번을 검증했습니다. 기존 `tag-master`와 사용자 데이터 계약을 유지하며, 직원 PC 적용은 미확인입니다. [공개 검증 기록](https://github.com/rodetoast/creative-group-launcher/blob/codex/workspace-refinement-20261125/docs/UPDATE_DIALOG_0.2.4.ko.md#rod18-정식-배포).

소스 저장소의 독립 Latest Release는 확인되지 않았습니다.

## 개발과 검증

아래 개발 기록은 정식 0.5.0 공개 전 검증 이력입니다. 승인 기준
19bb676의 분할/안정화 소스를 보존해 별도 개발 worktree에서 UI를 개선했습니다.
원본 Desktop 작업 사본 및 미커밋 작업은 그대로 유지했습니다. v0.5.0 EXE/ZIP은 별도 후보 폴더에 제작했습니다.

**1·2차 구현 이력** 공통 테마, 파일 중심 메인·접이식 치환/로그, 읽기 전용 리포트와 선택 동기화,
사전 검색/기본 보호, 영구 사용자 오타 규칙, 제안 단어 등록·이번 검수 무시, 분할 프레임 막대,
초기 소개 및 별도 설정. 이름·제품 아이콘·app_id·실행 파일명·기존 사용자 데이터 경로 유지.
당시에는 10MB 분할 엔진을 유지했습니다. 아래 12월 2일 정책이 이를 대체합니다.
신규 규칙은 settings.json 추가 키로 저장합니다.

**1차 검증** 신규 13 / GUI 23 / 엔진 52, 기존 안정성·오타 회귀 및 문법 검사 통과.
Qt offscreen 100~200% 관련 검사, 실제 Aseprite CLI의 임시 복사본 분할/태그 저장/백업 검증,
원본 SHA-256 불변 확인. [실제 Qt 구현 갤러리](ui-reviews/southpaw-refresh/README.md) ·
[결정·검증 범위](UI_REFRESH_IMPLEMENTATION.md). 운영 카탈로그는 이번에 변경하지 않았습니다.

**2차 완성도 개선 (cc2ab0d 승인)** Pretendard/OFL 내장·spec 리소스 계약, Lucide 선형 UI 아이콘,
체크/부분 선택/비활성 표식, 파일명+경로, 리포트 핵심 집계·실제 Repeat·제안 버튼,
사전 필터/보호 안내, 구조화된 분할 계획, 그래픽 소개 및 경로/세션 바인딩 실행 상태를 구현했습니다.
신규11/GUI23의 100~200% 관련 검사, 기존 UI13/안정성/문법 검사 통과. 실제 설치 Aseprite
1.3.18.6-x64 --version 및 임시 설정 저장 후 메인 반영을 확인했습니다. 교정·분할 엔진 및
1차 저장/백업 검증은 재사용하며 이번에 리소스 파일을 열거나 저장하지 않았습니다.
[2차 실제 화면](ui-reviews/southpaw-polish/README.md) · [상태 모델·출처·검증](UI_POLISH_IMPLEMENTATION.md).
실제 EXE의 폰트/SVG 로딩은 빌드 제외 범위이므로 미검증입니다.

**사용자 피드백 개선 (2026-12-02, 8b8b808 승인)** 10MB 제한을 폐지하고 자동 출력 개수
N(기본 2, 파일별 동일 요청 유지)과 직접 태그 경계를 사용합니다. 태그 순서를 보존하며
자동 계획은 프레임 수를 가깝게 나눕니다. 태그 부족/검증 실패는 공개하지 않으며 원본 보호·
staging·기존 출력 거부는 유지합니다. 원본 옆 또는 고정 폴더 백업을 설정/저장 확인에서
선택·유지하며 실제 SHA 검증 뒤에만 Lua 저장합니다. 고정 폴더의 동명 원본은 디렉터리별
매핑으로 분리하고 백업 하위 트리만 입력에서 제외합니다. 태그 단어 바꾸기 안내·규칙 도움말·
소개·설정 중복 제거와 표준 Windows 프레임의 DWM 다크 속성을 추가했습니다.
[결정·규칙 감사·검증](USER_FEEDBACK_IMPLEMENTATION.md) ·
[실제 Qt 화면과 검증 구분](ui-reviews/user-feedback-20261202/README.md).

변경 엔진52/GUI23/UI13/polish11, 신규10 및 안정성/문법 검사 통과. 신규10·GUI23은
200% Qt 배율에서도 통과했습니다. 실제 임시 복사본 자동3개·직접4개 분할 및 고정 백업
저장·재열기·픽셀/태그/Duration 검증, 원본 SHA 불변 확인. Windows Qt 창9종의 DWM
다크 속성을 실제 조회했습니다(완전한 수동 시각 검수 아님). 기본 사전/교정 정책은 그대로이며
의심 단어·AttackEnd/Attack_End·Loop 인식 확대 여부는 사용자 결정 대기입니다.
원본 Desktop dirty 작업/기존 실행 앱·운영 배포를 변경하지 않았습니다.

**확정 제품명·아이콘 및 최종 UX (2026-12-02)** 사용자 최종 결정으로 개발 표시명을
Aseprite Tag Tools로 변경했습니다. 최종 투명 PNG 원본을 그대로 보존하고 9해상도 ICO와
런처용256px PNG를 변환했습니다. 앱 기본 아이콘과 향후 EXE spec에 연결하며 기존 app_id/
EXE 파일명/설정·사전·백업 경로/업데이트 계약은 유지합니다. 직접 모드에서 자동 개수 행 숨김,
설정 공백 축소, 저장 확인의 집계·위치·원본 보호 구분, 예시 중심 소개/도움말과 접는 기술
상세를 구현했습니다. 교정·사전·분할 엔진·백업 정책은 변경하지 않았습니다.
[실제 화면](ui-reviews/product-identity-20261202/README.md) ·
[호환성/검증 기록](PRODUCT_IDENTITY_IMPLEMENTATION.md).

관련64개 통과 후 신규 설정 검사 포함8개를 100%/200%에서 재검증, 기존 안정성·오타·문법
검사 통과. 실제 Windows 창9종 WM_GETICON 큰/작은 아이콘과 DWM 다크 속성 확인.
worktree 자체 venv가 없어 run_app.bat --check는 환경 생성에서 실패했으며, 기존 UI_TEST의
공유 Desktop venv로 동일 의존성/main import 검사를 통과했습니다. 실행 스크립트는 변경하지
않았습니다. EXE 리소스/Explorer 캐시/실제 작업표시줄 시각·런처 적용은 향후 빌드 승인 후 검증합니다.

**이력** 설계 자료 등록 당시에는 구현 전이었으며, 이후 사용자 승인으로 위 개발 브랜치에서 구현했습니다.
[담당 GPT 인계 및 화면별 적용 참고](design-references/southpaw-ui-refresh/README.md).

## 패키징과 다음 단계

**Windows UI 후속 (2026-12-04, 기준 4216b4d)** 도움말 목록은 440×340 논리 픽셀을 기준으로
열고 같은 창에서 주제별로 확장·복귀합니다. 단어 바꾸기와 사용자 오타 규칙 표는 셀 입력칸의
세로 패딩만 줄이고 폰트 높이에 맞춰 행을 확보합니다. 자동 분할 표는 읽기·선택·스크롤을 허용하고
경계 수정만 잠급니다. 안전 경계로 생성된 출력 번호·색상은 하단 프레임 막대와 일치합니다.
관련 65개, Windows Qt 신규 4개, 오프스크린 200% 신규 4개 및 문법 검사 통과.
분할 엔진·저장·사용자 데이터·버전·운영 배포 변경 없음.
[대표 Qt 화면과 검증 범위](ui-reviews/windows-ui-fixes-20261204/README.md).

**검수 판단 UX·컴팩트 창 (97fe388 승인)** 리포트 상단 안내와 행별 이름/오타 확인 팝업,
후보·유지·제외와 미확인 동일 후보만 선택 적용, 색/문구/아이콘 상태, 재판단을 제공합니다.
메인 440×760 / 리포트 1200×800 논리 px를 실제 Windows에서 확인했습니다. 관련57개와
200% 신규7개, 실제 합성 복사본 교정·백업·재열기 통과. 후보 생성·분할·저장 계약과
버전/운영은 그대로입니다. [검증 상세](REVIEW_DECISION_UX.md) ·
[실제 Qt 화면](ui-reviews/review-decision-ux/README.md).

**검수 정확도 (f21d9d2 기준)** 기본 사전/명시 오타와 기존 사용자 데이터 호환을 개선하고
태그의 숫자/언더바/복합어 구조를 보존합니다. 애매한 표기는 리포트에서 이번에만 변경/유지/
건너뛰기를 선택합니다. 관련60개 및 신규7개200%, 실제 Aseprite 합성 복사본의 저장·백업·
재열기 검증을 통과했습니다. [정책과 결과](TAG_REVIEW_ACCURACY.md) ·
[실제 Qt 화면](ui-reviews/tag-review-accuracy/README.md).
중첩 태그 분할 추가 수동 검증은 사용자 결정으로 보류했습니다. 엔진은 변경하지 않았습니다.

**중첩·겹침 태그 분할 (07636f7 승인)** 겹치는 태그는 한 묶음으로 유지하고, 안전 경계만
자동·직접 분할에 사용합니다. 실제 API41 합성 파일의 태그 및 픽셀/레이어/Duration 보존과
일반 파일 회귀 통과. 같은 출력 안에서 호스트 재정렬을 감지하면 공개하지 않습니다.
[검증·지원 범위](NESTED_TAG_SPLIT_IMPLEMENTATION.md) · [실제 UI](ui-reviews/nested-tag-split/README.md).
앞선 Windows 소스 실사용 테스트의 작업 표시줄 아이콘은 사용자가 정상 표시를 확인했습니다
(EXE 또는 런처 설치 시험 아님).

**Windows 실사용 후속 (3695d22 승인)** 설정에 사전/고정 백업 경로를 정리, 저장 확인에서
이번 백업 방식을 선택합니다. 빈 목록·정적 치환 예시·스크롤 공간·간소한 소개/주제별 도움말과
실제 검출값을 표시하는 분할 불가 진단을 개선했습니다. 중첩 분할은 지원 확대 없이 안전 경계를
검토했습니다. 소스 전용 Windows Shell ID 및 중복 없는 실제 제목, 아이콘 핸들과 viewport/
스크롤바 경계를 검증했습니다. 패키지·런처 ID/운영 버전은 유지했습니다. [검증과 결정](USABILITY_CLEANUP_IMPLEMENTATION.md) ·
[실제 Qt 화면](ui-reviews/usability-cleanup-20261202/README.md).

**시각 도움말 후속 (88667c7 승인)** 단일 기본 텍스트 창을 독립 규칙 카드/검수 전후 배경/
화살표/목적 설명으로 바꾸고 선택 상태·백업·기타 기능·접힌 기술 상세를 분리했습니다.
좁은 창은 비교를 세로로 배치하고 닫기는 스크롤 밖에 유지합니다. 최초 소개는 기존 그림과
규칙별 목적을 함께 제공합니다. 제품명/아이콘·설정·저장 확인·직접 분할 및 엔진/교정 정책은
재작업하지 않았습니다. 관련13개·신규5개200% 및 문법 검사 통과, 전체 회귀는 반복하지
않았습니다. [실제 Qt 화면](ui-reviews/help-visual-20261202/README.md) ·
[범위·검증·브라우저 제한](HELP_VISUAL_IMPLEMENTATION.md).
시안 HTML의 로컬 브라우저 열기는 보안 정책으로 차단되어 원문 구조만 확인했으며,
브라우저 렌더 검토 완료로 주장하지 않습니다. Qt 결과 화면은 실제 캡처로 확인했습니다.

README의 main.py 실행, create_build_info.py 및 AsepriteTagMaster.spec 빌드 절차를 따릅니다. [공통 배포 절차](https://github.com/rodetoast/southpaw-development-hub/blob/main/docs/RELEASE_GUIDE.md)

**다음 단계/미검증** GPT의 커밋 고정 이미지 검토와 독립 Windows 물리 입력/네이티브 창 시각·DPI,
큰 실제 리소스 성능, 네트워크/실제 ACL 백업 및 새 오타 규칙 실사용 확인. 소스 테스트나 로컬 후보 검증을
직원 설치·업데이트 완료로 간주하지 않습니다. 운영 후보 반영·서명·게시는 런처 담당의 별도 승인 후 진행합니다.

[README.md](https://github.com/rodetoast/toasty/blob/08d15a900fc05f4c8fe45539114c15435b1c4ed1/README.md) · [AsepriteTagMaster.spec](https://github.com/rodetoast/toasty/blob/08d15a900fc05f4c8fe45539114c15435b1c4ed1/AsepriteTagMaster.spec) · [개발 허브 요약](https://github.com/rodetoast/southpaw-development-hub/blob/main/projects/tag-master.md)
