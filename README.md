# Pre-1940s New England Duplex Conversion Floor Plans

Before-and-after 1st and 2nd story architectural floor-plan figures illustrating a low-cost **light subdivision** of a typical pre-1940s Franklin County front-gable / side-hall Folk Victorian single-family home into a 1st-floor 1-bedroom age-in-place living area and a 2nd-floor 2-bedroom walk-up living area.

Designed to match the visual language of Fig 3 (*Plans from VHC Bedroom Addition*) in the project brief, with light architectural cues (stair treads, door swings, minimal plumbing/kitchenette outlines, and lighter fill for new 2×4 walls) and room labels without dimensions.

## Figures

### 1st Floor — Before & After (Age-in-Place 1 BR)

![1st Floor Before and After](figures/first-floor-before-after.png)

- [PNG (300 DPI, 6.5" wide)](figures/first-floor-before-after.png)
- [SVG (editable vector)](figures/first-floor-before-after.svg)
- [PDF (single-page vector)](figures/first-floor-before-after.pdf)

### 2nd Floor — Before & After (Walk-Up 2 BR)

![2nd Floor Before and After](figures/second-floor-before-after.png)

- [PNG (300 DPI, 6.5" wide)](figures/second-floor-before-after.png)
- [SVG (editable vector)](figures/second-floor-before-after.svg)
- [PDF (single-page vector)](figures/second-floor-before-after.pdf)

## Repository Contents

| File | Description |
| --- | --- |
| [`figures/first-floor-before-after.{png,svg,pdf}`](figures/) | Paired 1st-floor Before/After figure (300 DPI PNG, editable SVG, vector PDF) |
| [`figures/second-floor-before-after.{png,svg,pdf}`](figures/) | Paired 2nd-floor Before/After figure (300 DPI PNG, editable SVG, vector PDF) |
| [`generate_plans.py`](generate_plans.py) | Deterministic Python generator producing all SVGs, PNGs, and PDFs from shared shell coordinates |
| [`chat-stream.md`](chat-stream.md) | Complete exported workstream chat stream (scoping, design decisions, verification, and review) |

## Regenerating the Figures

Requires Python 3, `rsvg-convert` (librsvg), and macOS `sips` (for PNG 300 DPI metadata):

```sh
python3 generate_plans.py
```
