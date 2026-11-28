# 패치 이미지: GPT 우선, 사용자 업로드로 대체

## 파일 규칙
- 위치: `<프로젝트>/assets/patches/NN_slug.png`. NN은 두 자리 순번, slug는 영문 소문자와 하이픈.
- 형식: **실제 알파 채널이 있는 PNG**(투명 배경). 크기는 1024×1024 정도. 패치가 캔버스의 약 80%를 차지하게 한다.
- 비율: 가로형 4:3 ~ 정사각 사이가 가장 좋다(빌더가 0.5~1.3 범위를 벗어나면 경고한다).
- 패치 안 글자: 영문 12자 이내 또는 없음. 한글은 넣지 않는다.

## A. GPT 이미지(기본 경로)
1. `embroidery-patch-style` 스킬로 `prompts/patches.md`와 `prompts/patches.manifest.json`을 만든다. 공통 스타일 블록은 매 프롬프트에 전문을 붙인다.
2. **앵커 먼저.** 01번만 `gpt-image`로 단독 생성한다(`--background transparent`). 결과를 검수표로 확인한다.
3. **나머지는 앵커를 참조해 일괄 생성한다.** manifest의 각 job `references`에 앵커 경로와 style-frames 1~2장을 넣고 `batch`로 실행한다(동시 2개).
   - manifest는 **프로젝트 폴더 안**(`prompts/batch.json`)에 두고 프로젝트 폴더에서 실행한다. 밖에 두면 브리지가 거부한다.
   - `did not write the requested image` 오류가 나면 다시 생성하지 말고 `~/.codex/generated_images/`의 최근 결과를 찾아 복사해 쓴다. 일괄 생성은 어느 파일이 어느 항목인지 눈으로 짝지어야 한다(troubleshooting.md).
   - 이미 만든 다른 프로젝트의 패치(같은 스타일)를 앵커로 그대로 참조해도 된다. 같은 메뉴·주제가 겹치면 기존 패치를 재사용해 생성 수를 줄인다.
4. 각 결과를 검수표로 확인한다. 실패한 항목은 같은 프롬프트에 고치는 문장을 붙여 **1회만** 다시 만든다. 그래도 실패하면 그 항목만 B로 넘긴다.
5. 통과한 이미지는 `assets/patches/`에 규칙대로 저장한다.

금지: OpenAI Images API, `OPENAI_API_KEY`, API 키 로그인, 다른 회사 생성기로 몰래 바꾸기. 사용량 한도에 걸리면 우회하지 말고 B로 안내한다.

## B. 사용자 업로드(대체 경로)
전환 조건은 다음 중 하나다.
- gpt-image를 쓸 수 없다(미설치, ChatGPT 로그인 불가).
- 사용량 한도에 도달했다.
- 같은 항목이 2회 실패했다.
- 사용자가 직접 만들겠다고 한다.

사용자에게 보낼 안내문(그대로 보내도 된다):

> 패치 이미지를 직접 준비해 주세요. 방법은 둘 중 편한 쪽으로 하시면 됩니다.
> 1) ChatGPT에서 `prompts/patches.md`의 프롬프트를 하나씩 붙여 넣어 만들기. 01번 결과를 다음 요청 때마다 다시 첨부하면 스타일이 맞춰집니다.
> 2) 갖고 있는 일러스트·로고를 직접 쓰기(본인에게 권리가 있는 것만).
> 배경이 투명한 PNG면 가장 좋고, 흰 배경이어도 제가 배경을 지워 드릴 수 있습니다.
> 다 되면 파일을 `<프로젝트>/assets/patches/` 폴더에 넣거나, 여기에 경로를 알려 주세요.

받은 파일은 같은 검수표로 확인한다.

## 배경 제거 대안 (흰 배경으로 받았을 때)
- 1순위: gpt-image 편집(`--mode edit --edit-target <파일> --background transparent`, 프롬프트 "remove the background, keep the patch exactly the same").
- 2순위: 사용자의 로컬 도구(예: 설치되어 있다면 rembg). 설치가 필요하면 허락을 받는다.
- 확인: 크림색 오버록 테두리가 같이 지워지지 않았는지 확대해서 본다.

## 검수표
- [ ] `ffprobe -show_entries stream=pix_fmt`의 결과가 `rgba`/`pal8+tRNS`이다(체커보드 무늬를 그린 가짜 투명이 아니다).
- [ ] 정면 위 시점이다(기울지 않았다).
- [ ] 새틴 실결이 보인다(평면 일러스트처럼 보이지 않는다).
- [ ] 테두리(남색 + 크림 오버록 또는 단독 모티프 외곽선)가 있다.
- [ ] 영문 철자가 정확하고, 글자가 없어야 할 곳에 글자가 생기지 않았다.
- [ ] 패치가 캔버스의 약 80%를 차지하고 가운데에 있다.
- [ ] 이웃 패치와 실 굵기·광택·테두리 두께가 맞는다.
- [ ] 실제 브랜드 로고를 그대로 그리지 않았다(은유 아이콘으로 바꾼다).

## G2 승인용 그리드 만들기
리넨색 배경 위에 패치를 4열로 놓아 투명도까지 한눈에 확인한다(Pillow 필요).
```
python -c "from PIL import Image;import glob;fs=sorted(glob.glob('assets/patches/*.png'));W=320;g=Image.new('RGBA',(W*min(4,len(fs)),W*((len(fs)+3)//4)),(203,189,159,255));[g.alpha_composite(Image.open(f).convert('RGBA').resize((W,W)),(W*(i%4),W*(i//4))) for i,f in enumerate(fs)];g.save('prompts/patch-grid.png')"
```
Pillow가 없으면 이미지를 하나씩 Read로 보여 준다.
