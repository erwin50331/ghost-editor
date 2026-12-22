"""One small interface to several AI providers, so the toolkit is not tied to one company.

Set in style/phantom.json:
  "provider": "anthropic" | "openai" | "gemini" | "openai_compatible" | "assistant"
  "model":    the provider's model name (must support images for segment notes)
  "base_url": only for openai_compatible (OpenRouter, a local server, ...)

API keys are read only from environment variables, never from files:
  anthropic          ANTHROPIC_API_KEY           pip install anthropic
  openai             OPENAI_API_KEY              pip install openai
  gemini             GEMINI_API_KEY (or GOOGLE_API_KEY)   pip install google-genai
  openai_compatible  PHANTOM_API_KEY             pip install openai
  assistant          no key: the scripts write request packets to style/work/packets/ and the AI assistant
                     running this skill reads them (with the frames) and writes the answers itself.

Content is a list of {"type": "text", "text": ...} and {"type": "image", "path": ..., "media": "image/jpeg"}.
Batch (half price, results within 24 h) is used where the provider offers it: anthropic, openai.
"""
import os, json, base64, time

KEY_ENV = {"anthropic": ["ANTHROPIC_API_KEY"], "openai": ["OPENAI_API_KEY"],
           "gemini": ["GEMINI_API_KEY", "GOOGLE_API_KEY"], "openai_compatible": ["PHANTOM_API_KEY", "GHOST_API_KEY"]}
BATCH_PROVIDERS = ("anthropic", "openai")


def provider(cfg):
    p = (cfg.get("provider") or "").strip()
    if p not in KEY_ENV and p != "assistant":
        raise SystemExit('Set "provider" in phantom.json to anthropic, openai, gemini, openai_compatible or assistant, '
                         'and "model" to a model of that provider that can read images.')
    if p != "assistant" and not cfg.get("model"):
        raise SystemExit('Set "model" in phantom.json to a model name of your provider.')
    return p


def _key(p):
    for k in KEY_ENV[p]:
        if os.environ.get(k):
            return os.environ[k]
    raise SystemExit(f"{' or '.join(KEY_ENV[p])} is not set. Set it as an environment variable; never paste it into a file.")


def _b64(path):
    return base64.standard_b64encode(open(path, "rb").read()).decode()


# ---------- request bodies per provider ----------

def anthropic_params(cfg, system, content, max_tokens):
    parts = []
    for c in content:
        if c["type"] == "text":
            parts.append({"type": "text", "text": c["text"]})
        else:
            parts.append({"type": "image", "source": {"type": "base64", "media_type": c.get("media", "image/jpeg"),
                                                      "data": _b64(c["path"])}})
    return {"model": cfg["model"], "max_tokens": max_tokens, "system": system,
            "messages": [{"role": "user", "content": parts}]}


def openai_body(cfg, system, content, max_tokens):
    parts = []
    for c in content:
        if c["type"] == "text":
            parts.append({"type": "text", "text": c["text"]})
        else:
            parts.append({"type": "image_url", "image_url": {
                "url": f"data:{c.get('media', 'image/jpeg')};base64,{_b64(c['path'])}"}})
    return {"model": cfg["model"], "max_completion_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": parts}]}


def _sdk(module, package):
    import importlib
    try:
        return importlib.import_module(module)
    except ImportError:
        raise SystemExit(f"The {package} package is needed for this provider: pip install {package}")


def _openai_client(cfg, p):
    _sdk("openai", "openai")
    from openai import OpenAI
    if p == "openai_compatible":
        if not cfg.get("base_url"):
            raise SystemExit('Set "base_url" in phantom.json for openai_compatible.')
        return OpenAI(api_key=_key(p), base_url=cfg["base_url"])
    return OpenAI(api_key=_key(p))


# ---------- one call ----------

