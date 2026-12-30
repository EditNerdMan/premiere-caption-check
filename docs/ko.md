# 프리미어 프로용 EditNerdMan Caption Check

[Director Studio 8 RC · Guide effects and approval workflow / 효과음 검수·선택 출력](../director/DIRECTOR8.md)

[Director Studio 7 Beta 1 · Install and evaluate / 평가판 설치 안내](../director/DIRECTOR7.md)

[Director Studio 6 RC1 · Evaluation / 방송 구성안·자료 대조·음량 검수](../director/DIRECTOR6.md)

[Director Studio 5 · 가편본 작가·음향 검수와 Premiere 27](../director/DIRECTOR5.md)

[Director Studio 4 · 방송 제작용 macOS 앱 시험판](../director/DIRECTOR4.md)

[Director Studio 3 · 방송 용어 교정, PDF 가이드, 음향 및 편집 그래픽 시험](../director/DIRECTOR3.md)

[Director Studio 2.0 · 연출 학습, 피사체 보호 및 Premiere 검수 탐색](../director/DIRECTOR2.md)

[Director 1.1 · 클린본과 종편본, 프로젝트에서 연출 학습하기](../director/LEARNING.md)

[Director Studio 1.0 · 한국어 받아쓰기부터 투명 자막 영상과 효과음까지](../director/STUDIO.md)

[Premiere Pro 26.x 전용 Caption Studio 26 v0.9 · 로컬 AI 응답어 교정과 의미 변화 경고](studio26.md)

[Broadcast Director · 영상 파일과 직접 링크로 자막 디자인 및 효과음 후보 분석](../director/README.md)

