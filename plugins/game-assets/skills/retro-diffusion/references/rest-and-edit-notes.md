# REST calls and edit-tool behaviour

Read this before any call that carries an image (`input_image`, `reference_images`), and
before planning a chain of edits (clean-up, background removal, rotations).

## Why REST for image inputs

The MCP tools take images as inline base64 tool arguments. A 256 px PNG is about 60 KB of
base64, and it goes into the conversation for every call. In a session with a shell and
`RD_API_KEY` set, send image-bearing calls to the REST API with `scripts/rd_rest.py`, which
reads the files from disk. Keep using the MCP tools for calls without images: `get_balance`,
`list_available_styles`, `get_style_usage`, the `estimate_*` tools, prompt-only
`create_inference`, and job lookups (`list_inference_jobs`, `get_inference_result`).

In clients without a shell, the MCP tools are the only route. Keep input images small.

## Endpoints (all take the header `X-RD-Token`)

| Call | Endpoint | Body |
|---|---|---|
| List edit tools and their params | `GET /v2/edit/tools` | none |
| Edit tool | `POST /v2/edit/tools/<tool_id>` | `{"input_image": <b64>, ...tool params}` |
| Generate | `POST /v2/inferences` | same fields as the MCP `create_inference` arguments |
| Poll an accepted job | `GET /v2/inferences/tasks/<task_id>` | none; free, never re-charges |

Base URL: `https://api.retrodiffusion.ai`. The script handles all of these.

`rd_rest.py tools` lists every edit tool with its `api_fields` (the body fields: for
`image_edit`, `input_image`, `prompt` and an optional `seed`), `balance_cost`, and
`max_input_size` (256 px for `image_edit`). Check them there; don't guess field names.

## Request quirks (observed 2026-12)

- `/v2/inferences` **requires `num_images`**, including with `"check_cost": true`; the MCP
  tools default it to 1, REST answers `422 field required` without it. Use 1 for animations.
  `rd_rest.py infer` fills in 1 when the payload leaves it out.
- `estimate_inference_cost` rejects styles that require `input_image` (for example
  `rd_advanced_animation__rotate`) unless one is passed. The price depends on style and size,
  not on the picture, so pass a blank transparent PNG of the target size as the placeholder.
  That keeps the real sprite's base64 out of the conversation.

## Response shapes (observed 2026-12)

- `image_edit` returns `outputImageUrl`, with no base64.
- `background_remover` and `rotate` return `base64_images`.
- `/v2/inferences` with `reference_images` can return `"status": "accepted"` and a
  `task_id` instead of images. Poll it; the images arrive under `result.base64_images`.
- Shapes may change. The script accepts any of these, and prints the response, without the
  image data, when it finds no images.

## Lost responses

If a POST times out or the connection drops, the job may already be accepted and charged.
Never resubmit straight away. Call `list_inference_jobs` (MCP) to find a generation and poll
it, and compare `get_balance` with the balance before the call. Edit-tool calls have no job ID,
so if the balance shows the charge, ask the user before you run the edit again.

## Animation provider failures (observed 2026-12)

An `rd_advanced_animation__*` job can be accepted and then fail a few seconds later with
`503 provider_quota_exhausted` ("Animation generation is temporarily unavailable"). That
code is not in the API guide; the nearest documented one is `provider_busy`. Both mean the
upstream animation provider has no capacity. The account, the key and the request are fine.
`rd_advanced_animation__rotate` has no fallback provider, so it is hit most often.

- Each failed job is refunded. Confirm with `get_balance` against the balance from
  preflight, and use `list_inference_jobs` to show the failed tasks.
- Stop after the failure. Tell the user it is a provider outage and offer to retry later.
  Never loop, and never change the parameters to "fix" it.
- Don't use `GET /v2/status` to decide whether animations work. It reported animations as
  "ok" throughout an outage in which every job failed.
- For 8 directions of a simple object, the `rotate` edit tool plus local turns and mirrors
  (below) does not depend on the animation provider. It does not redraw a character from
  new angles, so it is no substitute for character views.

## Edit-tool behaviour seen in practice

- **`image_edit`, used to put a subject on a plain background**, removes the scenery and
  shadows, but can also lighten the subject (a dark grip came back light grey). Say what has
  to stay the same in the prompt, e.g. "keep the dark grip and the original shading".
- **`background_remover` on a subject on white** can cut holes in near-white highlights.
  Check for enclosed transparent regions afterwards and fill the small ones from the image as
  it was before removal. Keep real openings, such as a trigger guard.
- **`rd_core__topdown` with a side-view reference image** still gives a side profile, not an
  overhead view. The reference wins over the style's perspective.
- **`rotate`**: positive degrees turn clockwise, and the canvas can shrink (128 → 112 px).
  For 8 directions, call `rotate` only for the ±45° views. Make the 90° turns and mirrored
  views locally, which is exact for pixel art and costs nothing.
