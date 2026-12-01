# (3) Aseprite TagMaster — 2차 UI/UX 실제 구현

2026-12-01 · Windows / Python 3.13 / PyQt6 / **Qt offscreen 위젯 캡처**.
구현 소스 [8597d1b259d9ba1896d722364fe1937ab1ac19cb](https://github.com/rodetoast/toasty/commit/8597d1b259d9ba1896d722364fe1937ab1ac19cb).
기준 [승인 방향 cc2ab0d](../../design-references/southpaw-ui-refresh/POLISH_DIRECTION.md),
[1차 구현 갤러리](../southpaw-refresh/README.md).

HTML 시안이 아닌 실제 Qt 구현입니다. 파일/태그 데이터는 합성입니다. 설정 확인 화면 두 장은
설치된 실제 Aseprite의 --version 응답과 임시 설정 저장 후 메인 상태를 촬영했습니다.
물리 Windows·운영 EXE·설치/업데이트 검증은 아닙니다. 제품명·아이콘·버전0.4.0은 유지했습니다.

## 메인과 치환

![Pretendard·선형 아이콘·파일명 우선·접기 방향·선택 분할 수](100/workspace.png)

파일명과 보조 폴더를 분리하되 내부 식별·선택·툴팁·실행 대상은 전체 경로를 유지합니다.
동일 이름의 Characters/Effects 파일이 구분됩니다.

![변환 테스트 입력·출력과 실제 파일 미변경 안내](100/replacement.png)

[좁은 창 100%](100/workspace-narrow.png) · [200%](200/workspace-narrow.png).

## 검수 리포트

![핵심 집계·모양으로 구분한 체크 상태·실제 Repeat 전후·제안 처리](100/report.png)

수정 후보/확인 필요/충돌 차단과 분석 실패를 실제 집계합니다. 세부 통계는 별도로 펼칩니다.
Repeat 값이 없을 때는 0으로 가정하지 않고 **미확인 → 1**로 표시합니다(별도 테스트).
기존 태그/변경 태그 이름만 복사하는 메뉴도 있어 속성 주석을 이름으로 잘못 복사하지 않습니다.
[좁은 리포트 100%](100/report-narrow.png) · [200%](200/report-narrow.png).

## 사전 및 규칙

![검색 결과 수·출처 필터·기본 단어 보호와 제거 불가 이유](100/dictionary.png)

![읽기 전용 기본 오타 규칙과 사용자 규칙](100/typo-rules.png)

교정 방식 안내는 요청 시 현재 치환/영구 오타/정상 단어 보호/이번 검수 무시의 차이를 설명합니다.
새 교정 알고리즘·프리셋·저장 경로 변경은 없습니다.

## 태그 경계 분할

![중복 순번 제거·경계 체크와 점선·프레임 막대·출력별 계획표](100/split-boundary.png)

분할 계획 표는 결과 파일명/태그 구간/원본 프레임/저장 후 용량 확인 상태입니다.
상세 태그 목록은 펼쳐 볼 수 있고 자동 계획의 잠정성, 실제 실행 결과와 구분합니다.
10MB·작은 파일 직접 분할 금지·원본 및 결과 보호 엔진은 그대로입니다.
[전체 계획](100/split-manual.png) · [경계 200%](200/split-boundary.png).

## 최초 소개

![선택 적용·백업과 태그 경계 분할의 Qt 그래픽 예시](100/introduction.png)

합성 설명 그림이며 실제 파일을 생성하지 않습니다. 기존 설정 사용자는 강제 표시하지 않으며
도움말로 다시 열 수 있습니다. [200% 그래픽](200/introduction.png).

## Aseprite 상태

[경로 없음 화면](100/settings.png)과 구분되는 실제 응답 확인 화면입니다.

![실제 설치 Aseprite 1.3.18.6-x64 --version 성공](100/settings-verified.png)

![임시 설정 저장 후 동일 경로 메인 성공 상태 유지](100/workspace-verified.png)

성공은 이 세션의 해당 경로 --version 응답만 의미합니다. 파일 저장 검증은 별도입니다.
경로 변경/늦은 결과 무효화, 확인 중 저장·취소 등 비활성 동기화는 자동 테스트로 확인했습니다.

## 검증 경계

- 신규11 및 GUI23: Qt 배율100/125/150/200% 통과. 기존 UI13·안정성·문법 검사 통과.
- Pretendard/OFL 출처 blob 일치, 폰트 fallback, 선형 아이콘, 네 가지 체크 표식 픽셀 비교 통과.
- spec의 assets 포함은 빌드 없는 preflight로 확인. 실제 EXE 리소스 로딩은 미검증.
- 분할 엔진52 및 1차 실제 복사본 저장/백업 통합 결과는 동일 코드 근거로 재사용(재실행 아님).
- 원본 Aseprite 파일 미수정. 물리 DPI/입력/네이티브 창, 독립 PC 및 실제 >10MB 파일은 미검증.
- [구현·상태 모델·검증 상세](../../UI_POLISH_IMPLEMENTATION.md).
