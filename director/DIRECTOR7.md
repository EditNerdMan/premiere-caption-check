# Director Studio 7.0 Beta 1

Local Korean broadcast editing tools for Apple silicon macOS and Premiere Pro 27.x. Public evaluation build with source and an optional UXP panel. Installation requires uv, Xcode command line tools and internet access for dependencies and Whisper weights. This package is locally signed during the build. It has no Developer ID signature or notarization. No customer or source media is bundled.

## Try it on a copy

1. Download the [repository source](https://github.com/EditNerdMan/premiere-caption-check/archive/refs/heads/director-7-beta-1.zip), extract into a fresh folder and open the director directory. Check the version in BuildDesktop.command before installing. For repeatable results download a specific commit.
2. Run `bash Install.command` inside that folder. Keep the built app and installed files together. For rollback, reopen the previous folder. Do not replace your previous release.
3. Start with a 15-second copy. Review flagged text and the mix before exporting. Use a separate Premiere project with [Director27.ccx](Director27.ccx). Choose the completed result folder. The original sequence is preserved. Imported items and proof sequences persist.
4. Report issues through [GitHub Issues](https://github.com/EditNerdMan/premiere-caption-check/issues) with OS, host version, synthetic reproduction and expected vs actual results. Do not upload client material, local paths or names. No telemetry.

## 방송 편집 검수

- **6.1–6.3 연출 타이밍**. 기존 결과 폴더에 길이가 맞는 분리 효과음 reference-effects.wav를 추가한 뒤 설치 폴더에서 `.venv/bin/python rhythm.py timing.json SHOW1 SHOW2`를 실행합니다. 대사 시작·끝, 여백, 반응 표현에 따라 상대 시간을 집계합니다. 앱에서 연출 타이밍 JSON을 선택하면 experimental-timing.json에 별도 제안을 만듭니다. 기본 추천과 자동 배치에는 적용하지 않습니다. 효과음 폴더의 roles.json에는 `{"hit-001.wav":{"roles":["surprise","turn"],"band":"mid"}}`처럼 직접 확인한 태그를 지정합니다. 웃음·긴장 등은 문구 단서로만 추정합니다.
- **6.4 음향**. 대사, 배경음, 선택한 현장음, 효과음을 별도 입력으로 처리합니다. 현장음은 −12 dB로 더합니다. 음악이 이미 포함된 믹스에 반복 적용하지 마세요. monitor.mp4는 검토용이고 levelled.wav와 level.json은 보정 결과입니다. 자동 효과음은 끈 상태로 시작합니다.
- **6.5 구성안**. paper.json에서 근거 발화와 상황 표현, 여백을 확인합니다. [자료 대조 절차](DIRECTOR6.md)를 함께 사용합니다. 인용과 사실관계는 직접 확인해야 합니다.
- **6.6–6.7 디자인**. 디자인 구조 버튼은 PDF 페이지와 개체 수, PSD에서 읽을 수 있는 레이어와 경계, MOGRT 공개 조절 항목을 JSON으로 저장합니다. 모션 복원은 지원하지 않습니다. 시간표로 확인한 화자만 프로필의 `"speakerStyles":{"진행자":2}`처럼 1–5번 스타일에 연결합니다. 익명 발화 그룹은 실제 신원으로 취급하지 않습니다.
- **6.8 Premiere**. 자막 전체 버튼은 별도 시퀀스에서 MOGRT를 순서대로 추가합니다. 텍스트·길이 확인 실패 또는 중단 시 이미 삽입한 항목이 남습니다. 먼저 12개 시험 기능으로 확인하세요. 패널 기본 오디오는 대사와 효과음입니다. 보정 믹스는 기존 소리를 음소거한 뒤 별도로 배치합니다.
- **6.9 검수**. 서로 다른 세 프로그램의 대사·음악·효과음 트랙 총 59분 5초를 평가했습니다. 1,130개 자막 중 387개는 검토 표시가 붙었습니다. 250ms 허용 범위에서 기존 추천 13/75, 타이밍 학습 4/75가 검출 지점과 일치했습니다. 새 모델은 실험용입니다. 세 영상의 약 15초씩만 Premiere 27에서 직접 조립했습니다. 편집 가능한 자막 18개의 배치가 저장 후 유지됐습니다. 패널 전체 버튼은 모의 시험으로 검증했습니다.
- **7.0 출시 범위**. 평가용 소스와 패널만 제공합니다. 타사 모델, 폰트, 음원과 입력 자료의 사용 권한은 별도로 확인하세요. 고객 기기 설치와 편집자 시간 절감, 방송 납품 품질은 확인 전입니다.
