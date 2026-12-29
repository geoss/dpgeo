# Results on synthetic data

179,432 events from 59,987 synthetic people in 12 irregular counties; mean of 10 runs per row. Defaults: base precision 5, max precision 7, split threshold 300, minimum area count 100, 25% of epsilon for the tree shape. Errors are against all events, so the per-person rows include events dropped by the cap.

| Protects | epsilon | County error (events) | County error (%) | Area error, median | Area error, 90th pct | Areas | Median area (km²) |
|---|---|---|---|---|---|---|---|
| Per event | 0.1 | 46.7 | 0.50% | 39.9% | 327.3% | 958 | 0.6 |
| Per event | 0.25 | 22.3 | 0.23% | 15.5% | 61.2% | 1,055 | 1.1 |
| Per event | 0.5 | 10.7 | 0.09% | 7.5% | 27.9% | 1,081 | 1.1 |
| Per event | 1 | 4.5 | 0.04% | 3.9% | 13.7% | 1,096 | 1.1 |
| Per event | 2 | 2.9 | 0.02% | 1.9% | 7.0% | 1,106 | 1.1 |
| Per event | 4 | 1.2 | 0.01% | 1.0% | 3.7% | 1,104 | 1.1 |
| Per person, cap 3 | 0.1 | 2630.2 | 17.62% | 102.5% | 1513.1% | 581 | 0.6 |
| Per person, cap 3 | 0.25 | 2676.7 | 18.01% | 48.8% | 410.1% | 788 | 0.6 |
| Per person, cap 3 | 0.5 | 2683.7 | 17.97% | 26.8% | 96.7% | 870 | 1.1 |
| Per person, cap 3 | 1 | 2680.1 | 17.98% | 19.5% | 41.9% | 906 | 1.1 |
| Per person, cap 3 | 2 | 2677.1 | 17.94% | 17.8% | 29.6% | 920 | 1.1 |
| Per person, cap 3 | 4 | 2677.2 | 17.93% | 17.7% | 24.5% | 924 | 1.1 |
| Per person, cap 6 | 0.1 | 359.2 | 2.40% | 262.3% | 5894.9% | 478 | 0.6 |
| Per person, cap 6 | 0.25 | 181.1 | 1.38% | 89.5% | 1296.1% | 744 | 0.6 |
| Per person, cap 6 | 0.5 | 144.3 | 1.00% | 47.7% | 441.7% | 918 | 0.6 |
| Per person, cap 6 | 1 | 122.2 | 0.83% | 23.1% | 125.3% | 1,020 | 0.9 |
| Per person, cap 6 | 2 | 115.0 | 0.78% | 11.6% | 42.9% | 1,068 | 1.1 |
| Per person, cap 6 | 4 | 115.8 | 0.77% | 5.8% | 20.7% | 1,078 | 1.1 |
