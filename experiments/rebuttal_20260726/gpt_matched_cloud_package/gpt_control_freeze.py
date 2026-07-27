"""Registry-locked selections and counterbalancing for the two controls."""
from __future__ import annotations
import hashlib
from gpt_matched_common import canonical, read_jsonl, sha256_file

FULL_MANIFEST_SHA256 = "f29051b9acc61b8bdbfaa002ecb11908ddf430e902dd0fc9ba85bfe80ccab7bf"
BALANCED_IDS_SHA256 = "f2d7d8c128ede1904a89ee9db76305aa31d5b76058fe4cb09642b42f1a9a5047"
BALANCED_ORDER_SHA256 = "9aaef310a8f69d22d79f51af00e672cdd30b7cb33f07501af66d7fe64f965901"
PERMUTATIONS = (("DirectPC", "TwoTurnProsePC", "Structured"), ("DirectPC", "Structured", "TwoTurnProsePC"), ("TwoTurnProsePC", "DirectPC", "Structured"), ("TwoTurnProsePC", "Structured", "DirectPC"), ("Structured", "DirectPC", "TwoTurnProsePC"), ("Structured", "TwoTurnProsePC", "DirectPC"))

def _id_hash(rows): return hashlib.sha256(canonical([x["example_id"] for x in rows]).encode()).hexdigest()
def full(manifest):
    if sha256_file(manifest) != FULL_MANIFEST_SHA256: raise ValueError("full manifest SHA-256 drift")
    rows = read_jsonl(manifest)
    if len(rows) != 1162 or {x["gold_label"] for x in rows} != {0, 1}: raise ValueError("invalid frozen full manifest")
    for row in rows:
        row["arm_order"] = ("Auto", "Forced") if row["interleaving_order"] == "BS" else ("Forced", "Auto")
    if sum(x["arm_order"] == ("Auto", "Forced") for x in rows) != 581: raise ValueError("auto/forced order imbalance")
    return rows

def balanced(manifest):
    if sha256_file(manifest) != FULL_MANIFEST_SHA256: raise ValueError("full manifest SHA-256 drift")
    rows = read_jsonl(manifest); yes = [x for x in rows if x["gold_label"] == 1]
    no = [x for x in rows if x["gold_label"] == 0]
    groups = {n: sorted([x for x in no if x["num_variables"] == n], key=lambda x: hashlib.sha256(x["example_id"].encode()).hexdigest()) for n in sorted({x["num_variables"] for x in no})}
    sizes = {n: len(v) for n, v in groups.items()}; quotas = {n: 180 * sizes[n] / sum(sizes.values()) for n in groups}
    allocation = {n: int(quotas[n]) for n in groups}
    for n in sorted(groups, key=lambda n: (-(quotas[n] - int(quotas[n])), n))[:180 - sum(allocation.values())]: allocation[n] += 1
    selected = sorted(yes + [x for n in sorted(groups) for x in groups[n][:allocation[n]]], key=lambda x: x["example_id"])
    if len(selected) != 360 or sum(x["gold_label"] for x in selected) != 180 or _id_hash(selected) != BALANCED_IDS_SHA256: raise ValueError("balanced frozen subset drift")
    for rank, row in enumerate(selected): row["arm_order"] = PERMUTATIONS[rank % len(PERMUTATIONS)]
    order_hash = hashlib.sha256(canonical([{ "example_id": x["example_id"], "arm_order": x["arm_order"]} for x in selected]).encode()).hexdigest()
    if order_hash != BALANCED_ORDER_SHA256 or any(sum(x["arm_order"] == p for x in selected) != 60 for p in PERMUTATIONS): raise ValueError("balanced arm-order drift")
    return selected