**[설치 없이 SRT 검사](https://editnerdman.github.io/caption-tools/check.html)** · **[두 자막 파일 비교](https://editnerdman.github.io/caption-tools/check.html#diff)** · **[Premiere 27.0 이상용 Caption Check 내려받기](https://github.com/EditNerdMan/premiere-caption-check/releases/latest)**

**120ms 공백을 찾을 수 있나요?** [가상 예시로 도전하기](https://editnerdman.github.io/caption-tools/check.html?sample=gap#diff) · [편집자 10명 공개 테스트 참여하기](https://github.com/EditNerdMan/premiere-caption-check/issues/2). 설치와 업로드 없이 진행합니다. 실제 자막과 화면 캡처는 올리지 마세요.

[English](../README.md) · [설치 안내](https://editnerdman.github.io/caption-tools/guide.html)

**개인·유료 편집 작업에 무료로 사용** · [사용 범위](../NOTICE.md) · [GitHub 릴리스](https://github.com/EditNerdMan/premiere-caption-check/releases)

납품 전 SRT 자막의 시간 겹침과 읽기 속도를 확인하세요. 원본과 수정본을 각각 읽어 검토할 구간이 얼마나 남았는지 보여 줍니다. 자막 파일과 프리미어 프로젝트는 변경하지 않습니다.

![수동 교정 전후의 자막 겹침과 읽기 속도 비교](demo.gif)

예제에서 편집자가 두 번째 자막을 2.800~3.300초에서 3.000~4.000초로 바꿨습니다. 위 그림은 결과를 설명하는 도해입니다. 패널에서는 글자로 표시합니다.

## Caption Diff로 수정본 검토하기

[세 버전 비교 실습](https://editnerdman.github.io/caption-tools/check.html?sample=stages#diff)에서 1단계에 생긴 120ms 공백이 2단계에서 어떻게 없어지는지 확인하세요.

[웹에서 변경점 분석](https://editnerdman.github.io/caption-tools/check.html#diff)을 열고 **상세 예시 보기**를 누르세요. 수정본의 1번과 2번 사이에는 120ms 공백이 있고, 뒤쪽 두 자막은 하나로 합쳐졌습니다. **검토 구간만 보기**로 공백을 찾은 뒤 **TXT 저장**을 누르면 현재 보고서를 저장합니다. **자막 번호와 시각을 뺀 요약**을 선택하면 집계와 검토 사유만 저장합니다. 모든 보기에서 대사와 파일명은 제외됩니다.

[공백 예시](https://editnerdman.github.io/caption-tools/check.html?sample=gap#diff)에서 검토 구간만 봐도 120ms 공백이 보이나요? [GitHub 공개 이슈에 결과를 남겨 주세요](https://github.com/EditNerdMan/premiere-caption-check/issues/new?template=caption-diff.md). 가상 예시만 사용하고 파일, 화면 캡처, 보고서는 올리지 마세요.

| 작업 | 사용할 도구 |
| --- | --- |
| 문구·시각 변경, 분할·병합·재분할 확인 | [웹 비교](https://editnerdman.github.io/caption-tools/check.html#diff) 또는 [로컬 명령줄](diff26.md)에서 UTF-8 SRT 두 개를 비교하세요. |
| Premiere 2026에서 내보낸 자막 두 개 비교 | 별도 시험판 [Caption Diff 26 Lab 0.2.0](diff26.md#lab26) 또는 [Preview 0.1.1](diff26.md#한국어)을 사용하세요. 두 빌드 모두 macOS의 Premiere Pro 26.0.2에서 예제 파일로 확인했습니다. 분할·병합 보고서는 웹과 명령줄에서 제공합니다. |
| 자막 파일 하나의 겹침과 읽기 속도 확인 | [웹 검사기](https://editnerdman.github.io/caption-tools/check.html) 또는 Premiere 27.0 이상용 Caption Check 1.2.0을 사용하세요. |

비교 과정에서 타임라인은 바뀌지 않습니다. 변경점은 원음과 대조하세요.

## Caption Check 설치와 첫 검사

1. Premiere Pro 27.0 이상을 대상으로 만든 독립 배포용 빌드입니다. [최신 릴리스](https://github.com/EditNerdMan/premiere-caption-check/releases/latest)에서 `EditNerdMan-Caption-Check-1.2.0.ccx`를 받고 [SHA-256](../packages/SHA256SUMS)을 대조하세요. 1.2.0은 1.1.0에서 이름과 버전만 바뀌었고 검사 기능은 같습니다. macOS 26.3의 Premiere Pro 27.0.0에 설치해 예제 파일로 실행을 확인했습니다. Windows는 확인하지 않았습니다.
2. CCX를 열고 Creative Cloud 데스크탑 앱에서 배포자와 외부 플러그인 경고를 확인합니다. 설치가 차단된 환경에서는 브라우저 검사를 이용하세요.
3. 프리미어 **창 → UXP 플러그인 → EditNerdMan Caption Check**를 엽니다. 초당 12자로 설정하고 **전후 예시**를 누릅니다. 확인 필요 2 → 0, 겹침 2 → 0, 속도 1 → 0이 표시됩니다.
4. 파일로 연습하려면 [원본](../examples/before.srt)과 [수정본](../examples/after.srt)을 각각 내려받아 **원본 선택** 후 **수정본 비교**를 누릅니다. 두 문서의 문구와 구간 대응은 따로 확인하세요.
5. 제거할 때는 Creative Cloud 데스크탑의 플러그인 관리에서 해당 제품의 더보기 메뉴를 열고 제거를 선택합니다.

## 판독과 한계

시간 형식, 종료점 오류, 빈 문안, 순서, 겹침, 읽기 속도를 확인합니다. 겹친 두 자막 모두 표시하며 번호는 파일에 등장한 순서입니다. 시작과 직전 종료가 같으면 겹치지 않습니다. 한 구간에 여러 경고가 붙을 수 있습니다.

UTF-8 SRT, 최대 1만 구간, 자바스크립트 문자열 길이 200만 단위까지 검사합니다. 파일당 경고 상세는 앞 100건까지입니다. 속도 기준은 초당 1~80자의 정수이며 기본 12자는 예시입니다. 공백을 정리하고 태그를 제거한 뒤 문장 부호와 남은 공백도 셉니다. 자동 수정과 음성 동기 검사는 제공하지 않습니다.

파일은 선택 후 로컬에서 읽습니다. 오류 신고에는 재현용 가상 문장만 사용하세요. 방송 원본, 개인 연락처, 파일 경로는 올리지 마세요.

[검증 범위와 설치 문제](install.md) · [사용 범위](../NOTICE.md) · [오류 신고](https://github.com/EditNerdMan/premiere-caption-check/issues/new/choose)

[자막 사고를 잡는 과정은 유튜브 EditNerdMan에 있습니다.](https://www.youtube.com/@EditNerdMan)
