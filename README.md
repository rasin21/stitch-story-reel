# Stitch Story Reel 🧵

**주제 하나만 주면, 리넨 천 위에 자수 패치가 한 땀씩 꿰매지는 3D 모션 영상을 기획부터 렌더까지 만들어 주는 Claude Code 스킬**

<p align="center">
  <a href="samples/nodi-profile_16x9.mp4"><img src="samples/preview.gif" alt="16:9 샘플 미리보기 — 노디 프로필" width="100%"></a>
</p>
<p align="center"><b>16:9 샘플 · 노디 프로필</b> · 7항목 · 21초 · 120BPM 합성 음악 → <a href="samples/nodi-profile_16x9.mp4">전체 영상(mp4) 보기</a></p>

---

## 어떤 영상을 만드나요

```
[항목 1~N]  패치 자수 → 자수 제목 → 원단 라벨 '툭' → 잠깐 멈춤 → 실을 따라 다음 패치로
[전체 보기] 카메라가 높이 빠지며 모든 패치 + 노란 물결 실
[엔드카드]  자수 큰 제목 → 손글씨 부제 → 항목 목록 → 원단 버튼
길이 = (2 × 항목 수 + 7) × 속도   (7항목·기본 속도 → 21초)
```

자기소개, 브랜드 프로필, 서비스 소개, 추천 목록, 여행지, 카페 메뉴판처럼 **키워드 3~8개**로 정리되는 주제면 무엇이든 됩니다.

| 비율 | 해상도 | 배치 |
|---|---|---|
| 16:9 (유튜브) | 1920×1080 | 반원 위에 패치가 늘어서고 카메라가 옆으로 이동 |
| 9:16 (릴스·쇼츠) | 1080×1920 | 패치가 천 위로 이어지고 카메라가 앞으로 전진 |
| 4:5 · 1:1 (인스타) | 1080×1350 · 1080×1080 | 9:16 배치 + 카메라 거리 자동 계산 |

## 특징

- **초보자용 대화형 진행.** 기획표 → 패치 이미지 → 미리보기 영상, 세 번만 확인하면 나머지는 스킬이 알아서 합니다.
- **패치 이미지는 GPT 이미지 우선.** ChatGPT 구독 경로(`gpt-image` 스킬)로 투명 PNG를 만들고, 안 되면 직접 업로드로 넘어갑니다. API 키는 쓰지 않습니다.
- **음악·효과음은 코드로 직접 합성.** 샘플을 쓰지 않아 무료·상업 이용 가능, 출처 표기도 필요 없습니다. 영상 비트에 정확히 맞습니다.
  - `pop`: 120BPM 어쿠스틱 팝(경쾌)
  - `cafe`: 피아노 + 클래식기타(잔잔)
  - 갖고 있는 음악 파일도 쓸 수 있습니다(권리 확인 후).
- **속도 조절 한 줄.** `"pace": "relaxed"`면 카메라·자수·효과음·음악이 모두 1.5배 여유롭게(80BPM) 바뀝니다.
- **한글 제목은 코드가 자수로 얹습니다.** 패치 이미지에 한글을 넣지 않아 글자가 깨지지 않습니다.
- **자동 검수.** `hyperframes check` + 스냅샷 검수표로 잘림·겹침·가독성을 확인한 뒤 렌더합니다.

## 필요한 것

