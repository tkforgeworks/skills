# Variant sets for briefs left to Claude

Read this when a still image's details were left to Claude: the user chose "Leave it to you",
or a non-interactive run took that option. The user should see near-identical takes side by
side and pick or combine, without asking for more than one version.

Not for briefs with a style, reference image, palette or user-given details (one targeted
generation), and not for animations, tilesets or edits (their usual flow).

## 1. Write the prompts

1. Write **one base prompt** from the details Claude chose. These are the details listed for
   the user with the result.
2. Write **variant count − 1 tweaks** of it (two by default). Each changes one or two details:
   how prominent a prop is, a pose or facing nuance, or a single colour accent. Everything
   else stays word-for-word the same.
3. Label each one with a letter and the tweak in a few words: `A: base`,
   `B: sword raised in right paw`, `C: red cape instead of blue`.

## 2. Check cost, then generate

1. Plan the filenames `<name>_a.png`, `<name>_b.png`, `<name>_c.png` and `<name>_compare.png`
   in `<asset folder>/wip/`. Create `wip/` if needed. Never overwrite: if any exists, ask for
   another name, or in a non-interactive run add a number (`<name>-2_a.png`).
2. Estimate one image with `estimate_inference_cost` and multiply by the variant count.
   Compare the **total** with the balance. At or below the confirmation threshold the set is
   pre-authorised: state the total and go. Above it (for example three RD Core images at
   0.10 USD each, 0.30 USD in all), confirm once for the whole set, never once per image.
3. Pick one random seed (an integer up to 2147483647) and record it.
4. Make **one `create_inference` call per variant**, not `num_images`, which gives random takes
   of one prompt. **The prompt tweak is the only thing that varies.** Seed, style, width,
   height, `remove_bg` and every other parameter are identical across the set. If one seed
   still gives unrelated compositions, keep it fixed anyway and tell the user. Don't fall back
   to random seeds or change settings between variants.
5. Save each image with a companion `<name>_<letter>.json`: style, full prompt, tweak label,
   seed, width, height, `remove_bg`, request ID and cost.

## 3. Show the set

Build a comparison sheet at no cost, in `wip/` next to the variants, and open it for the
user. The originals stay at their native size.

```sh
python3 -I <this skill's base directory>/scripts/compare_sheet.py --open wip/<name>_compare.png \
  wip/<name>_a.png "A: base" wip/<name>_b.png "B: sword raised" wip/<name>_c.png "C: red cape"
```

It scales each image 4× with nearest-neighbour on a neutral grey background, labels each tile,
prints the sheet's absolute path, and with `--open` opens it in the default image viewer. If
it reports that no viewer is available, the path is the fallback. Exit code 3 means Pillow
isn't installed. Then, as in clients without a shell, show the images on their own, each with
its label.

**Reading the sheet with Read shows it to Claude only, not to the user.** Use Read just to
check the sheet yourself. Then, before the question, send one message with:

- the sheet's absolute path, and whether it opened in the viewer
- the details all variants share, and each variant's letter and tweak
- the total cost
- a note that everything is in `wip/` until the user picks

## 4. Ask one question

One `AskUserQuestion` call (or one short message) with three options. The question dialog can
hide earlier messages, so the question text repeats the sheet path and each letter's tweak.

- **Pick A / B / C:** the user accepts that variant. Move it and its companion JSON from
  `wip/` up into the asset folder as `<name>.png` and `<name>.json` (ask before overwriting).
  The other variants and the sheet stay in `wip/` as examples. The accepted asset is the base
  for follow-ups such as directions or animation, whose outputs go into `wip/` again.
- **Combine:** the user says which parts to take from which variant. Run one `image_edit`
  (0.12 USD, a single call under the threshold) on the chosen base at **native size**, never on
  the enlarged sheet (`image_edit` takes at most 256 px). It goes over REST, per the image
  rule. Describe the part to bring in and what must stay the same, e.g. "add the raised
  sword from the other version; keep the exact pose, colours and shading". Save it as
  `wip/<name>_combined.png` (numbered if it exists) with its companion JSON. Show it as a
  before/after sheet, `wip/<name>_combined_compare.png`, of the base and the result, built and
  opened with the same command. A, B and C stay unchanged.
  It moves out of `wip/` once the user accepts it.
- **Another round:** new tweaks starting from the user's favourite as the base prompt, on the
  same seed, saved in `wip/` with a round number (`<name>-r2_a.png`). The same cost rules
  apply to the new set.

In a non-interactive run, skip the question, move nothing out of `wip/`, and report all
variants with their labels, the sheet path and the companion files.
