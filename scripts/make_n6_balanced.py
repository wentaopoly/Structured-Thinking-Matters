'''Make a 50/50 balanced 200-sample subset from Corr2Cause n=6.

Random-shuffled at seed=42; 100 pos + 100 neg from the 120/402 pool.
'''
from datasets import load_dataset
import pandas as pd

ds = load_dataset('causal-nlp/corr2cause', split='test')
df = pd.DataFrame({
    'input': ds['input'],
    'label': ds['label'],
    'num_variables': ds['num_variables'],
})
n6 = df[df.num_variables == 6].reset_index(drop=True)
n_pos = int(n6.label.sum())
print(f'n=6 pool: {len(n6)} (pos={n_pos}, neg={len(n6)-n_pos})')

assert n_pos >= 100, f'need at least 100 pos in n=6 pool, got {n_pos}'

pos = n6[n6.label == 1].sample(n=100, random_state=42)
neg = n6[n6.label == 0].sample(n=100, random_state=42)
sub = pd.concat([pos, neg]).sample(frac=1, random_state=42).reset_index(drop=True)

assert len(sub) == 200
assert int(sub.label.sum()) == 100
print(f'balanced 200 (50/50, seed=42): pos={int(sub.label.sum())}/{len(sub)} = {sub.label.mean():.3f}')

sub.to_csv('datasets/corr2cause/corr2cause_n6_balanced200.csv', index=False)
print('OK')
