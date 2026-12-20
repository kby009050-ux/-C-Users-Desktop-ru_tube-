# 루사연 쇼츠 — Google Gemini TTS 고정 음성 제작

공식 Google Gemini API (gemini-3.8-flash-tts, v1beta Interactions API)만 이용합니다.
Fal, Edge TTS, OpenAI TTS, HeyGen 또는 그 밖의 성우로 대체하지 않습니다.

## 1. 대본
승인된 대사만 `automation/lusayeon_gemini_request.json`의 `units`에 기록합니다.
각 단위에 고유한 숫자 id, scene, voice, text, style을 지정합니다.
지원 음성은 Kore, Orus, Sulafat, Algenib, Gacrux, Umbriel, Charon입니다.
같은 배역은 모든 단위에서 동일한 voice를 사용합니다.

## 2. 공식 Gemini 음성 생성
기존 GitHub Actions의 `GEMINI_API_KEY` secret으로 실행합니다. 키를 대본, 로그, 코드, 파일에 적지 않습니다.
대본 JSON을 갱신하면 전용 워크플로가 실행됩니다.
API 서버의 429/503 등 일시적 오류는 해당 단위만 제한적으로 재시도합니다.
400/401/403/404는 반복 호출을 중단하며 원인을 확인해야 합니다.
성공한 WAV와 manifest.json을 작업 아티팩트로 보관합니다(7일).
일부만 실패했다면 이미 만들어진 WAV를 보관하고, JSON의 only_ids에 실패하거나 누락된 id만 지정하여 다시 실행합니다.
다음 사연을 제작할 때 only_ids를 제거합니다.

## 3. 영상 후반 작업
원본 WAV들을 별도로 보관하고 각 클립 실제 길이를 기준으로 장면/자막 시간을 산출합니다.
음성 피치를 유지하도록 FFmpeg atempo=1.25를 정확히 한 번 적용합니다.
최종 영상은 1080×1920, 30fps, 50~70초, 8~10컷의 한국 드라마 실사풍입니다.
공식 로고 왼쪽 상단 고정, 자막 90~104px 흰색 굵은 고딕+검정 외곽선, 중요 대사는 노란색, 최대 두 줄.
자막 영역 Y=960~1190. 음성 누락, 파일 디코딩, 자막 싱크 및 등장인물 일관성을 검사합니다.
최종 영상은 음성 파일이 정상적으로 확보되고 검수된 뒤에만 전달합니다.

## 범위
이 워크플로는 Gemini 원본 WAV 생성을 자동화합니다. 전체 영상 렌더링과 직접 청취 검수까지 자동 완료되었다고 간주하지 않습니다.
