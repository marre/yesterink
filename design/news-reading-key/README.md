# News reading key — design study

Three static 1280 × 720 SVG mockups using the actual published artwork from the [30 December 2026, 15:58 Stockholm edition](https://marre.github.io/yesterink/editions/2026-12-30--20261230T145826360000Z/). The headlines are shortened from that edition, not newly researched news. No production changes.

- [A — editorial side panel](a-side-panel.svg): generous headline typography; the art is preserved without cropping but reduced to 910 × 512.
- [B — newspaper footnote](b-bottom-strip.svg): horizontal reading key; art 960 × 540; four columns.
- [C — gallery margin](c-gallery-margin.svg): 1088 × 612 art, slim right margin for title and QR, four short headlines below. Recommended starting point for the physical panel if the font size is readable.

QR: the permanent edition URL, QR version 5, ECC M, 37×37 data modules plus four white modules per side, 4 pixels/module (180×180). The original QR was software-decoded successfully; final SVG rasterizations and physical panel scanability still need testing. For new editions, generate text and QR deterministically in the Python publisher, not via image generation. Preserve original artwork and old immutable editions. The layouts do not establish production font metrics or a 3–5 headline wrapping policy yet. For five headlines or long words, prefer a wider reading panel or a controlled fallback rather than clipping or excessive font shrinking.
