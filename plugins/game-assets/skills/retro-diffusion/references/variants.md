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

1. Plan the filenames `<name>_a.png`, `<name>_b.png`, `<name>_c.png` in the asset folder.
   Never overwrite: if any exists, ask for another name, or in a non-interactive run add a
   number (`<name>-2_a.png`).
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

Build a comparison sheet at no cost, outside the asset folder (scratchpad or a temp
directory). The originals stay at their native size.

```sh
python3 -I <this skill's base directory>/scripts/compare_sheet.py <sheet.png> \
  <name>_a.png "A: base" <name>_b.png "B: sword raised" <name>_c.png "C: red cape"
```

It scales each image 4× with nearest-neighbour on a neutral grey background and labels each
tile. Exit code 3 means Pillow isn't installed. Then, as in clients without a shell, show
the images on their own, each with its label.

Send one message with the sheet (or the images), the details all variants share, how each one
differs, and the total cost.

## 4. Ask one question

One `AskUserQuestion` call (or one short message) with three options:

- **Pick A / B / C:** that variant becomes the base for follow-ups such as directions or
  animation.
- **Combine:** the user says which parts to take from which variant. Run one `image_edit`
  (0.12 USD, a single call under the threshold) on the chosen base at **native size**, never on
  the enlarged sheet (`image_edit` takes at most 256 px). It goes over REST, per the image
  rule. Describe the part to bring in and what must stay the same, e.g. "add the raised
  sword from the other version; keep the exact pose, colours and shading". Save it as
  `<name>_combined.png` (numbered if it exists) with its companion JSON. A, B and C stay
  unchanged.
- **Another round:** new tweaks starting from the user's favourite as the base prompt, on the
  same seed. The same cost rules apply to the new set.

In a non-interactive run, skip the question and report all variants with their labels and
companion files.
