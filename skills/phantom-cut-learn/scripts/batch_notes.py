"""Step 3 - pass 1: every 60 s segment (frames + cuts + audio numbers) is described by the AI.
Uses the provider's batch API (half price) where there is one; see providers.py.

python batch_notes.py <style> estimate   count requests and estimate cost, sends nothing
python batch_notes.py <style> submit     submit (refuses if it would pass budget_cap_usd)
python batch_notes.py <style> collect    wait for results, save style/notes/<id>__sNNN.md, record real spend
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from providers import ask, batch_submit, batch_poll, write_packet, provider, BATCH_PROVIDERS

MAX_IMG = 100
IMG_TOKENS = 1024 * 576 / 750      # rough tokens per 1024-wide frame
SHEET_TOKENS = 260                 # the same on a contact sheet (provider "assistant", see providers.py)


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
            per = SHEET_TOKENS if cfg.get("provider") == "assistant" else IMG_TOKENS
            extra = 6 * IMG_TOKENS if per == SHEET_TOKENS else 0      # full-size frames opened for detail
            reqs.append((cid, content, len(fr) * per + extra + 3000))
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
    batch = cfg.get("provider") in BATCH_PROVIDERS
    if cfg.get("provider") == "assistant":
        print(f"{len(reqs)} segments. Provider 'assistant': no API cost; your AI assistant reads about "
              f"{tin/1e6:.2f}M tokens of contact sheets from its own plan's usage (rough estimate; the conversation around it comes on top).")
        return 0.0
    usd = price(cfg, tin, tout, batch=batch) if prices_set(cfg) else 0.0
    print(f"{len(reqs)} requests, ~{tin/1e6:.2f}M input tokens, estimated ${usd:.2f}{' (batch price)' if batch else ''} "
          f"(already spent ${spent(sd):.2f}, cap ${cfg['budget_cap_usd']})")
    return usd


def submit(sd, cfg):
    p = provider(cfg)
    reqs = all_requests(sd, cfg)
    if not reqs:
        print("nothing to send"); return
    system = fill(prompt("segment_notes"), cfg)
    if p == "assistant":
        pd = path(sd, "work", "packets")
        for cid, content, _ in reqs:
            write_packet(pd, cid, system, content, path(sd, "notes", cid + ".md"))
        print(f"wrote {len(reqs)} request packets to {pd}. The AI assistant now answers each one "
              "(ideally one sub-agent per video) and saves the answer where the packet says.")
        return
    if not prices_set(cfg):
        raise SystemExit("set prices first")
    check_budget(sd, cfg, estimate(sd, cfg, reqs))
    if p in BATCH_PROVIDERS:
        ids = batch_submit(cfg, [(cid, system, content) for cid, content, _ in reqs], 8000, path(sd, "work"))
        bp = path(sd, "work", "batches.json")
        old = json.load(open(bp)) if os.path.exists(bp) else []
        json.dump(old + ids, open(bp, "w"))
        print(f"submitted {len(ids)} batch(es); run collect later")
        return
    # no batch for this provider: one call at a time, normal price, recorded as it goes
    for cid, content, _ in reqs:
        check_budget(sd, cfg)
        text, tin, tout = ask(cfg, system, content, 8000)
        open(path(sd, "notes", cid + ".md"), "w", encoding="utf-8").write(text)
        usd = record(sd, cfg, "segment " + cid, tin, tout)
        print(f"{cid}: ${usd:.3f}, total ${spent(sd):.2f}", flush=True)


def collect(sd, cfg):
    p = provider(cfg)
    if p not in BATCH_PROVIDERS:
        print("nothing to collect: notes are written directly for this provider"); return
    ids = json.load(open(path(sd, "work", "batches.json")))
    done_p = path(sd, "work", "batches_done.json")
    done = set(json.load(open(done_p))) if os.path.exists(done_p) else set()
    while True:
        pending = 0
        for bid in ids:
            if bid in done:
                continue
            res = batch_poll(cfg, bid)
            if res is None:
                pending += 1; continue
            tin = tout = 0
            for cid, text, i, o in res:
                if text is None:
                    print("FAILED", cid); continue
                open(path(sd, "notes", cid + ".md"), "w", encoding="utf-8").write(text)
                tin += i; tout += o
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
