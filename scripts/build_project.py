"""Build a ready-to-render HyperFrames project for a stitch-story reel from one story.json.

    python build_project.py --config story.json --out "C:/motion graphic/<project>/video-9x16"

story.json (UTF-8):
{
  "ratio": "9:16",                      # 16:9 | 9:16 | 4:5 | 1:1
  "end_title": "노디 프로필.",            # end card, embroidered (<= 8 characters reads best)
  "end_sub": "한 땀 한 땀.",              # end card, handwritten red line
  "end_button": "456tv에서 만나요",        # end card, fabric button (<= 12 characters)
  "items": [                            # 3 to 8 items, one 2-second beat each
    {"image": "assets/patches/01_ulsan.png", "title": "울산", "label": "노디의 활동 무대",
     "tag": "ULSAN · KOREA", "en": "ULSAN"}
  ],
  "music": {"mode": "synth"}            # or {"mode": "file", "path": "C:/.../song.mp3", "offset": 0.0}
}

What it does: copies fonts, js and patch images; fills the stage template for the ratio
(16:9 -> ring layout, the others -> scroll layout); writes index.html with every sound placed on the beat;
synthesises the sound effects; makes the music (synthesised, or the user's file trimmed, faded and
loudness-matched); normalises loudness to about -15 LUFS. Everything it writes is in --out.
Needs: python 3.9+, numpy, scipy, ffmpeg + ffprobe on PATH.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
TPL = os.path.join(SKILL, "templates")
RATIOS = {"16:9": (1920, 1080, "ring"), "9:16": (1080, 1920, "scroll"), "4:5": (1080, 1350, "scroll"), "1:1": (1080, 1080, "scroll")}
CLI = "hyperframes@0.9.79"


def die(msg):
    print("ERROR:", msg, file=sys.stderr)
    sys.exit(1)


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode != 0:
        die(f"command failed: {' '.join(cmd[:3])} ...\n{r.stderr[-1500:]}")
    return r


def slugify(s, i):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or f"item{i + 1}"


def probe_png(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,pix_fmt", "-of", "json", path])
    st = json.loads(r.stdout)["streams"][0]
    return st["width"], st["height"], st.get("pix_fmt", "")


def loudnorm(src, dst, dur=None, offset=0.0, fade_out=0.0, target=-15.0):
    """Two-pass linear loudness normalisation to `target` LUFS, AAC 192k 48 kHz."""
    pre = []
    if offset:
        pre += ["-ss", f"{offset:.3f}"]
    filt = []
    if dur is not None:
        filt.append(f"atrim=0:{dur:.3f},asetpts=PTS-STARTPTS")
        if fade_out > 0:
            filt.append(f"afade=t=out:st={max(0.0, dur - fade_out):.3f}:d={fade_out:.3f}")
        filt.append(f"apad=whole_dur={dur:.3f}")
    base = ",".join(filt + [f"loudnorm=I={target}:TP=-1.5:LRA=11"])
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *pre, "-i", src, "-af", base + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    if not m:
        die("loudnorm measurement failed:\n" + r.stderr[-1200:])
    j = json.loads(m.group(0))
    second = ",".join(filt + [f"loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
                              f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"])
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *pre, "-i", src, "-af", second, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", dst])


def audio_tag(id_, src, start, dur, vol, track, extra=""):
    return (f'      <audio id="{id_}" class="clip" src="{src}" data-start="{start:.3f}" data-duration="{dur:.3f}"'
            f' data-volume="{vol}" data-track-index="{track}"{extra}></audio>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--force", action="store_true", help="overwrite an existing project folder's generated files")
    a = ap.parse_args()

    cfg = json.load(open(a.config, encoding="utf-8"))
    ratio = cfg.get("ratio", "9:16")
    if ratio not in RATIOS:
        die(f"ratio must be one of {list(RATIOS)}")
    W, H, layout = RATIOS[ratio]
    items = cfg.get("items", [])
    if not 3 <= len(items) <= 8:
        die("use 3 to 8 items (one 2-second beat each)")
    N = len(items)
    pace = cfg.get("pace", "normal")
    P = {"normal": 1.0, "relaxed": 1.5, "slow": 1.75}.get(pace, pace)
    try:
        P = float(P)
    except (TypeError, ValueError):
        die("pace must be 'normal', 'relaxed', 'slow' or a number from 1.0 to 2.0")
    if not 1.0 <= P <= 2.0:
        die("pace must be between 1.0 and 2.0")
    OVER = 2.0 * N * P          # real seconds (scene time x pace)
    DUR = (2.0 * N + 7.0) * P
    T = lambda x: x * P         # logical scene seconds -> real seconds

    out = os.path.abspath(a.out)
    if os.path.exists(os.path.join(out, "index.html")) and not a.force:
        die(f"{out} already holds a project; pass --force to regenerate it")
    for d in ("assets/fonts", "assets/js", "assets/patches", "assets/sfx", "assets/music", "compositions", "renders"):
        os.makedirs(os.path.join(out, d), exist_ok=True)

    # fonts + js
    for f in os.listdir(os.path.join(TPL, "fonts")):
        shutil.copy2(os.path.join(TPL, "fonts", f), os.path.join(out, "assets/fonts", f))
    shutil.copy2(os.path.join(TPL, "js", "embroidery.mjs"), os.path.join(out, "assets/js/embroidery.mjs"))

    # patch images
    js_items = []
    for i, it in enumerate(items):
        for k in ("image", "title", "label", "tag"):
            if not str(it.get(k, "")).strip():
                die(f"item {i + 1} needs '{k}'")
        src = it["image"]
        if not os.path.isabs(src):  # relative paths are relative to story.json
            src = os.path.join(os.path.dirname(os.path.abspath(a.config)), src)
        if not os.path.isfile(src):
            die(f"item {i + 1}: image not found: {src}")
        w, h, pf = probe_png(src)
        if "a" not in pf:
            print(f"WARNING item {i + 1}: {os.path.basename(src)} has no alpha channel ({pf}); the patch will show its background square")
        if not 0.5 <= h / w <= 1.3:
            print(f"WARNING item {i + 1}: aspect {w}x{h} is unusual; patches look best between 4:3 landscape and square")
        name = f"{i + 1:02d}_{slugify(it.get('slug') or it.get('en') or it['tag'], i)}.png"
        shutil.copy2(src, os.path.join(out, "assets/patches", name))
        js_items.append({"img": f"assets/patches/{name}", "title": it["title"], "label": it["label"], "tag": it["tag"], "en": it.get("en", "")})

    # stage composition
    end_title, end_sub, end_btn = cfg.get("end_title", ""), cfg.get("end_sub", ""), cfg.get("end_button", "")
    if not end_title or not end_btn:
        die("end_title and end_button are required (end_sub may be empty)")
    aria = f"{end_title} {end_sub} " + ", ".join(f"{i + 1:02d} {it['title']}" for i, it in enumerate(items)) + f". {end_btn}"
    tpl = open(os.path.join(TPL, f"stage-{layout}.html"), encoding="utf-8").read()
    stage = (tpl.replace("__ITEMS_JSON__", json.dumps(js_items, ensure_ascii=False, indent=6).replace("\n]", "\n    ]"))
             .replace("__END_TITLE__", json.dumps(end_title, ensure_ascii=False))
             .replace("__END_SUB__", json.dumps(end_sub, ensure_ascii=False))
             .replace("__END_BTN__", json.dumps(end_btn, ensure_ascii=False))
             .replace("__ARIA__", html.escape(aria, quote=True))
             .replace("__W__", str(W)).replace("__H__", str(H)).replace("__DUR__", f"{DUR:g}").replace("__PACE__", f"{P:g}"))
    left = re.findall(r"__[A-Z_]+__", stage)
    if left:
        die(f"template placeholders left: {left}")
    open(os.path.join(out, "compositions/stage.html"), "w", encoding="utf-8", newline="\n").write(stage)

    # sound effects
    print("synthesising sound effects ...")
    run([sys.executable, os.path.join(HERE, "make_sfx.py"), "--out-dir", os.path.join(out, "assets/sfx")])

    # music
    music = cfg.get("music", {"mode": "synth"})
    tmp = tempfile.mkdtemp(prefix="ssr_")
    bgm = os.path.join(out, "assets/music/bgm.m4a")
    if music.get("mode") == "file":
        src = music.get("path", "")
        if not os.path.isfile(src):
            die(f"music file not found: {src}")
        safe = os.path.join(tmp, "user_music" + os.path.splitext(src)[1].lower())  # ascii path: ffmpeg + non-ASCII paths can fail
        shutil.copy2(src, safe)
        print("fitting the user's music to", f"{DUR:g} s ...")
        loudnorm(safe, bgm, dur=DUR, offset=float(music.get("offset", 0.0)), fade_out=1.5)
        music_note = f"user-supplied: {os.path.basename(src)} (licence is the user's responsibility: {music.get('license', 'not stated')})"
    else:
        print("synthesising the music (about a minute) ...")
        raw = os.path.join(tmp, "bgm_raw.wav")
        style = music.get("style", "pop")
        script = {"pop": "make_bgm.py", "cafe": "make_bgm_cafe.py"}.get(style)
        if not script:
            die("music.style must be 'pop' or 'cafe'")
        run([sys.executable, os.path.join(HERE, script), "--items", str(N), "--pace", f"{P:g}", "--out", raw])
        loudnorm(raw, bgm, target=-16.0 if style == "cafe" else -15.0)
        music_note = f"original '{style}' cue synthesised by scripts/{script}: no samples, free for commercial use"
    shutil.rmtree(tmp, ignore_errors=True)

    # index.html with every sound on the beat
    tags = [audio_tag("bgm", "assets/music/bgm.m4a", 0, DUR, 0.9, 5)]
    rates = ["1", "1.12", "0.92"]
    for i in range(N):
        st = max(0.0, T(2 * i - 0.12))
        tags.append(audio_tag(f"sfx-stitch-{i + 1}", f"assets/sfx/stitch_burst_{'ab'[i % 2]}.wav", st, 0.6, 0.85, 3))
        tags.append(audio_tag(f"sfx-pop-{i + 1}", "assets/sfx/pop_soft.wav", T(2 * i + 1.10), 0.5 / float(rates[i % 3]) - 0.005, 0.8, 4, f' data-playback-rate="{rates[i % 3]}"'))
        if i % 2 == 1:
            tags.append(audio_tag(f"sfx-snip-{i + 1}", "assets/sfx/scissors_snip.wav", T(2 * i + 1.66), 0.48, 0.5, 6))
    tags.append(audio_tag("sfx-whoosh", "assets/sfx/whoosh_up_soft.wav", OVER + T(0.23), 0.8, 0.8, 3))
    tags.append(audio_tag("sfx-thread", "assets/sfx/thread_pull.wav", OVER + T(0.4), 0.48, 0.7, 7))
    tags.append(audio_tag("sfx-snip-end", "assets/sfx/scissors_snip.wav", OVER + T(4.17), 0.48, 0.85, 4))
    index = f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: #2b241a; }}
      #root {{ position: relative; width: 100%; height: 100%; }}
      #stage {{ position: absolute; inset: 0; z-index: 1; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{DUR:g}" data-width="{W}" data-height="{H}">
      <div id="stage" data-composition-id="stage" data-composition-src="compositions/stage.html"
        data-start="0" data-duration="{DUR:g}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>

      <!-- music: {html.escape(music_note)} -->
      <!-- sfx: synthesised by scripts/make_sfx.py (free for commercial use). stitch on each patch, pop on each label,
           scissors on odd items, whoosh + thread at the overview, a final snip when the button lands -->
{chr(10).join(tags)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      tl.set({{}}, {{}}, {DUR:g});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
    open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="\n").write(index)

    # project files
    name = os.path.basename(out.rstrip("/\\")) or "stitch-story-reel"
    json.dump({"name": name, "private": True, "type": "module",
               "scripts": {"dev": f"npx --yes {CLI} preview", "check": f"npx --yes {CLI} check",
                           "render": f"npx --yes {CLI} render", "publish": f"npx --yes {CLI} publish"}},
              open(os.path.join(out, "package.json"), "w", encoding="utf-8"), indent=2)
    json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
               "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
               "media": {"autoProxy": True}, "authoringSkill": "hyperframes"},
              open(os.path.join(out, "hyperframes.json"), "w", encoding="utf-8"), indent=2)
    json.dump({"id": name, "name": name, "generator": "stitch-story-reel"}, open(os.path.join(out, "meta.json"), "w", encoding="utf-8"), indent=2)
    json.dump(cfg, open(os.path.join(out, "story.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print(json.dumps({"ok": True, "out": out, "ratio": ratio, "size": f"{W}x{H}", "layout": layout, "items": N,
                      "duration": DUR, "music": music_note,
                      "pace": P, "bpm": round(120 / P, 1),
                      "snapshot_at": [round(T(x), 2) for x in (0.3, 1.3, 1.8)] + [round(OVER + T(x), 2) for x in (-0.7, 1.4, 3.6)] + [round(DUR - 0.3, 2)]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
