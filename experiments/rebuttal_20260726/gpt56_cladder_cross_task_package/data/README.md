No raw CLADDER data are bundled here. The verified, source-bound inference
manifests are bundled under `../manifests/`. To independently regenerate
them, obtain the official archive from
https://raw.githubusercontent.com/causalNLP/cladder/main/data/cladder-v1.zip,
verify SHA-256
`9fdae052b1ebe4ee6a19fdfb3e1eb88a381c7345df394cea524bcce97e2349b3`,
unzip it, and run `cladder_freeze.py`. The archive-authoritative files are
`cladder-v1-q-balanced.json`, `cladder-v1-q-anticommonsense.json`, and
`cladder-v1-meta-models.json`; the freezer checks their exact SHA-256 values.
