## 최신 개발 세션 시작 안내 (2026-11-17)

소스 저장소는 [rodetoast/toasty](https://github.com/rodetoast/toasty)로 이전됐습니다. 최신 개발 소스·기획 기록은 **[codex/migration-checkpoint-20261117](https://github.com/rodetoast/toasty/tree/codex/migration-checkpoint-20261117)**에서 이어갑니다. [AGENTS.md](AGENTS.md)와 연결된 기존 개발 기록을 먼저 확인하세요.

이 브랜치는 검토된 개발 보존본이며 정식 Release 승인·신규 기능 검증을 의미하지 않습니다. 기존 배포 파일/업데이트 채널과 프로그램 내부 식별자는 그대로 유지합니다. 아래 README와 과거 결정·검증 기록도 보존합니다.

---

# Aseprite Tag Tools

개발 상태: [PROJECT_STATUS](docs/PROJECT_STATUS.md). 2026-12-01 UI/UX 개선은
`codex/tagmaster-ui-refresh-20261201`의 개발 소스이며 기존 운영0.4.0 EXE와 다릅니다.
[실제 Qt 화면 갤러리](docs/ui-reviews/southpaw-refresh/README.md) ·
[구현·사용자 데이터 호환성·검증](docs/UI_REFRESH_IMPLEMENTATION.md).
[2차 완성도 구현 갤러리](docs/ui-reviews/southpaw-polish/README.md) ·
[Pretendard/리소스·실행 상태·검증](docs/UI_POLISH_IMPLEMENTATION.md).
신규 오타 규칙은 기존 settings.json의 typo_corrections 키에 저장됩니다.

2026-12-02 [사용자 피드백 화면](docs/ui-reviews/user-feedback-20261202/README.md) ·
[분할/백업 정책·검수 규칙 감사·검증](docs/USER_FEEDBACK_IMPLEMENTATION.md).
개발 소스는 용량 제한 없이 자동 출력 개수 또는 직접 태그 경계로 분할합니다.
백업은 원본 옆/사용자 고정 폴더를 선택하며, 기존 운영0.4.0에는 아직 배포하지 않았습니다.

최신 [확정 제품명·아이콘 및 최종 UX 화면](docs/ui-reviews/product-identity-20261202/README.md) ·
[호환성·검증·미검증](docs/PRODUCT_IDENTITY_IMPLEMENTATION.md).
표시명은 **Aseprite Tag Tools**이며 `tag-master`, `AsepriteTagMaster.exe`, 설정·사전 경로는 유지합니다.
사용자 확정 원본 아이콘은 [디자인 자료](docs/design-references/product-identity-20261202/README.md),
향후 EXE/런처용 ICO·PNG는 `assets/product/`에 있습니다. 새 제품 빌드는 아직 하지 않았습니다.

후속 [카드형 도움말·최초 소개 화면](docs/ui-reviews/help-visual-20261202/README.md) ·
[시각 참고 적용/검증 범위](docs/HELP_VISUAL_IMPLEMENTATION.md).

Aseprite(`.ase`, `.aseprite`) 파일의 애니메이션 태그(Tags) 이름과 속성을 자동으로 검수하고 일괄 수정해주는 Windows 데스크톱 애플리케이션입니다.

## 주요 기능 (Features)
1. **드래그 앤 드롭 지원**: 여러 개의 Aseprite 파일을 한 번에 불러와 작업할 수 있습니다.
2. **자동 네이밍 규칙 적용**:
   - 모든 단어의 첫 글자를 대문자로 변환 (`expose_groggy` -> `Expose_Groggy`)
   - `_` 기준 단어 분리 및 띄어쓰기 없는 합성어(예: `powerwave`)를 자동으로 쪼개어 대문자 적용 (`PowerWave`)
3. **스마트 스펠링 교정**:
   - 내장된 '단어 사전'을 기준으로 태그 이름의 스펠링 오류를 자동 탐지 및 교정 (예: `Attck` -> `Attack`)
   - UI 내에서 단어 사전을 언제든 커스텀 및 편집 가능
4. **다중 일괄 단어 치환**: 
   - 특정 단어(예: `Break` -> `Groggy`)를 일괄적으로 찾아 바꾸는 기능을 다중 규칙으로 적용 가능
5. **안전한 검수 리포트**:
   - 파일 수정 전, 어떤 태그가 어떻게 바뀌고 어떤 규칙이 위반되었는지 표 형태로 미리보기 제공
   - 적용을 원치 않는 태그는 개별적으로 체크 해제 가능
6. **Aseprite 원본 보호**: Aseprite Lua API로 저장하며, 백업 및 저장 후 검증으로 실패를 감지합니다. 모든 손상 가능성을 없앤다는 보장은 아닙니다.

## 설치 및 실행 방법 (How to Run)

1. Python 3.9 이상 설치
2. 가상환경 세팅 및 라이브러리 설치
```bash
python -m venv venv
.\venv\Scripts\activate
pip install PyQt6 wordninja thefuzz python-Levenshtein
```
3. 프로그램 실행
```bash
python main.py
```
*(참고: 프로그램 내에서 본인 PC의 `aseprite.exe` 경로를 지정해주어야 합니다.)*

## 기술 스택 (Tech Stack)
- **Python 3**
- **PyQt6** (GUI)
- **Aseprite CLI & Lua API** (File parsing & modification)
- **Wordninja** (Natural Language Processing for word splitting)
- **TheFuzz** (String matching & Spell checking)

## 릴리즈 패키징 정책

- 후보 폴더명: `AsepriteTagTools_v0.5.0_<build>_Candidate`
- 런처 인계 ZIP: `tag-master--0.5.0-rc2-<build>.zip` (`app_id--release_id.zip`)
- zip 내부 구성:
  - `AsepriteTagMaster.exe`
  - `custom_dictionary.json`
  - `VERSION.txt`

exe 파일명은 안정성을 위해 `AsepriteTagMaster.exe`를 유지합니다. 버전은 앱 내부, `VERSION.txt`, 폴더명, zip 파일명에서 확인합니다.

빌드 전에는 현재 git 커밋 정보를 `_build_info.py`로 생성한 뒤 PyInstaller를 실행합니다.

```bash
venv\Scripts\python.exe create_build_info.py
venv\Scripts\python.exe -m PyInstaller --clean --noconfirm AsepriteTagMaster.spec
```

`_build_info.py`는 빌드 시점 생성 파일이며 git에 커밋하지 않습니다.

런처 계약: onefile, 실행 파일 `AsepriteTagMaster.exe`, 작업 디렉터리 `.`.
필수 경로는 `custom_dictionary.json`, `VERSION.txt`입니다. 업데이트에서는 기존
`custom_dictionary.json`, `settings.json`, `aseprite_tag_master_error.log`를 보존합니다.
설정 및 로그는 새 ZIP에 넣지 않고, 런처용 아이콘 `assets/product/launcher-icon.png`는 별도로 인계합니다.
