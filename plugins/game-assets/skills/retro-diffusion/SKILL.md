---
name: retro-diffusion
description: >
  Runs before pixel-art:pixel-art to check Retro Diffusion access, choose a tier, and control
  spending. Use for sprites, tiles and tilesets, game icons and items, sprite animation,
  pixel art generation or repair, "generate art for the game", or requests naming Retro Diffusion or RD.
---

# Retro Diffusion

Use the vendor plugin `pixel-art@retro-diffusion` from the `Retro-Diffusion/retro-diffusion-mcp`
marketplace. Its MCP tools use the prefix `mcp__plugin_pixel-art_retro-diffusion__`. Tool names
below omit that prefix.

## Configuration

Use these defaults unless the user has configured different values.

- **Launcher command** defaults to `claude-rd`.
- **Confirm before spending** on any single call estimated above 0.25 USD, or on any batch or
  animation job regardless of price. One exception: a variant set (below) whose total is at or
  below that threshold is pre-authorised; above it, confirm once for the whole set.
- **Variant count** for a brief left to Claude defaults to 3.
- **Asset output folder** defaults to the project's existing art or asset directory. Ask where
  to save if there is none. New outputs go into its `wip/` subfolder until the user accepts them.

## Route the request

Use Retro Diffusion for pixel-art game assets and pixel-grid repair. Use another workflow for
logos, brand art, app-store icons, diagrams, screenshots, or non-pixel illustration.

## Check access first

Claude Code fills in the MCP server's `Authorization: Bearer ${RD_API_KEY}` header at startup.
Tools can still appear in a session without a key, but calls return `401 invalid_token`.

1. In Claude Code with a shell, run exactly this check. If it reports `RD_API_KEY=unset`, stop.

   ```sh
   if [ -n "${RD_API_KEY:-}" ]; then echo RD_API_KEY=set; else echo RD_API_KEY=unset; fi
   ```

2. Then, and in clients without a shell as the only check, call `get_balance` once. It is
   free, and it catches a key that is set but invalid. Stop on a 401. On success, keep
   the balance for the cost check. If the tool is unavailable or fails for another reason,
   report the actual blocker before proceeding.

On a missing key or 401, stop before looking up styles, writing prompts, or estimating costs.
Send one short message: “This session has no usable Retro Diffusion key. Relaunch with
`claude-rd`.” Substitute the configured launcher when it differs.

Never call `authenticate`. Never suggest putting the key in a shell profile or pasting it.
Never print, echo, or log the key value or pass it in a tool argument, prompt, file, or command line.

## Clarify the brief

Before writing the prompt for a new image, check whether the user said what it should look
like. Colours, gear, pose and mood are design decisions for the user's game, and a wrong guess
costs a paid regeneration.

1. **Decide whether the request is clear.** It is clear when the user named a style or
   reference, or described the subject's main visual traits (colours, outfit or gear, pose).
   A subject plus a size or perspective is *not* clear. When it is clear, skip to the next
   section without asking.
