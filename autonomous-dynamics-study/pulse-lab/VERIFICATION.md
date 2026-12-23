# Q216D-L Pulse Lab: verification by Claude, 2026-12-21

Built by Astra.

- **Engine:** q216d_fixed.py SHA-256 b9c88e07... (unchanged). adapter.py, reservoirs.py and tasks.py are byte-identical to the reservoir-study copies.
- **Data:** test_links.py rerun. All 40 runs are identical to the data embedded in the page.
- **Page:** opened in Chrome at 1280x900 and at 390x844 (phone size). No script errors, no sideways scrolling. Play, replay and export work. All 80 configurations load the right run. Page SHA-256: 5e456436fbbb80b23d3fe218c2ab3a82c86c708a509ed91473b931c891b70da6

## Reading the bars

Mean absolute stability change outside density 1, matched draws, by seed (216, 217, 218, 219):

| Layout | Mean | By seed |
|---|---|---|
| Ring | 0.0188 | 0.0247, 0.0227, 0.0141, 0.0137 |
| Observer | 0.0142 | 0.0119, 0.0195, 0.0163, 0.0092 |
| Mirror | 0.0175 | 0.0224, 0.0218, 0.0114, 0.0145 |
| Shuffled | 0.0196 | 0.0252, 0.0205, 0.0152, 0.0176 |

1. Seeds differ more than layouts do. Four seeds cannot rank the linked layouts.
2. Observer links are cut to one quarter when labels differ and are not rescaled, so part of the lower Observer value is simply weaker linking. The 480-trial comparison held average strength equal and still found less spread than with the wrong observers (0.364 against 0.432 at g = 40).
3. Mirror and Shuffled keep the two double links (1-12 and 6-7 in the mirror case), which count twice.
4. The page has no plain reset layout. Its links behave the same way in the 480-trial comparison, so the page shows that Q216D-L links work, not that Q216D is needed for them.