def ask(cfg, system, content, max_tokens):
    """Returns (text, input_tokens, output_tokens). Not used for provider 'assistant'."""
    p = provider(cfg)
    _key(p) if p != "assistant" else None
    if p == "anthropic":
        anthropic = _sdk("anthropic", "anthropic")
        c = anthropic.Anthropic(api_key=_key(p))
        with c.messages.stream(**anthropic_params(cfg, system, content, max_tokens)) as s:
            m = s.get_final_message()
        return "".join(x.text for x in m.content if x.type == "text"), m.usage.input_tokens, m.usage.output_tokens
    if p in ("openai", "openai_compatible"):
        r = _openai_client(cfg, p).chat.completions.create(**openai_body(cfg, system, content, max_tokens))
        u = r.usage
        return r.choices[0].message.content or "", getattr(u, "prompt_tokens", 0), getattr(u, "completion_tokens", 0)
    if p == "gemini":
        _sdk("google.genai", "google-genai")
        from google import genai
        from google.genai import types
        c = genai.Client(api_key=_key(p))
        parts = [c_["text"] if c_["type"] == "text" else
                 types.Part.from_bytes(data=open(c_["path"], "rb").read(), mime_type=c_.get("media", "image/jpeg"))
                 for c_ in content]
        r = c.models.generate_content(model=cfg["model"], contents=parts, config=types.GenerateContentConfig(
            system_instruction=system, max_output_tokens=max_tokens))
        u = r.usage_metadata
        return r.text or "", u.prompt_token_count or 0, u.candidates_token_count or 0
    raise SystemExit("provider 'assistant' has no API call; use write_packet()")


# ---------- assistant mode ----------

