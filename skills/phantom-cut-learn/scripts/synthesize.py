"""Steps 5-6 - turn notes and music data into profiles and the style guide (normal price, any provider).

python synthesize.py <style> estimate     rough cost of all remaining calls, sends nothing
python synthesize.py <style> profiles     style/profiles/<id>.md, one call per video
python synthesize.py <style> music        style/music/<id>_music.md, one call per video (needs music/cues.json)
python synthesize.py <style> guide        style/style_guide.md, one call
python synthesize.py <style> study        ONLY for videos the user does not own: style/notes/technique_notes.md
Each step skips files that already exist, so it is safe to re-run after a failure.
"""
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import providers
from providers import provider, write_packet


def ask(sd, cfg, label, system, content, max_tokens=32000, out=None):
    """One call to the chosen provider; with provider 'assistant', writes a request packet instead."""
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    if provider(cfg) == "assistant":
        pk = write_packet(path(sd, "work", "packets"), label.replace(" ", "_"), system, content, out or "(see label)")
        print(f"{label}: request packet {pk}; the AI assistant writes the answer to {out}")
        return None
    check_budget(sd, cfg)
    text, tin, tout = providers.ask(cfg, system, content, max_tokens)
    usd = record(sd, cfg, label, tin, tout)
    print(f"{label}: ${usd:.2f}, total ${spent(sd):.2f}", flush=True)
    return text


def save(out, text):
    if text is not None:
        open(out, "w", encoding="utf-8").write(text)


def stats_line(st):
    s = st["shot_len_s"]
    source = ("cuts read from the project file" if st.get("from_project") else
              "cuts detected from the picture, approximate: some may be missed or wrong")
    return (f"{source}; duration {st['duration_s']/60:.1f} min, {st['n_shots']} shots, shot length mean {s['mean']:.1f}s "
            f"median {s['median']:.1f}s p10 {s['p10']:.1f}s p90 {s['p90']:.1f}s max {s['max']:.0f}s; "
            f"cuts per minute {st['cuts_per_minute']}; BPM {st['global_bpm']:.0f}; "
            f"cuts on beat {st['cuts_on_beat_fraction']} vs random {st['cuts_on_beat_random_baseline']}")


def notes_of(sd, vid):
    segs = sorted(glob.glob(path(sd, "notes", vid[:40] + "__s*.md")))
    return "\n\n".join(f"### Segment {os.path.basename(p)[-6:-3]}\n" + open(p, encoding="utf-8").read() for p in segs)


def stats_of(sd, v):
    """The measured numbers of a video, with the project file's own cuts instead of the detected ones when there are any."""
    st = json.load(open(os.path.join(v["work"], "stats.json"), encoding="utf-8"))
    cuts = read_cues(sd).get(v["id"], {}).get("project_cuts")
    if cuts:
        st.update(rhythm(cuts, st["duration_s"], st.get("beats", [])), from_project=True)
    return st


