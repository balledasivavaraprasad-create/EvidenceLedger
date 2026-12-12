# EvidenceLedger — Master Video Audit & Scene Map

> **Source Video Inspected:** `dist/videos/impossible-archive/Camera_moving_through_architectu…_93afd5b8.mp4` (Preserved cleanly at `assets/archive/master/impossible-archive-original.mp4`)  
> **Contact Sheets Generated:**  
> - `docs/cinematic-review/CONTACT_SHEET_PART1_00_10s.png`  
> - `docs/cinematic-review/CONTACT_SHEET_PART2_10_20s.png`

---

## 1. Technical Metadata (`ffprobe`)
- **Codec:** H.264 / AVC (`avc1`, High Profile L3.1, `yuv420p`, BT.709)
- **Resolution & Aspect:** `1280 × 720` (`16:9` progressive)
- **Frame Rate & Duration:** `24.00 fps` (`480` frames total, `20.000s` video stream)
- **Audio Track:** `AAC 48 kHz Stereo` (`20.032s` — **must be stripped (`-an`)** for silent web delivery)
- **Source Keyframe Structure (`skip_frame nokey`):** Keyframes only at `0.000s`, `10.417s`, and `13.458s` (`GOP = 250` frames + `2` B-frames). Direct un-transcoded `currentTime` scrubbing causes multi-hundred-millisecond decoder stalls on reverse scroll; re-encoding for web seekability (`-g 1` intra-frame MP4 vs. extracted frame sequence) is mandatory.

---

## 2. Actual Timestamped Scene Map (Observed from 41 Extracted Frames)

| Scene / Scroll Band | Time Interval | Visual Event & Camera Motion | Lighting & Chromatic Polarity | Calibrated Text / Liquid Glass Zone |
| :--- | :--- | :--- | :--- | :--- |
| **Opening & Scene 01 — The Paper** | `00.0s – 02.8s` | Extreme close-up gliding across pale unbleached cotton rag fibers; stacked paper sheets arch gracefully upward (`01.0s–02.5s`), revealing dark lens-tunnel shadow beneath the fold. | Bright warm parchment cream (`00.0s–01.2s`), transitioning to warm arch lip + deep lower shadow (`01.5s–02.8s`). | **Light-adapted dark obsidian glass (`rgba(12,16,24,0.78)`) anchored Top-Left / Bottom-Left** so rising paper arc occupies Right & Center cleanly (`00.0s–02.6s`). |
| **Portal Transition (`01 → 02`)** | `02.8s – 03.6s` | Camera glides through the dark circular aperture beneath the paper arch into the stone corridor. | Brief dark vignette portal tunnel opening onto backlit travertine arch. | Clean breathing window (`prev` panel exits by `02.7s`, next enters softly at `03.7s`). |
| **Scene 02 — The Archive** | `03.6s – 06.2s` | Dolly push down a symmetrical honed dark basalt corridor framed by warm floor trim lighting, travertine ceiling beam, and arched portal opening onto suspended vertical rods ahead. | Deep matte dark stone walls left & right (`03.6s–05.5s`); cool skylight slit overhead. | **Left-aligned Liquid Glass panel** tucked cleanly along the calm dark left stone wall (`x: 3%–36%`), leaving central arched doorway & corridor vanishing point untouched. |
| **Scene 03 — The Conditions Gallery** | `06.2s – 09.6s` | Stepping inside a vast reflective dark-marble hall filled overhead with hundreds of suspended vertical brushed-metal/bronze rods hovering above a central plinth with geological specimens. | Dramatic chiaroscuro spotlight on central plinth & rod array; dark veined marble framing both left and right wings. | **Right-aligned Liquid Glass panel** resting over the calm dark right marble wing (`x: 62%–96%`), contrasting Scene 02's left anchor while spotlighted rods shine center-left. |
| **Scene 04 — The Comparison** | `09.6s – 13.4s` | Forward descent toward the bright marble tabletop (`09.6s–12.0s`), followed by a `90°` vertical pitch upward-to-nadir (`12.5s–13.4s`) isolating a dark stone square around an unbleached cotton sheet at center. | Bright sunlit plinth core expanding at center; deep dark marble borders on left (`x: 0–24%`) and right (`x: 76–100%`). | **Lower-Left Liquid Glass panel** tracking into the dark marble lower-left border as the tabletop transitions into the black stone frame around the blank sheet. |
| **Scene 05 — The Resolution** | `13.4s – 20.0s` | Centered `90°` top-down overhead descent over the blank cream cotton sheet surrounded by dark basalt (`13.5s–15.8s`). At `16.0s–19.4s`, a hand enters from the right with a fountain pen and writes *"Ask Better. Discover Deeper. Verify Everything."* onto the paper before withdrawing cleanly (`19.5s–20.0s`). | Crisp overcast inspection light on centered parchment sheet (`x: 24%–78%`); deep dark basalt corners left & top-left. | **Compact Left-Edge Liquid Glass panel (`max-w: 360px` / bottom-left drawer on narrow viewports)** positioned cleanly on the left dark basalt desk (`x: 2%–26%`) so the fountain pen entry (Right) and handwritten paper quote (Center) remain **100% uncovered**. |

---

## 3. Poster Plates Extracted Directly From Master Video
- `poster-paper.webp` -> `00.8s` (cotton fiber arch opening)
- `poster-archive.webp` -> `04.2s` (travertine/basalt corridor)
- `poster-conditions.webp` -> `07.5s` (suspended vertical rods gallery)
- `poster-comparison.webp` -> `12.8s` (overhead dark-framed stone plinth)
- `poster-resolution.webp` -> `19.9s` (final inscribed desk flatlay)