def contact_sheets(frames, packet_dir, name):
    """Put labelled frames on a few sheets: 12 frames are one image to open instead of twelve.

    frames: list of (label, path). Returns a list of (first label, last label, sheet path).
    """
    from PIL import Image, ImageDraw, ImageFont       # comes with matplotlib
    first = Image.open(frames[0][1])
    cols, rows, cw = (4, 3, 480) if first.width >= first.height else (6, 2, 320)
    ch, bar = round(cw * first.height / first.width), 26
    font = ImageFont.load_default(size=18)
    d = os.path.join(packet_dir, "sheets"); os.makedirs(d, exist_ok=True)
    out = []
    for n in range(0, len(frames), cols * rows):
        part = frames[n:n + cols * rows]
        used = -(-len(part) // cols)
        sheet = Image.new("RGB", (cols * cw, used * (ch + bar)), "black")
        draw = ImageDraw.Draw(sheet)
        for i, (label, p) in enumerate(part):
            x, y = i % cols * cw, i // cols * (ch + bar)
            im = Image.open(p).convert("RGB"); im.thumbnail((cw - 4, ch))
            sheet.paste(im, (x + 2, y + bar))
            draw.text((x + 6, y + 3), label, fill="white", font=font)
        sp = os.path.join(d, f"{name}_{n // (cols * rows) + 1:02d}.jpg")
        sheet.save(sp, quality=88)
        out.append((part[0][0], part[-1][0], sp))
    return out


def write_packet(packet_dir, name, system, content, out_path):
    """Write a request the AI assistant answers itself: instructions, inputs, contact sheets, where to save.

    An image that follows a text label becomes one cell of a contact sheet, with that label above it. A single image
    (the timeline chart of a profile) stays as it is.
    """
    os.makedirs(packet_dir, exist_ok=True)
    p = os.path.join(packet_dir, name + ".md")
    lines = [f"# Request: {name}", "", f"Write your answer to: `{out_path}`", "",
             "## Instructions", "", system, "", "## Input", ""]
    frames, folder = [], ""
    single = sum(c["type"] == "image" for c in content) == 1
    for i, c in enumerate(content):
        if single:
            lines += [c["text"] if c["type"] == "text" else f"Open this picture: `{c['path'].replace(os.sep, '/')}`", ""]
        elif c["type"] == "image":
            frames.append((content[i - 1]["text"], c["path"])); folder = os.path.dirname(c["path"])
        elif i + 1 == len(content) or content[i + 1]["type"] == "text":
            lines.append(c["text"])
    if frames:
        lines += ["", "The frames are on contact sheets, in time order from left to right and top to bottom, with the label above each",
                  "frame. Open every sheet: they show rhythm, shot order, framing and cuts.",
                  "The sheets are too small for detail, and details are the style. So before you write, also open single frames at full",
                  "size: one for every different title or subtitle design, one for every different look (color grade, light, filter), and",
                  "any frame you are unsure about. Usually 4 to 8 per segment. Describe fonts, outlines, positions and color only from",
                  f"full-size frames, and name the frames you opened. They are in `{folder.replace(os.sep, '/')}` (list below).", ""]
        lines += [f"{a} to {b}: ![sheet]({sp.replace(os.sep, '/')})" for a, b, sp in contact_sheets(frames, packet_dir, name)]
        lines += ["", "Single frames:"] + [f"{lab} {os.path.basename(fp)}" for lab, fp in frames]
    open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return p


# ---------- batch ----------

def batch_submit(cfg, items, max_tokens, work_dir):
    """items: list of (custom_id, system, content). Returns a list of batch ids (saved by the caller)."""
    p = provider(cfg)
    if p == "anthropic":
        anthropic = _sdk("anthropic", "anthropic")
        c = anthropic.Anthropic(api_key=_key(p))
        ids, chunk, size = [], [], 0
        for cid, system, content in items:
            params = anthropic_params(cfg, system, content, max_tokens)
            sz = len(json.dumps(params))
            if chunk and size + sz > 180 * 1024 * 1024:
                ids.append(c.messages.batches.create(requests=chunk).id); chunk, size = [], 0
            chunk.append({"custom_id": cid, "params": params}); size += sz
        if chunk:
            ids.append(c.messages.batches.create(requests=chunk).id)
        return ids
    if p == "openai":
        c = _openai_client(cfg, p)
        ids, part, n, size = [], [], 0, 0

        def send():
            nonlocal part, size
            fp = os.path.join(work_dir, f"openai_batch_{int(time.time())}_{len(ids)}.jsonl")
            open(fp, "w", encoding="utf-8").write("\n".join(part) + "\n")
            f = c.files.create(file=open(fp, "rb"), purpose="batch")
            ids.append(c.batches.create(input_file_id=f.id, endpoint="/v1/chat/completions",
                                        completion_window="24h").id)
            part, size = [], 0

        for cid, system, content in items:
            line = json.dumps({"custom_id": cid, "method": "POST", "url": "/v1/chat/completions",
                               "body": openai_body(cfg, system, content, max_tokens)})
            if part and (size + len(line) > 180 * 1024 * 1024 or len(part) >= 50000):
                send()
            part.append(line); size += len(line)
        if part:
            send()
        return ids
    raise SystemExit(f"provider {p} has no batch here; run without batch")


def batch_poll(cfg, batch_id):
    """Returns None while running, else a list of (custom_id, text or None, in_tokens, out_tokens)."""
    p = provider(cfg)
    if p == "anthropic":
        anthropic = _sdk("anthropic", "anthropic")
        c = anthropic.Anthropic(api_key=_key(p))
        b = c.messages.batches.retrieve(batch_id)
        if b.processing_status != "ended":
            print("waiting:", b.request_counts); return None
        out = []
        for r in c.messages.batches.results(batch_id):
            if r.result.type == "succeeded":
                m = r.result.message
                tin = m.usage.input_tokens + (m.usage.cache_read_input_tokens or 0) + (m.usage.cache_creation_input_tokens or 0)
                out.append((r.custom_id, "".join(x.text for x in m.content if x.type == "text"), tin, m.usage.output_tokens))
            else:
                out.append((r.custom_id, None, 0, 0))
        return out
    if p == "openai":
        c = _openai_client(cfg, p)
        b = c.batches.retrieve(batch_id)
        if b.status in ("validating", "in_progress", "finalizing"):
            print("waiting:", b.status, b.request_counts); return None
        out = []
        if b.output_file_id:
            for line in c.files.content(b.output_file_id).text.splitlines():
                if not line.strip():
                    continue
                j = json.loads(line)
                body = (j.get("response") or {}).get("body") or {}
                if body.get("choices"):
                    u = body.get("usage", {})
                    out.append((j["custom_id"], body["choices"][0]["message"].get("content") or "",
                                u.get("prompt_tokens", 0), u.get("completion_tokens", 0)))
                else:
                    out.append((j["custom_id"], None, 0, 0))
        if b.status != "completed":
            print("batch ended with status", b.status)
        return out
    raise SystemExit(f"provider {p} has no batch here")
