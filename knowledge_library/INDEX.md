# Knowledge Index (auto-generated — do not edit by hand)

15 active items. Read `items/<id>/snippet.py` for code.

## text
- **title-card** — Large thin title writes in with a subtitle fading up beneath it, then clears. _Use when:_ The opening seconds, or introducing a major new section by name. `[title, intro, opening, heading]` (used 4x)
- **bullet-reveal** — Short bullet points appear one by one, each exactly when its phrase is spoken; earlier bullets dim. _Use when:_ The speaker enumerates points (first/second/third, an agenda, a list of reasons). `[list, bullets, points, agenda, sync]` (used 1x)

## transition
- **section-wipe** — Everything on screen slides out left and fades while a thin accent line sweeps across, leaving a clean stage. _Use when:_ The speaker moves to a new topic or section; use to reset the stage. `[transition, section, clear, reset, wipe]` (used 4x)

## chart
- **bar-chart-grow** — Bars grow up from a baseline (all together, or one at a time as each number is spoken with earlier bars dimming), value labels above, category labels below. _Use when:_ The speaker compares a handful (2-7) of quantities they actually state; use show_chart_frame + reveal_bar when they state the values one by one. `[bar, chart, compare, numbers, data, values, reveal, sequential, one at a time, sync, mixed units, time saved]` (used 3x)
- **before-after-bars** — A muted 'before' bar grows at the old value, then an accent 'after' bar below shrinks (or grows) from the old length to the new one while its label counts to the new value. _Use when:_ The speaker states a single change 'from X to Y' (tickets dropped from 1,200 to 400, response time fell from 9 hours to 45 minutes) and the size of the cut is the point; use bar-chart-grow for 3+ categories instead. `[before, after, drop, reduction, decrease, cut, from to, compare, bar, horizontal, counter, improvement, sync]` (used 1x)
- **hockey-stick-sketch** — Unlabeled schematic axes: a flat muted line draws, a dashed inflection marker drops in, then a green curve shoots steeply up with a flash at its tip. _Use when:_ The speaker describes the shape of a trend without exact values ('flat for ages, then it suddenly took off'); use line-graph-draw instead when they state the numbers. `[growth, trend, inflection, hockey stick, took off, flat, schematic, qualitative, curve, sync]` (used 1x)
- **line-graph-draw** — Minimal axes appear, then a line draws itself left to right with a dot riding its tip. _Use when:_ The speaker describes a trend over time (rising, falling, a spike) with stated or clearly implied values. `[line, graph, trend, time series, growth, decline]` (used 0x)

## diagram
- **flow-diagram** — Rounded boxes in a row connected by arrows; each box lights up with the accent color as its step is mentioned. _Use when:_ The speaker explains a process, pipeline, or cause-and-effect chain of 2-5 steps. `[process, pipeline, flow, steps, arrows, workflow]` (used 2x)
- **iteration-loop** — Two curved accent arrows chase each other round a circle and keep spinning, with optional words above and below that light up on their cue. _Use when:_ The speaker talks about iterating, optimizing, repeating or a feedback cycle (build/measure, try/learn) without listing distinct sequential steps; use flow-diagram for a linear process instead. `[iterate, iteration, cycle, loop, repeat, optimize, feedback, arrows, spin, sync]` (used 1x)

## emphasis
- **keyword-pop** — A single key phrase scales in from slightly large, then an accent underline sweeps under it. _Use when:_ The speaker lands a key term, thesis, or punchline worth burning in. `[emphasis, keyword, highlight, underline, punchline]` (used 3x)

## layout
- **split-compare** — Two muted headers slide in with a thin vertical divider between them; the side being discussed lights up and enlarges while the other dims. _Use when:_ The speaker contrasts two things side by side (before/after, old way/new way, us/them) and moves back and forth between them. `[compare, comparison, before, after, versus, vs, two columns, split, contrast]` (used 1x)

## data
- **number-counter** — A large number counts up (or down) to its value with an optional caption beneath; ring variant fills an accent arc around the number to N%. _Use when:_ The speaker says one striking statistic that deserves the whole screen; use the ring variant (percent_ring + percent_ring_count) when it is a percentage of a whole (retention, share, completion). `[number, counter, statistic, stat, percent, growth, ring, donut, progress, percentage, retention]` (used 4x)
- **rate-card** — A big number with a muted unit ('/ week') beneath it and a grid of N dots that deals in, so a stated count reads as both number and quantity. _Use when:_ The speaker states a count or rate (N per period, N users) and the sheer quantity matters; put 2-3 cards side by side, rising and linked by arrows, for 'we went from 1 to 10 to 100'. `[rate, count, per day, per week, quantity, dots, pictogram, grid, scale, growth, staircase, unit, sync]` (used 1x)
- **recap-cards** — A row of 2-4 small framed cards (muted label, big value with an up/down arrow, muted 'was X' note) that drop in one by one on cue. _Use when:_ The speaker recaps several numbers already covered ('down, down and under', 'so: faster, cheaper, bigger') and each card should land on its word; use number-counter for a single hero stat instead. `[recap, summary, wrap up, stats, cards, row, kpi, arrow, down, up, was, results, sync]` (used 1x)

## other
- **pictogram-icons** — Line-art stand-ins built from primitives: a grid of tiny slide cards that deal in, a pulsing audio waveform, a 16:9 video frame with a play button, and a clock whose hand sweeps. _Use when:_ The speaker mentions a concrete artifact (slides/decks, talking/audio/podcast, a video) or time/effort ('how long', 'hours'), and a small picture says it faster than a word; no image assets needed. `[icon, pictogram, slides, deck, audio, waveform, speech, voice, video, play button, media, clock, time, duration, how long, hours]` (used 3x)
