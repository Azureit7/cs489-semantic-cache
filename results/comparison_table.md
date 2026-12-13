| Approach | Threshold | Hit rate (%) | Wrong-answer rate (%) | Hit precision (%) | Mean latency (ms) | Cost per 1k req ($) | Cost saved (%) |
|---|---|---|---|---|---|---|---|
| No cache |  | 0.00 | 0.00 |  | 915 | 0.01549 | 0.0 |
| Exact-match cache |  | 0.28 | 0.00 | 100.0 | 913 | 0.01544 | 0.3 |
| Semantic cache, fixed tau=0.8 (baseline) | 0.8 | 17.46 | 4.70 | 73.1 | 767 | 0.01310 | 15.4 |
| Semantic cache, calibrated tau=0.83 (proposed) | 0.83 | 15.19 | 3.09 | 79.7 | 788 | 0.01346 | 13.1 |
