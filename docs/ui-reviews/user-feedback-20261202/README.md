# 사용자 피드백 구현 화면 — 2026-12-02

승인 기준 [8b8b808](https://github.com/rodetoast/toasty/tree/8b8b80850d4ccdd43e1520687bb47c5915be84cb/docs/design-references/user-feedback-20261202),
실제 구현 [7a61ed2](https://github.com/rodetoast/toasty/commit/7a61ed2fb4c770a94f42c2246b1dfb0715b281d8).
운영 배포가 아닌 v0.4.0 개발 소스입니다. 이름/제품 아이콘/버전은 유지했습니다.

## 실제 Qt 화면

HTML 렌더가 아닌 Python/PyQt6 위젯을 offscreen으로 캡처했습니다. 표와 경로는 합성 예제이며,
`D:/Aseprite_Backup`은 설정 편집 예시로 저장하지 않았습니다. 캡처 작업은 리소스를 저장하지 않습니다.

| 화면 | 100% | 200% |
| --- | --- | --- |
| 메인 | [보기](100/workspace.png) | - |
| 태그 단어 바꾸기 | [보기](100/replacement.png) | - |
| 좁은 메인 | [보기](100/workspace-narrow.png) | - |
| 검수 리포트 | [보기](100/report.png) | - |
| 좁은 리포트 | [보기](100/report-narrow.png) | - |
| 사전 / 사용자 오타 | [사전](100/dictionary.png) · [오타](100/typo-rules.png) | - |
| 자동 개수 분할 | [보기](100/split-auto.png) | [보기](200/split-auto.png) |
| 직접 경계 / 경계 선택 | [직접](100/split-manual.png) · [선택](100/split-boundary.png) | - |
| 최초 소개 | [보기](100/introduction.png) | [보기](200/introduction.png) |
| 환경 설정 | [보기](100/settings.png) | [보기](200/settings.png) |
| 고정 백업 편집 | [보기](100/backup-settings-editing.png) | - |
| 실제 검수 규칙 도움말 | [보기](100/rules-help.png) | - |
| 저장 확인 / 백업 경로 | [보기](100/save-confirmation.png) | [보기](200/save-confirmation.png) |

![자동 출력 개수 분할](100/split-auto.png)

![소개](100/introduction.png)

![저장 확인과 백업 위치](100/save-confirmation.png)

## 검증과 한계

- 엔진52/GUI23/UI13/polish11, 신규10 및 안정성/문법 검사 통과. 신규10·GUI23은 200%에서도 통과.
- 실제 Aseprite 임시 복사본 자동3개·직접4개 분할: 재열기/픽셀/메타데이터/태그/Duration 검증.
  기존 출력 충돌/태그 부족 요청 차단 및 원본 SHA 불변 확인.
- 동명 파일2개 고정 백업 경로 분리/SHA, 실제 태그·Repeat 저장 후 검증, 백업 입력 제외 확인.
- Windows build26200 실제 Qt 창9종에 DWM dark attribute20=1을 조회하고 정상 종료 확인.
  위 캡처에는 OS 프레임이 없으므로 수동 타이틀바 시각 검수와 동일하게 주장하지 않습니다.
- 실제 큰 파일 성능, 독립 PC 물리 입력/DPI, OS 파일 선택기 테마, 네트워크/실제 ACL·전원 중단,
  향후 EXE/런처 업데이트는 미검증입니다. 제품 빌드·운영 배포는 하지 않았습니다.

[규칙 감사·안전 정책 상세](../../USER_FEEDBACK_IMPLEMENTATION.md) · [현재 개발 상태](../../PROJECT_STATUS.md).
