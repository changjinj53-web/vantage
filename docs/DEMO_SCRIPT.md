# 3-minute demo video — shot list (≤ 3:00, public YouTube)

Recording target: the local dashboard (`python -m vantage serve --dataset build/dataset.json.gz`) at 1280×720 or
higher. If the GRID data is not on the recording machine, use `--synthetic` (the dataset pill shows "SYNTHETIC DEMO
DATA") — but the strongest cut uses the real 28-series dataset.

| time | on screen | voice-over (short) |
| --- | --- | --- |
| 0:00–0:15 | Dashboard first load, dataset pill `69 games · 1,408 rounds · 48,533 casts · 28 series` | "Cloud9 coaches review hours of VOD to learn where an opponent stands when they cast utility. Vantage reads the official GRID VALORANT data and answers that question in one screen." |
| 0:15–0:35 | Filters: pick **G2 Esports**, **Lotus**, **Defense** | "We pick the opponent, the map, and the side. Every number on the screen is for that slice — 24 rounds on Lotus defense, two series." |
| 0:35–1:00 | Heatmap for G2 on Lotus defense; hover the (14,12) cell; click ability **Toxic Screen** | "Here is the headline: G2's Viper casts Toxic Screen from this one cell in 24 of 24 rounds — 100%. That is the wall-cast anchor. On attack, we can flash or pressure that spot before the wall goes up." |
| 1:00–1:20 | Change to **Sentinels · Haven · Attack**, filter **Nanoswarm** | "Same workflow for a different opponent: Sentinels' Killjoy casts Nanoswarm from cell (17,22) in 12 of 12 rounds — that is the default post-plant lineup. The evidence line under every insight shows the rounds, casts and series behind it." |
| 1:20–1:40 | Switch to **Icebox · Attack**, show G2 **Killjoy Turret** 11/12 (92%) and the top-cell chips | "For Icebox attack, G2's Turret lands in cell (7,8) in 11 of 12 rounds. Confidence is 'medium' because one series is 12 rounds — Vantage never hides a small sample behind a percentage." |
| 1:40–2:05 | Scroll to **Operator (sniper) profile** for **Evil Geniuses · Icebox · Defense** | "The whole round, not only utility: the Operator profiler shows yay took 8 Operator kills in 5 of 14 rounds — and where he stood for them. A sniper tendency is just as scoutable as a trapwire." |
| 2:05–2:25 | CLI in a terminal: `python -m vantage report --dataset build/dataset.json.gz --team "Leviatán Esports" --map haven --side attack --operators` | "Every number is also a CLI report — same functions, same evidence, easy to paste into a coaching doc or a scrim plan." |
| 2:25–2:45 | Architecture slide (docs/ARCHITECTURE.md diagram) or the repo tree | "Python standard library, one optional zstandard dependency, a single HTML dashboard. The GRID data is read from a local clone and never committed; `build/` is git-ignored; only aggregate evidence is in the repo." |
| 2:45–3:00 | Dashboard + repo URL card | "Vantage turns the GRID data into a sentence a coach can act on: where they stand, how often, and what to do about it. Built for Cloud9 × JetBrains Sky's The Limit 2026." |

## Recording checklist

- 16:9, 1080p or 720p, no copyrighted music, no third-party trademarks other than Cloud9/JetBrains names in the
  project title (allowed by the rules), no personal contact details on screen.
- Before recording: `python -m unittest discover -s tests -v` → 18 tests OK, and `python -m vantage ingest
  --team Cloud9` → counts printed.
- Keep the video **strictly under 3:00**; judges are not required to watch beyond three minutes.
- Upload **public** to YouTube and paste the link into the Devpost submission form (`SUBMISSION.md` `[TO FILL]`).
- If PyCharm / JetBrains Air / Junie is on screen (tooling explanation), show the JetBrains project open and the test
  run from the IDE — that makes the "Tooling Explanation" credible.