2. **Otherwise ask one question with three options**, in one `AskUserQuestion` call (or one
   short message where that tool isn't available). Don't ask one question per detail, and
   don't follow up with a second question.
   - **"I'll share a reference or example"**: existing art from the game, a reference image,
     a palette, or an earlier asset or seed. A reference image becomes `reference_images`
     (RD Lite takes one; RD Core takes up to nine), a palette becomes `input_palette`, and an
     earlier asset becomes the seed, or the `input_image` for img2img on RD Core.
   - **"I'll describe the details"**: the user sets colours, gear, pose and facing, or mood.
   - **"Leave it to you"**: Claude chooses the details.
3. **In a non-interactive or scheduled run**, with no one to answer, take "Leave it to you"
   without asking.
4. **When the details were left to Claude**, list every detail Claude added (colours, gear,
   pose, facing, background) with the result, so the user can correct them without asking.
5. **For a still image left to Claude, make a variant set** instead of a single image: a base
   prompt plus small labelled tweaks, all on one seed, shown side by side so the user can pick
   or combine. Read `references/variants.md` before writing the prompts. A brief with a style,
   reference, palette or user-given details gets one targeted generation instead, and so do
   animations, tilesets and edits.

## Pick a style or edit tool

After preflight, use the MCP server instructions and `pixel-art:pixel-art` for tool parameters,
style limits, polling, and result recovery. Follow the preflight, clarify, tier, and cost rules
here when vendor guidance differs. In particular, the vendor advice to describe the subject
"richly and concretely" applies only after the brief is clarified: don't invent details
the user would want to choose.

| Tier | When to use it |
| --- | --- |
| RD Lite (`rd_lite__*`) | Default for still sprites, icons, items, and drafts. 0.05 USD per image, about 6 seconds, 12–512 px, one reference, up to four outputs. |
| RD Core (`rd_core__*`) | Busy scenes, two to nine references, `inventory_items` grids, img2img via `input_image`, or when Lite quality falls short. 0.10 USD per image. |
| RD Pro (`rd_pro__*`) | Only when the user asks for top quality or needs seamless tiling at generation time via `tile_x` or `tile_y`. 0.18 USD per image. |

- Use RD Fast, RD Plus, or regular animation styles only when the user names them.
- Use `rd_tile__*` for tilesets and `rd_advanced_animation__*` to animate an existing sprite.
  The `rd_advanced_animation__rotate` style produces eight directions. If an animation job
  fails with a 503 provider error, read "Animation provider failures" in
  `references/rest-and-edit-notes.md` and stop; don't resubmit.
- Core and Lite style suffixes include `default`, `painterly`, `simple`, `fantasy`, `horror`,
  `scifi`, `isometric`, `topdown`, `platformer`, `dungeon_map`, `spritesheet`,
  `hexagonal_tiles`, `fps_weapon`, `typography`, and `ui_panel`; Core also has
  `inventory_items`. Always confirm style availability and limits with
  `list_available_styles` or `get_style_usage`.
- Use `run_edit_tool` for edits to existing images. Use `image_edit` to add or remove content,
  `inpainting` for a region, `outpainting` to extend the image, and `seam_tiling` to fix seams.
  Each costs 0.12 USD. `background_remover` and `color_style_transfer` cost 0.01 USD each.
  `color_reducer`, `palette_converter`, `pixel_correction`, `k_centroid_downscale`, and `rotate`
  cost 0.001 USD each.
- Use `fix_pixel_art` to recover the native pixel grid. The standard engine costs 0.002 USD and
  the neural engine costs 0.005 USD.

Describe only the subject in prompts. Leave out rendering labels such as “pixel art” and
“8-bit”. Leave `bypass_prompt_expansion` unset unless the user asks for it.

## Check cost, then run

1. Resolve the output folder and check any planned filenames in its `wip/` subfolder before
   spending. Ask before overwriting an existing file.
2. Before each paid call, use the free `estimate_inference_cost` for generation or
   `estimate_edit_tool_cost` for edits. For `fix_pixel_art`, use the engine price above if the
   edit estimator does not support that tool. Compare the price with the balance from preflight,
   accounting for charges already incurred in this workflow. Stop if funds are insufficient.
   State the price before submitting the call. Wait for an explicit yes if the configured
   confirmation rule applies.
3. **A call that carries an image goes over REST, not MCP**, whenever there is a shell:
   `input_image`, `reference_images`, and edit tools such as `image_edit`,
   `background_remover`, `rotate` or `inpainting`. The MCP tools inline the image as base64
   in the conversation. Run `python3 -I <this skill's base directory>/scripts/rd_rest.py`.
   It reads the image files from disk and sends the key only as a header. Read
   `references/rest-and-edit-notes.md` first, for the endpoints, the response shapes and
   how the edit tools behave. Estimates and prompt-only calls stay on MCP.
4. Otherwise, use `create_inference` for a single still. Use `start_inference_job` for batches
   and animations, then poll `get_inference_job` every 2–5 seconds until the job finishes.
   A variant set is the exception: one `create_inference` call per variant, never `num_images`.
5. Never resubmit a paid job after a lost response. If you have the `request_id`,
   use `get_inference_result` to recover results or refresh expired URLs. If the job submission
   response is lost before you get a `task_id`, use `list_inference_jobs` to find the job and
   resume polling. If you cannot identify the original job or recover its result, report that.
6. Save every new output in `<asset folder>/wip/`: single generations, variants, comparison
   sheets, combines, and follow-ups such as directions or animations. The folder marks them as
   work in progress and examples, not final assets. Keep the style, prompt, and seed next to
   each generated asset in a companion file. Record the values used or returned by the server.
7. **Move an asset out of `wip/` only when the user accepts it**: they pick a variant, or say
   to keep a result. Move the image and its companion file up into the asset folder, under the
   name without a variant letter (`<name>.png`), and ask before overwriting. End each result
   message by saying where it is and that it stays in `wip/` until accepted. Non-interactive
   runs never move anything; report what is in `wip/`.