def read_cues(sd):
    p = path(sd, "music", "cues.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def need(cfg, files, before):
    """Stop with a clear message when earlier answers are not there yet."""
    missing = [f for f in files if not os.path.exists(f)]
    if missing:
        how = ("Answer the request packets in work/packets/ first (each one names the file to write)"
               if cfg.get("provider") == "assistant" else "Run the earlier commands first")
        raise SystemExit(f"Not ready for '{before}' yet. {how}, then run this again. Missing:\n  " + "\n  ".join(missing))


def profiles(sd, cfg):
    sysmsg = fill(prompt("video_profile"), cfg)
    for v in videos(sd):
        out = path(sd, "profiles", v["id"] + ".md")
        if os.path.exists(out):
            continue
        if not notes_of(sd, v["id"]):
            print(f"profile {v['id']}: no segment notes yet, do step 3 first"); continue
        content = [{"type": "text", "text": f"Video: {v['title']}\nStats: {stats_line(stats_of(sd, v))}\n\nTimeline chart:"},
                   image_block(os.path.join(v["work"], "timeline.png"), "image/png"),
                   {"type": "text", "text": "Segment observations:\n\n" + notes_of(sd, v["id"])}]
        save(out, ask(sd, cfg, "profile " + v["id"], sysmsg, content, out=out))


def music(sd, cfg):
    if not os.path.exists(path(sd, "music", "cues.json")):
        raise SystemExit("music/cues.json is missing: run music_cues.py first (step 4). Without a timeline export, skip this command.")
    cues = read_cues(sd)
    songs = json.load(open(path(sd, "music", "songs.json"), encoding="utf-8"))
    sysmsg = fill(prompt("music_profile"), cfg)
    titles = {v["id"]: v for v in videos(sd)}
    need(cfg, [path(sd, "profiles", vid + ".md") for vid, d in cues.items() if vid in titles and d["music_cues"]
              and not os.path.exists(path(sd, "music", vid + "_music.md"))], "music")
    for vid, d in cues.items():
        out = path(sd, "music", vid + "_music.md")
        if os.path.exists(out) or vid not in titles:
            continue
        if not d["music_cues"]:
            print(f"music {vid}: no music cues in the project data, skipped"); continue
        st = stats_of(sd, titles[vid]); cuts = st["cuts"]
        near = lambda t: round(min(abs(t - x) for x in cuts), 2) if cuts else None
        for q in d["music_cues"]:
            q["nearest_cut_to_start_s"] = near(q["video_start"]); q["nearest_cut_to_end_s"] = near(q["video_end"])
        used = {q["file"] for q in d["music_cues"]}
        info = {k: v for k, v in songs.items() if k in used}
        prof = open(path(sd, "profiles", vid + ".md"), encoding="utf-8").read()
        txt = (f"Video: {titles[vid]['title']} ({st['duration_s']:.0f}s)\n\nMUSIC CUES:\n{json.dumps(d['music_cues'], ensure_ascii=False)}"
               f"\n\nORIGINAL SONG ANALYSIS:\n{json.dumps(info, ensure_ascii=False)}\n\nVIDEO EDITING PROFILE:\n{prof}")
        save(out, ask(sd, cfg, "music " + vid, sysmsg, txt, out=out))


def guide(sd, cfg):
    out = path(sd, "style_guide.md")
    if os.path.exists(out):
        print("style_guide.md exists; delete or rename it to regenerate"); return
    cues = read_cues(sd)
    vids = [v["id"] for v in videos(sd)]
    need(cfg, [path(sd, "profiles", v + ".md") for v in vids] +
         [path(sd, "music", v + "_music.md") for v in vids if cues.get(v, {}).get("music_cues")], "guide")
    parts = []
    for v in videos(sd):
        part = f"# {v['title']}\nStats: {stats_line(stats_of(sd, v))}\n\n## Picture profile\n" + \
               open(path(sd, "profiles", v["id"] + ".md"), encoding="utf-8").read()
        mp = path(sd, "music", v["id"] + "_music.md")
        d = cues.get(v["id"], {})
        sfx = "\n".join(f"  {x['t']:.1f}s [{x['track']}] {x['name']}" for x in d.get("sfx_candidates", []))
        if os.path.exists(mp):
            sheet = "\n".join(f"  {q['video_start']:.0f}-{q['video_end']:.0f}s {q['artist']} - {q['title']} "
                              f"(song {q['song_in']:.0f}-{q['song_out']:.0f}/{q['song_duration'] or '?'}s, fade "
                              f"{q['fade_in']:.1f}/{q['fade_out']:.1f}, gap {q['gap_or_overlap_from_prev_s']}, "
                              f"note: {q['editor_note_in_filename']})" for q in d.get("music_cues", []))
            part += f"\n\n## Music cue sheet\n{sheet}\n\n## Music analysis\n" + open(mp, encoding="utf-8").read()
        else:
            part += "\n\n(No project-file music data for this video: music chapter must be marked [inferred].)"
        if sfx:
            part += f"\n\n## Sound-effect events ({len(d['sfx_candidates'])})\n{sfx}"
        parts.append(part)
    save(out, ask(sd, cfg, "style guide", fill(prompt("style_guide"), cfg), [{"type": "text", "text": "\n\n".join(parts)}], 48000, out=out))


def study(sd, cfg):
    out = path(sd, "notes", "technique_notes.md")
    txt = "\n\n".join(f"# {v['title']}\nStats: {stats_line(stats_of(sd, v))}\n\n" + notes_of(sd, v["id"]) for v in videos(sd))
    save(out, ask(sd, cfg, "technique notes", fill(prompt("technique_notes"), cfg), txt, 8000, out=out))


def estimate(sd, cfg):
    tin = tout = 0
    for v in videos(sd):
        if not os.path.exists(path(sd, "profiles", v["id"] + ".md")):
            tin += len(notes_of(sd, v["id"])) / 3.5 + 2000; tout += 2500
        if not os.path.exists(path(sd, "music", v["id"] + "_music.md")):
            tin += 30000; tout += 2000
    tin += 60000; tout += 12000   # final guide
    if cfg.get("provider") == "assistant":
        print(f"~{tin/1e6:.2f}M input tokens; provider 'assistant' uses your AI plan, no API cost"); return
    usd = price(cfg, tin, tout) if prices_set(cfg) else 0.0
    print(f"~{tin/1e6:.2f}M input, ~{tout/1e3:.0f}k output tokens, about ${usd:.2f} "
          f"(spent so far ${spent(sd):.2f}, cap ${cfg['budget_cap_usd']})")


if __name__ == "__main__":
    sd = style_dir(); cfg = load_config(sd)
    cmd = sys.argv[2] if len(sys.argv) > 2 else "estimate"
    {"estimate": estimate, "profiles": profiles, "music": music, "guide": guide, "study": study}[cmd](sd, cfg)
