# Qwen3.5 Best-Temperature Seed Variance

Model: `Qwen/Qwen3.5-27B`

Selection metric: `f1_yes`; ties: `accuracy`, then lower temperature.

## baseline

Temperature sweep at seed 42:

| run | temp | complete | F1_yes | accuracy | precision_yes | recall_yes | n |
|---|---:|:---:|---:|---:|---:|---:|---:|
| qwen35-baseline-n6bal200-t0-s42 | 0 | yes | 0.7857 | 0.8200 | 0.9706 | 0.6600 | 200 |
| qwen35-baseline-n6bal200-t07-s42 | 0.7 | yes | 0.7765 | 0.8100 | 0.9429 | 0.6600 | 200 |
| qwen35-baseline-n6bal200-t12-s42 | 1.2 | yes | 0.3714 | 0.5600 | 0.6500 | 0.2600 | 200 |

Selected temperature: `0` from `qwen35-baseline-n6bal200-t0-s42`.

Seed results:

| run | seed | temp | complete | F1_yes | accuracy | precision_yes | recall_yes | n |
|---|---:|---:|:---:|---:|---:|---:|---:|---:|
| qwen35-baseline-n6bal200-t0-s42 | 42 | 0 | yes | 0.7857 | 0.8200 | 0.9706 | 0.6600 | 200 |
| qwen35-baseline-n6bal200-t0-s52 | 52 | 0 | yes | 0.8023 | 0.8300 | 0.9583 | 0.6900 | 200 |
| qwen35-baseline-n6bal200-t0-s62 | 62 | 0 | yes | 0.7439 | 0.7900 | 0.9531 | 0.6100 | 200 |

## structured

Temperature sweep at seed 42:

| run | temp | complete | F1_yes | accuracy | precision_yes | recall_yes | n |
|---|---:|:---:|---:|---:|---:|---:|---:|
| qwen35-structured-n6bal200-t0-s42 | 0 | yes | 0.8947 | 0.9000 | 0.9444 | 0.8500 | 200 |
| qwen35-structured-n6bal200-t07-s42 | 0.7 | yes | 0.8783 | 0.8850 | 0.9326 | 0.8300 | 200 |
| qwen35-structured-n6bal200-t12-s42 | 1.2 | yes | 0.8495 | 0.8600 | 0.9186 | 0.7900 | 200 |

Selected temperature: `0` from `qwen35-structured-n6bal200-t0-s42`.

Seed results:

| run | seed | temp | complete | F1_yes | accuracy | precision_yes | recall_yes | n |
|---|---:|---:|:---:|---:|---:|---:|---:|---:|
| qwen35-structured-n6bal200-t0-s42 | 42 | 0 | yes | 0.8947 | 0.9000 | 0.9444 | 0.8500 | 200 |
| qwen35-structured-n6bal200-t0-s52 | 52 | 0 | yes | 0.8947 | 0.9000 | 0.9444 | 0.8500 | 200 |
| qwen35-structured-n6bal200-t0-s62 | 62 | 0 | yes | 0.8901 | 0.8950 | 0.9341 | 0.8500 | 200 |
