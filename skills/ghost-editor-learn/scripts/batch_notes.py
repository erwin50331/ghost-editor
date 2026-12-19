"""Step 3 - pass 1: every 60 s segment (frames + cuts + audio numbers) is described by the model, via the Batch API (half price).

python batch_notes.py <style> estimate   count requests and estimate cost, sends nothing
python batch_notes.py <style> submit     submit (refuses if it would pass budget_cap_usd)
python batch_notes.py <style> collect    wait for results, save style/notes/<id>__sNNN.md, record real spend
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

MAX_IMG = 100
IMG_TOKENS = 1024 * 576 / 750      # rough tokens per 1024-wide frame
BATCH_BYTES = 180 * 1024 * 1024


def build_requests(sd, cfg, v):
    frames = json.load(open(os.path.join(v["work"], "frames.json")))
    stats = json.load(open(os.path.join(v["work"], "stats.json"), encoding="utf-8"))
    rows = audio_rows(v["work"])
    seg, dur, cuts = cfg["segment_seconds"], stats["duration_s"], stats["cuts"]
    n = int(dur // seg) + (1 if dur % seg > 5 else 0)
    reqs = []
    for i in range(n):
        a, b = i * seg, min(dur, (i + 1) * seg)
        fr = [f for f in frames if a <= f["t"] < b]
        if len(fr) > MAX_IMG:   # keep cut frames, thin out regular frames
            cut_fr = [f for f in fr if f["kind"] != "reg"]
            reg = [f for f in fr if f["kind"] == "reg"]
            keep = max(0, MAX_IMG - len(cut_fr))
            reg = reg[::max(1, -(-len(reg) // max(1, keep)))][:keep]
            fr = sorted(cut_fr + reg, key=lambda f: f["t"])[:MAX_IMG]
        seg_cuts = [c for c in cuts if a <= c < b]
        aud = "t,dB,low,mid,high,perc\n" + "\n".join(
            f"{int(r['t'])},{r['rms_db']:.0f},{r['low']:.2f},{r['mid']:.2f},{r['high']:.2f},{r['perc_ratio']:.2f}"
            for r in rows if a <= r["t"] < b)
        head = (f"Video: {v['title']}\nSegment {i+1}/{n}: {a:.0f}s-{b:.0f}s of {dur:.0f}s total.\n"
                f"Detected cuts in segment ({len(seg_cuts)}): {', '.join(f'{c:.2f}' for c in seg_cuts) or 'none'}\n"
                f"Whole-video BPM estimate {stats['global_bpm']:.0f}; cuts-on-beat fraction {stats['cuts_on_beat_fraction']}.\n"
                f"Per-second audio:\n{aud}\n\nFrames follow, each preceded by its label.")
        content = [{"type": "text", "text": head}]
        for f in fr:
            content.append({"type": "text", "text": f"[{f['t']:.2f}s {f['kind']}]"})
            content.append(image_block(os.path.join(v["work"], "frames", f["file"])))
        cid = f"{v['id'][:40]}__s{i:03d}"
        if not os.path.exists(path(sd, "notes", cid + ".md")):
            reqs.append((cid, content, len(fr) * IMG_TOKENS + 3000))
    return reqs


def all_requests(sd, cfg):
    reqs = []
    for v in videos(sd):
        if os.path.exists(os.path.join(v["work"], "frames.json")):
            reqs += build_requests(sd, cfg, v)
        else:
            print(f"[{v['id']}] not analyzed yet - run analyze.py first")
    return reqs


def estimate(sd, cfg, reqs):
    tin = sum(r[2] for r in reqs); tout = len(reqs) * 1500
    usd = price(cfg, tin, tout, batch=True)
    print(f"{len(reqs)} requests, ~{tin/1e6:.2f}M input tokens, estimated ${usd:.2f} "
          f"(already spent ${spent(sd):.2f}, cap ${cfg['budget_cap_usd']})")
    return usd


def submit(sd, cfg):
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request
    reqs = all_requests(sd, cfg)
    if not reqs:
        print("nothing to send"); return
    check_budget(sd, cfg, estimate(sd, cfg, reqs))
    c = client(); system = fill(prompt("segment_notes"), cfg)
    ids, chunk, size = [], [], 0

    def flush():
        nonlocal chunk, size
        if chunk:
            b = c.messages.batches.create(requests=chunk)
            ids.append(b.id); print("submitted batch with", len(chunk), "requests")
            chunk, size = [], 0

    for cid, content, _ in reqs:
        sz = sum(len(x.get("source", {}).get("data", "")) for x in content) + 20000
        if size + sz > BATCH_BYTES:
            flush()
        chunk.append(Request(custom_id=cid, params=MessageCreateParamsNonStreaming(
            model=cfg["model"], max_tokens=8000, system=system,
            messages=[{"role": "user", "content": content}])))
        size += sz
    flush()
    p = path(sd, "work", "batches.json")
    old = json.load(open(p)) if os.path.exists(p) else []
    json.dump(old + ids, open(p, "w"))


def collect(sd, cfg):
    c = client()
    ids = json.load(open(path(sd, "work", "batches.json")))
    done_p = path(sd, "work", "batches_done.json")
    done = set(json.load(open(done_p))) if os.path.exists(done_p) else set()
    while True:
        pending = 0
        for bid in ids:
            if bid in done:
                continue
            b = c.messages.batches.retrieve(bid)
            if b.processing_status != "ended":
                pending += 1; print("waiting:", b.request_counts); continue
            tin = tout = 0
            for r in c.messages.batches.results(bid):
                if r.result.type == "succeeded":
                    m = r.result.message
                    open(path(sd, "notes", r.custom_id + ".md"), "w", encoding="utf-8").write(
                        "".join(x.text for x in m.content if x.type == "text"))
                    tin += m.usage.input_tokens + (m.usage.cache_read_input_tokens or 0) + (m.usage.cache_creation_input_tokens or 0)
                    tout += m.usage.output_tokens
                else:
                    print("FAILED", r.custom_id, r.result.type)
            usd = record(sd, cfg, "segment notes batch", tin, tout, batch=True)
            print(f"batch done: ${usd:.2f}")
            done.add(bid); json.dump(sorted(done), open(done_p, "w"))
        if not pending:
            break
        time.sleep(60)
    print(f"total spent ${spent(sd):.2f}")


if __name__ == "__main__":
    sd = style_dir(); cfg = load_config(sd)
    cmd = sys.argv[2] if len(sys.argv) > 2 else "estimate"
    if cmd == "estimate":
        estimate(sd, cfg, all_requests(sd, cfg))
    elif cmd == "submit":
        submit(sd, cfg)
    elif cmd == "collect":
        collect(sd, cfg)
    else:
        raise SystemExit("command must be estimate, submit or collect")
