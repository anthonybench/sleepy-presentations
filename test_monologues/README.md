# Test monologues

Short scripts to read aloud while developing. They go roughly from easy to hard, matching the plan of ramping up difficulty as the knowledge library grows.

| Script | Targets | Length |
|---|---|---|
| `01_title_and_punchline.md` | title-card, keyword-pop | ~15s |
| `02_one_big_number.md` | number-counter | ~15s |
| `03_three_reasons.md` | bullet-reveal | ~20s |
| `04_bar_chart.md` | bar-chart-grow | ~20s |
| `05_trend_no_numbers.md` | line-graph-draw | ~20s |
| `06_process.md` | flow-diagram | ~20s |
| `07_two_sections.md` | title-card, section-wipe, keyword-pop | ~25s |
| `08_full_tour.md` | all 8 seed items | ~75s |
| `09_stretch_before_after.md` | none yet: needs a new technique | ~25s |
| `10_stretch_timeline.md` | none yet: needs a new technique | ~30s |
| `11_part_of_whole.md` | number-counter (ring) + stretch: "3 out of 10" figures | ~25s |
| `12_growth_over_time.md` | line-graph-draw, number-counter | ~25s |
| `13_rapid_fire_stats.md` | number-counter (down), bar-chart-grow (mixed units), section-wipe | ~30s |

- **01–07** each check one or two existing knowledge items. If the expected item doesn't show up, check `plan.json` in that presentation's folder to see what the director picked.
- **08** is the full tour of everything in the library.
- **11–13** focus on numbers and statistics: proportions, a stated time series, and quick-fire stats that go down. 11 is also partly a stretch test.
- **09–10** are stretch tests. Nothing in the library covers them yet, so they should make the librarian add new items. Check `knowledge_library/items/` afterwards, then run `python -m tools.library dupes`.

As the library grows, add more stretch scripts here.