| 필요 | 용도 |
|---|---|
| [Claude Code](https://claude.com/claude-code) | 스킬 실행 |
| Python 3.9+ · `numpy` · `scipy` | 빌드, 음악·효과음 합성 |
| [ffmpeg](https://ffmpeg.org/) (`ffmpeg`, `ffprobe`) | 이미지 확인, 음량 맞춤 |
| Node.js 22+ | [HyperFrames](https://www.npmjs.com/package/hyperframes) CLI로 렌더 (`npx hyperframes@0.9.79`) |
| (선택) `gpt-image` 스킬 + Codex CLI(ChatGPT 로그인) | 패치 이미지 자동 생성. 없으면 ChatGPT 웹에서 만들어 넣으면 됩니다 |
| (선택) `embroidery-patch-style`, `hyperframes` 스킬 | 있으면 더 자세한 규칙을 참고합니다 |

## 설치

스킬 폴더에 그대로 복제하면 됩니다.

```powershell
git clone https://github.com/rasin21/stitch-story-reel "$env:USERPROFILE\.claude\skills\stitch-story-reel"
python -m pip install --user numpy scipy
```

macOS · Linux:

```bash
git clone https://github.com/rasin21/stitch-story-reel ~/.claude/skills/stitch-story-reel
python3 -m pip install --user numpy scipy
```

> `samples/` 폴더(약 17 MB)는 README용이라 지워도 스킬 동작에는 영향이 없습니다.

## 사용법

Claude Code에서 이렇게 말하면 됩니다.

```
이 주제로 자수 패치 영상 만들어줘: 우리 동네 빵집 소개
```
```
/stitch-story-reel 내 유튜브 채널 프로필, 9:16으로
```

진행 순서:

1. **접수** — 주제, 항목, 비율, 엔드카드 문구, 분위기(경쾌/여유)를 정합니다. 항목은 스킬이 먼저 제안합니다.
2. **패치 기획 → ✅ 확인 1** — 항목마다 아이콘·색·패치 모양을 표로 보여 줍니다.
3. **패치 이미지 → ✅ 확인 2** — 첫 패치를 만들어 기준으로 삼고, 나머지를 같은 스타일로 만듭니다.
4. **빌드·검수** — 설정 파일(`story.json`)을 쓰고, 장면·음악·효과음을 조립해 스냅샷으로 확인합니다.
5. **미리보기(30fps) → ✅ 확인 3 → 최종(60fps)** — 고칠 점을 말하면 바로 반영합니다.

### 설정 파일 예시 (`story.json`)

```json
{
  "ratio": "16:9",
  "end_title": "노디 프로필.",
  "end_sub": "한 땀 한 땀.",
  "end_button": "456tv에서 만나요",
  "items": [
    { "image": "assets/patches/01_ulsan.png", "title": "울산", "label": "노디의 활동 무대", "tag": "ULSAN · KOREA", "en": "ULSAN" }
  ],
  "music": { "mode": "synth", "style": "pop" },
  "pace": "normal"
}
```

| 설정 | 값 |
|---|---|
| `ratio` | `16:9` · `9:16` · `4:5` · `1:1` |
| `pace` | `normal`(2초/항목, 120BPM) · `relaxed`(3초, 80BPM) · `slow`(3.5초) · 1.0~2.0 숫자 |
| `music` | `{"mode":"synth","style":"pop"\|"cafe"}` 또는 `{"mode":"file","path":"...","license":"..."}` |
| 글자 수 | 제목 8자 · 라벨 16자 · 태그 16자(영문 대문자) · 엔드카드 제목 8자 · 버튼 12자 이하 권장 |

직접 빌드하려면:

```powershell
$env:PYTHONIOENCODING='utf-8'
python "$env:USERPROFILE\.claude\skills\stitch-story-reel\scripts\build_project.py" --config story.json --out video-16x9
cd video-16x9
npx --yes hyperframes@0.9.79 render --fps 30 -o renders/preview_30fps.mp4
```

## 폴더 구조

```
SKILL.md                 스킬 본문(작업 흐름·확인 지점·검수표)
references/              패치 이미지, 오디오, 설정 파일, 레이아웃 조정, 문제 해결, 제작 사례
scripts/                 build_project.py · make_bgm.py(pop) · make_bgm_cafe.py(cafe) · make_sfx.py
templates/               stage-ring.html(16:9) · stage-scroll.html(세로·정사각) · embroidery.mjs · 폰트
samples/                 README용 샘플 영상·미리보기
```

## 라이선스

- 스킬 코드·문서: [MIT](LICENSE)
- 폰트(Pretendard, Noto Serif KR, 나눔손글씨 펜): SIL Open Font License 1.1 — [templates/fonts/LICENSES.md](templates/fonts/LICENSES.md)
- 합성 음악·효과음: 스크립트가 매번 새로 만드는 결과물이라 자유롭게 쓸 수 있습니다.
- `samples/`의 영상·이미지는 노디(456tv) 캐릭터와 브랜드 자산이 들어 있어 시연 목적으로만 공개합니다.
