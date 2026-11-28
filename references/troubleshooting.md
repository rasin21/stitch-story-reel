# 문제 해결

## 빌드(build_project.py)
| 증상 | 해결 |
|---|---|
| `No module named 'numpy'` / `scipy` | `python -m pip install --user numpy scipy` (사용자 허락 후) |
| `ffprobe`/`ffmpeg`를 찾을 수 없음 | ffmpeg를 설치하고 PATH에 추가한다(Windows: `winget install Gyan.FFmpeg`, 허락 후). 새 터미널에서 다시 실행 |
| `already holds a project` | 의도한 재생성이면 `--force`를 붙인다. 손으로 고친 stage.html이 덮어써진다는 것을 먼저 알린다 |
| `use 3 to 8 items` | 항목 수를 조정한다. 9개 이상이면 두 편으로 나누기를 권한다 |
| `has no alpha channel` 경고 | 패치 배경이 네모로 보인다. patch-images.md의 배경 제거 대안을 따른다 |
| `loudnorm measurement failed` | 음악 파일이 손상되었거나 지원하지 않는 형식이다. mp3/wav/m4a로 변환해 다시 준다 |
| Windows 콘솔에서 한글이 깨지거나 `cp949` 오류 | `set PYTHONIOENCODING=utf-8`(PowerShell: `$env:PYTHONIOENCODING='utf-8'`) 후 실행 |
| 한글이 들어간 경로에서 ffmpeg 실패 | 빌더는 음악을 ASCII 임시 경로로 복사해 처리한다. 수동 명령이라면 파일을 영문 경로로 복사해서 쓴다 |

## HyperFrames
| 증상 | 해결 |
|---|---|
| 스냅샷이 빈 화면 / 갈색 화면 | three.js CDN(jsdelivr) 접속이 필요하다. 네트워크를 확인한다. `buildReady` Promise가 실패하면 콘솔에 `img ...` 오류가 찍힌다. 그러면 패치 경로를 확인한다 |
| 렌더가 매우 느림 | WebGL은 스크린샷 캡처로 떨어진다(정상). 21초 60fps는 PC에 따라 5~15분 걸린다. 백그라운드로 실행하고 기다린다 |
| 렌더 파일이 30 MiB 초과 | 정상이다. 원격(휴대폰) 전달만 안 될 뿐이다. 공유용이 필요하면 `ffmpeg -i in.mp4 -c:v libx264 -crf 24 -preset slow -c:a copy out_small.mp4` |

### 무시해도 되는 경고
- `composition file has N lines` — 장면이 한 파일인 구조라 생기는 경고다.
- `Nothing on screen changes for … s` — 캔버스(WebGL)라 정적 분석기가 움직임을 못 본다. 스냅샷으로 확인했다면 무시한다.
- `fonts still loading after 5000 ms: NodiSerif` — 23MB 가변 폰트라 늦게 로드된다. 장면 코드가 `document.fonts.load`로 기다리므로 렌더에는 영향이 없다. 스냅샷 엔드카드 제목이 세리프 자수로 나오는지만 확인한다.
- `file size` 관련 경고 — 폰트·패치 용량 때문이다.

### 고쳐야 하는 경고
- `Audio "…" is X s but its slot is Y s` — 효과음 길이와 슬롯이 다르다. 빌더가 자동으로 맞추지만, 손으로 바꿨다면 `data-duration`을 실제 길이로 맞춘다.
- `overlapping clips on track` — 같은 트랙의 오디오가 겹친다. `data-track-index`를 비어 있는 번호로 바꾼다.

## 이미지 생성(gpt-image)
| 증상 | 해결 |
|---|---|
| 로그인 필요 / 인증이 API 키 방식 | 우회하지 않는다. 사용자에게 ChatGPT 로그인을 안내하거나 업로드 경로(B)로 전환한다 |
| 사용량 한도 | 업로드 경로(B)로 전환하고, 남은 항목의 프롬프트만 전달한다 |
| 투명 배경이 안 나옴 | 1회 재시도 → 흰 배경으로 만든 뒤 편집으로 배경 제거 → 그래도 안 되면 업로드 경로 |
| 글자 철자 오류 | 패치 안 영문을 줄이거나 없앤다(한글 제목은 코드가 얹으니 정보 손실이 없다) |
| `Codex completed but did not write the requested image` | 생성은 성공했는데 저장만 실패한 경우다(공백 없는 경로에서도 생긴다). 다시 생성하지 않는다(사용량 낭비). 단독 생성은 오류에 찍힌 `~/.codex/generated_images/<id>/exec-*.png`를 복사한다. 일괄 생성은 오류가 경로를 알려 주지 않으므로 `ls -t ~/.codex/generated_images | head -<실패 수>`로 가장 최근 폴더를 모아 번호를 붙인 그리드를 만들고, 눈으로 보고 어느 항목인지 짝지어 `assets/patches/NN_slug.png`로 복사한다. `ffprobe`로 `rgba`인지 확인한다 |
| `Batch manifest must stay inside the active workspace` | manifest를 프로젝트 폴더 안(`prompts/batch.json`)에 두고, 그 프로젝트 폴더에서 실행한다 |
| 콘솔 출력 중 `cp949` 오류(프롬프트 JSON 출력 시) | `PYTHONIOENCODING=utf-8`을 붙여 실행한다 |
