# 독립 Windows 검증용 합성 데이터

`synthetic.aseprite`는 Aseprite 1.3.18.6에서 이번 시험용으로 생성한 16×16/4프레임 파일입니다. 업무 원본에서 가져온 자료가 없습니다.
SHA-256: `d21ff8dc06f5274d4c488fbd6bdaFC52e52aea06379f23974e835cc79f7bbd8e` (대소문자 무관).

1. 파일을 격리 작업 폴더에 복사해 `review-copy.aseprite`에서만 작업합니다. 원본 픽스처는 수정하지 않습니다.
2. 신규 설치 확인을 먼저 합니다. 호환성 확인용으로는 **다른** 격리 폴더에 후보 ZIP을 풀고, 예시 설정의 `aseprite_path`와 `backup_folder`를 시험 PC의 실제 호스트 및 미리 만든 전용 폴더로 바꾼 뒤 `settings.json` 이름으로 놓습니다. 예시 사전은 같은 폴더의 JSON에 둡니다. 기존 직원 설정은 사용하지 않습니다.
3. 저장 전후를 비교합니다. 리포트에서 `Ultskill`은 `UltSkill`을 직접 선택합니다. `Fixturelex`는 합성 사용자 오타 규칙입니다.

| 저장 전 (태그:Repeat) | 저장 후 |
| --- | --- |
| `Attck:0` | `Attack:0` |
| `Ultskill:0` | `UltSkill:0` |
| `Idle_(Loop):0` | `Idle_(Loop):1` |
| `Fixturelex:0` | `FixtureLegal:0` |

읽기 전용 조회: `aseprite.exe -b review-copy.aseprite --script list_tags.lua`.
판단 확정 전후 복사본 해시는 같아야 합니다. 저장 후 고정 백업의 해시는 저장 전 복사본과 같고, 원본 픽스처는 불변이어야 합니다.
사전과 설정은 검수·저장만으로 변경되지 않아야 합니다. 최초 소개의 완료 표시는 신규 설정에 저장될 수 있습니다.
