# AsepriteTagMaster 개발 현황

확인일 2026-12-01 · 기본 브랜치 `main` · [UI 개발 브랜치](https://github.com/rodetoast/toasty/tree/codex/tagmaster-ui-refresh-20261201) · [2차 구현 8597d1b](https://github.com/rodetoast/toasty/commit/8597d1b259d9ba1896d722364fe1937ab1ac19cb)

애니메이터가 Aseprite 태그 이름과 속성을 규칙에 맞춰 일괄 검수·수정합니다.

- 제품 표시명 **AsepriteTagMaster** · 런처 app_id `tag-master`
- 기술 구성 Python, PyQt6, Aseprite Lua, PyInstaller
- 구현 기능 파일 일괄 불러오기, 규칙·사전 기반 검수, 변경 미리보기와 개별 적용 선택

## 배포 상태

**0.4.0** · `0.4.0-team-7263f8d` · `tag-master--0.4.0-team-7263f8d.zip` (onefile) · 실행 파일 `AsepriteTagMaster.exe`. [Rod 운영 카탈로그](https://github.com/rodetoast/creative-group-releases/releases/tag/rodetoast-catalog-000015)

소스 저장소의 독립 Latest Release는 확인되지 않았습니다.

## 개발과 검증

소스와 운영 표시 버전은 0.4.0이지만 동일한 제품 바이트가 아닙니다. 승인 기준
19bb676의 분할/안정화 소스를 보존해 별도 개발 worktree에서 UI를 개선했습니다.
원본 Desktop main/7263f8d 및 미커밋 작업은 그대로 유지했습니다. 새 EXE/ZIP은 만들지 않았습니다.

**구현** 공통 테마, 파일 중심 메인·접이식 치환/로그, 읽기 전용 리포트와 선택 동기화,
사전 검색/기본 보호, 영구 사용자 오타 규칙, 제안 단어 등록·이번 검수 무시, 분할 프레임 막대,
초기 소개 및 별도 설정. 이름·제품 아이콘·app_id·실행 파일명·기존 사용자 데이터 경로 유지.
10MB 분할 엔진은 변경하지 않았습니다. 신규 규칙은 settings.json 추가 키로 저장합니다.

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

**이력** 설계 자료 등록 당시에는 구현 전이었으며, 이후 사용자 승인으로 위 개발 브랜치에서 구현했습니다.
[담당 GPT 인계 및 화면별 적용 참고](design-references/southpaw-ui-refresh/README.md).

## 패키징과 다음 단계

README의 main.py 실행, create_build_info.py 및 AsepriteTagMaster.spec 빌드 절차를 따릅니다. [공통 배포 절차](https://github.com/rodetoast/southpaw-development-hub/blob/main/docs/RELEASE_GUIDE.md)

**다음 단계/미검증** GPT의 커밋 고정 이미지 검토와 독립 Windows의 물리 입력/네이티브 창·DPI,
실제 >10MB 샘플 및 새 오타 규칙의 실사용 확인. 소스 테스트를 EXE·직원 업데이트 검증으로
간주하지 않습니다. 새 버전·빌드·패키징·운영 배포는 별도 승인 후 진행합니다.

[README.md](https://github.com/rodetoast/toasty/blob/08d15a900fc05f4c8fe45539114c15435b1c4ed1/README.md) · [AsepriteTagMaster.spec](https://github.com/rodetoast/toasty/blob/08d15a900fc05f4c8fe45539114c15435b1c4ed1/AsepriteTagMaster.spec) · [개발 허브 요약](https://github.com/rodetoast/southpaw-development-hub/blob/main/projects/tag-master.md)
