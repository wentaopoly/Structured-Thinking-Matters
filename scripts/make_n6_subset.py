"""Filter Corr2Cause test → n=6, emit full (522) + stratified 200-subset.

- corr2cause_n6_full.csv  : 522 n=6 samples, positives=120 (rate=0.230)
- corr2cause_n6_200.csv   : stratified 46 pos + 154 neg = 200 (rate=0.230 exact)
"""
from datasets import load_dataset
import pandas as pd
from pathlib import Path

ds = load_dataset("causal-nlp/corr2cause", split="test")
df = pd.DataFrame({
    "input": ds["input"],
    "label": ds["label"],
    "num_variables": ds["num_variables"],
})
n6 = df[df.num_variables == 6].reset_index(drop=True)
n_pos = int(n6.label.sum()); n_total = len(n6); rate = n_pos / n_total
assert n_total == 522, f"unexpected n=6 count: {n_total} (expected 522)"
assert n_pos == 120, f"unexpected n=6 positive count: {n_pos} (expected 120)"
print(f"n=6 full: {n_total} samples; positives={n_pos} (rate={rate:.3f})")

target = 200
target_pos = round(target * rate)  # 46
target_neg = target - target_pos    # 154
pos = n6[n6.label == 1].sample(n=target_pos, random_state=42)
neg = n6[n6.label == 0].sample(n=target_neg, random_state=42)
sub = pd.concat([pos, neg]).sample(frac=1, random_state=42).reset_index(drop=True)
assert len(sub) == 200, f"unexpected subset size: {len(sub)}"
assert int(sub.label.sum()) == target_pos, f"unexpected stratified positive count: {int(sub.label.sum())} (expected {target_pos})"
print(f"stratified 200: positives={int(sub.label.sum())} / 200 (rate={sub.label.mean():.3f})")

out_dir = Path("datasets/corr2cause")
out_dir.mkdir(parents=True, exist_ok=True)
n6.to_csv(out_dir / "corr2cause_n6_full.csv", index=False)
sub.to_csv(out_dir / "corr2cause_n6_200.csv", index=False)
print("OK")
