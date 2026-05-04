# Qwen3.6 Best-Temperature Seed Variance

Selection metric: `f1_yes`; ties: `accuracy`, then lower temperature.

## baseline

Temperature sweep at seed 42:

| run | temp | F1_yes | accuracy | precision_yes | recall_yes | n |
|---|---:|---:|---:|---:|---:|---:|
| qwen36-baseline-n6bal200-t0-s42 | 0 | 0.7907 | 0.8200 | 0.9444 | 0.6800 | 200 |
| qwen36-baseline-n6bal200-t07-s42 | 0.7 | 0.8136 | 0.8350 | 0.9351 | 0.7200 | 200 |
| qwen36-baseline-n6bal200-t12-s42 | 1.2 | 0.4658 | 0.6100 | 0.7391 | 0.3400 | 200 |

Selected temperature: `0.7` from `qwen36-baseline-n6bal200-t07-s42`.

Seed results:

| run | seed | temp | complete | F1_yes | accuracy | precision_yes | recall_yes | n |
|---|---:|---:|:---:|---:|---:|---:|---:|---:|
| qwen36-baseline-n6bal200-t07-s42 | 42 | 0.7 | yes | 0.8136 | 0.8350 | 0.9351 | 0.7200 | 200 |
| qwen36-baseline-n6bal200-t07-s52 | 52 | 0.7 | yes | 0.8380 | 0.8550 | 0.9494 | 0.7500 | 200 |
| qwen36-baseline-n6bal200-t07-s62 | 62 | 0.7 | yes | 0.8444 | 0.8600 | 0.9500 | 0.7600 | 200 |

## structured

Temperature sweep at seed 42:

| run | temp | F1_yes | accuracy | precision_yes | recall_yes | n |
|---|---:|---:|---:|---:|---:|---:|
| qwen36-structured-n6bal200-t0-s42 | 0 | 0.8710 | 0.8800 | 0.9419 | 0.8100 | 200 |
| qwen36-structured-n6bal200-t07-s42 | 0.7 | 0.8877 | 0.8950 | 0.9540 | 0.8300 | 200 |
| qwen36-structured-n6bal200-t12-s42 | 1.2 | 0.8817 | 0.8900 | 0.9535 | 0.8200 | 200 |

Selected temperature: `0.7` from `qwen36-structured-n6bal200-t07-s42`.

Seed results:

| run | seed | temp | complete | F1_yes | accuracy | precision_yes | recall_yes | n |
|---|---:|---:|:---:|---:|---:|---:|---:|---:|
| qwen36-structured-n6bal200-t07-s42 | 42 | 0.7 | yes | 0.8877 | 0.8950 | 0.9540 | 0.8300 | 200 |
| qwen36-structured-n6bal200-t07-s52 | 52 | 0.7 | yes | 0.8830 | 0.8900 | 0.9432 | 0.8300 | 200 |
| qwen36-structured-n6bal200-t07-s62 | 62 | 0.7 | yes | 0.8556 | 0.8650 | 0.9195 | 0.8000 | 200 |
