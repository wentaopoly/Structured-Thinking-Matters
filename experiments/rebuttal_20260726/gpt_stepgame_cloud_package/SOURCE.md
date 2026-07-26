# StepGame 来源与冻结说明

本包冻结 `SpatialLM-StepGame` 的 `correct_noise` 子集，DOI 为
<https://doi.org/10.5518/1468>，许可证为 MIT。下载日期为 `2026-07-26`。

使用的官方 URL：

- 数据 archive：<https://archive.researchdata.leeds.ac.uk/1321/3/data.zip>
- dataset README：<https://archive.researchdata.leeds.ac.uk/1321/1/README_Fangjun-etal_2024.txt>
- `correct.py`：<https://archive.researchdata.leeds.ac.uk/1321/2/correct.py>

archive 已作为 `data/source/data.zip` 保留，其 SHA-256 为
`b1cf30213e53e768e2e6cf643245d55e179261093b9564e79d8bb95a2d64d6c8`。构建时会先
校验此 SHA-256，不匹配即 hard fail。包内还保存了复现实验所必需的官方 `correct.py`、README 和 8 个未改写的
`correct_noise` 原始文件：

| 文件 | SHA-256 |
| --- | --- |
| `correct.py` | `381367daa3dfd0118a7587801dfacc21c19e0dab44f07902af2d856d5c07c2cf` |
| `README_Fangjun-etal_2024.txt` | `29546b7ccdfe253e279c4e0859354b897e826a912172f6d27d16099334bf6a6b` |
| `data.zip` | `b1cf30213e53e768e2e6cf643245d55e179261093b9564e79d8bb95a2d64d6c8` |
| `qa4_valid.txt` | `915e83e865afc013849f0d2a9a1c3ace5092d3fbe70ae717c90e5f932ae1af38` |
| `qa4_test.txt` | `52ae7b720831a198ef94b1d6ccfc20daa9c4d33f92e8776b2cd79fdeff0bea50` |
| `qa6_valid.txt` | `778ec20f23ee1173eda03a0ae8a46cf4728cba1c7bd177899da45e19e3d1242f` |
| `qa6_test.txt` | `07df11e659333c96b6b29cad3776ccab16ddec096cbb143b75d85de02b0a1594` |
| `qa8_valid.txt` | `080ce824f025c0d01c15a59c79a7fa2f9e5d8cf2fcb7995517a59e40199fdae7` |
| `qa8_test.txt` | `299fb70316606683341093217f5ad3b93d29815fdfe337dc132b036275b37546` |
| `qa10_valid.txt` | `9a275f1719535af328bfc7b6697fc97d4401ac6e77cf639cf16f3c57faac029c` |
| `qa10_test.txt` | `47beb564af15af338eb7efd3475368c18e9b0bc81ea60023395a2681f70a38c5` |

选择规则固定且与模型效果无关：对每个 `(k, label)`，以
`SHA256(bytes.fromhex(source_file_sha256) || raw_example_bytes)` 升序选择，test
取前 10（共 360），对应 valid 的 dev 取前 1（共 36）。`overlap` 仅是问题答案，
不会作为 story edge。每个 manifest 记录来源文件、来源与原样例 SHA-256、稳定 ID、
显式 gold graph、问题和答案；`data/manifests/stepgame_provenance.json` 保存可机读
的 URL、许可证、下载日期与 manifest SHA-256。用于呈现给模型的原始事实位于
`story_text`；`story` 则仅为独立的显式 gold graph，`question` 与 `answer` 也独立保存。
每次构建还会从已通过 SHA-256 校验的 archive 读取这 8 个 `correct_noise` 成员，并与
相应 loose 文件逐字节比对；同时校验 `correct.py` 和 README 的固定 SHA-256，任一不符即
hard fail。

重建与校验：

```sh
/usr/bin/python3 stepgame_source.py
/usr/bin/python3 stepgame_solver.py data/manifests/stepgame_dev.json
/usr/bin/python3 stepgame_solver.py data/manifests/stepgame_test.json
```

供 campaign gate 使用的公开重建 API 为：

```python
reconstruct_manifest_item(raw_example, split, hop, source_file, source_file_sha256, correct_py)
```

它只接受一个完整 bAbI 样例的原始 bytes，并通过同一严格 parser 与固定 `correct.py`
模板重建 `story_text`、`story`、`question` 和 `answer`。
