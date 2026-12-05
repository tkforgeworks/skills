#!/usr/bin/env python3
"""Call the Retro Diffusion REST API with image inputs read from disk.

Use this instead of the MCP tools whenever a call carries an image
(input_image, reference_images): the MCP tools take images as inline base64
arguments, which puts tens of KB per image into the conversation.

The key comes from RD_API_KEY in the environment and is sent only as the
X-RD-Token header. It is never printed, logged or written anywhere.

Usage (run with `python3 -I`):
  rd_rest.py tools                                  # list edit tools and their params (free)
  rd_rest.py edit  <tool_id> <src.png> <out.png> ['{"param": ...}']
  rd_rest.py infer '<payload json>' <out_prefix>
  rd_rest.py poll  <task_id> <out_prefix>           # free; never re-charges

In `infer`, "input_image" and "reference_images" hold file paths; the script
encodes them. Every other field is passed through unchanged (prompt,
prompt_style, width, height, num_images, remove_bg, seed, ...), using the same
names as the MCP create_inference arguments. As in MCP, num_images defaults to 1
when left out (REST itself requires it).

Exit codes: 0 ok, 1 HTTP/API error, 2 usage or missing key, 3 job accepted but
not finished when polling stopped (poll again with the printed task_id).
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.retrodiffusion.ai/v2"
DONE = {"completed", "succeeded", "success", "done"}
FAILED = {"failed", "error", "cancelled", "canceled"}


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def key():
    k = os.environ.get("RD_API_KEY", "")
    if not k:
        die("RD_API_KEY is not set in this session; relaunch with the key launcher.")
    return k


def call(method, path, body=None, timeout=240):
    headers = {"X-RD-Token": key()}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = urllib.request.Request(f"{API}{path}", data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        die(f"HTTP {e.code}: {e.read().decode(errors='replace')[:500]}", 1)
    except (urllib.error.URLError, TimeoutError) as e:
        # The request may have been accepted and charged. Do not resubmit.
        die(f"No response ({e}). Do not resubmit: check list_inference_jobs / get_balance first.", 1)


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def save(resp, prefix, single=None):
    """Write images from any of the response shapes seen so far; return the count."""
    nested = resp.get("result") if isinstance(resp.get("result"), dict) else {}
    imgs = resp.get("base64_images") or nested.get("base64_images") or []
    urls = (resp.get("output_urls") or nested.get("output_urls")
            or [u for u in (resp.get("outputImageUrl"), nested.get("outputImageUrl")) if u])
    n = 0
    for i, data in enumerate(imgs):
        out = single if (single and i == 0) else f"{prefix}-{i}.png"
        with open(out, "wb") as f:
            f.write(base64.b64decode(data.split(",")[-1]))
        n += 1
    if not imgs:
        for i, u in enumerate(urls):
            out = single if (single and i == 0) else f"{prefix}-{i}.png"
            urllib.request.urlretrieve(u, out)
            n += 1
    return n


def summary(resp):
    """Print the response without image payloads."""
    def strip(v):
        if isinstance(v, dict):
            return {k: strip(x) for k, x in v.items() if k != "base64_images"}
        if isinstance(v, str) and len(v) > 300:
            return f"<{len(v)} chars>"
        return v
    print(json.dumps(strip(resp))[:1500])


def poll(task_id, prefix, tries=60, every=4):
    resp = {}
    for _ in range(tries):
        resp = call("GET", f"/inferences/tasks/{task_id}", timeout=60)
        status = str(resp.get("status", "")).lower()
        if status in DONE or status in FAILED:
            break
        time.sleep(every)
    summary(resp)
    status = str(resp.get("status", "")).lower()
    if status in FAILED:
        sys.exit(1)
    n = save(resp, prefix)
    print("saved", n)
    if status not in DONE and n == 0:
        print(f"still running; poll again: task_id={task_id}")
        sys.exit(3)


def main(argv):
    if len(argv) < 2:
        die(__doc__)
    cmd = argv[1]
    if cmd == "tools":
        summary(call("GET", "/edit/tools", timeout=60))
    elif cmd == "edit" and len(argv) in (5, 6):
        tool, src, dst = argv[2], argv[3], argv[4]
        extra = json.loads(argv[5]) if len(argv) == 6 else {}
        resp = call("POST", f"/edit/tools/{tool}", {"input_image": b64(src), **extra})
        summary(resp)
        print("saved", save(resp, dst.rsplit(".png", 1)[0], single=dst))
    elif cmd == "infer" and len(argv) == 4:
        payload, prefix = json.loads(argv[2]), argv[3]
        # REST requires num_images; the MCP tool defaults it to 1, so do the same.
        payload.setdefault("num_images", 1)
        if "input_image" in payload:
            payload["input_image"] = b64(payload["input_image"])
        if "reference_images" in payload:
            payload["reference_images"] = [b64(p) for p in payload["reference_images"]]
        resp = call("POST", "/inferences", payload)
        n = save(resp, prefix)
        if n == 0 and resp.get("task_id"):
            print(f"accepted: task_id={resp['task_id']}")
            poll(resp["task_id"], prefix)
        else:
            summary(resp)
            print("saved", n)
    elif cmd == "poll" and len(argv) == 4:
        poll(argv[2], argv[3])
    else:
        die(__doc__)


if __name__ == "__main__":
    main(sys.argv)
