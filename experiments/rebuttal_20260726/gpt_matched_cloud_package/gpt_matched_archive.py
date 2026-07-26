#!/usr/bin/env python3
"""Create a local gzipped tar archive plus SHA-256 sidecar for a completed run."""
from __future__ import annotations
import argparse, tarfile
from pathlib import Path
from gpt_matched_common import sha256_file
def main():
    p=argparse.ArgumentParser(); p.add_argument("--results",required=True); p.add_argument("--output",required=True); a=p.parse_args()
    source=Path(a.results).resolve(); target=Path(a.output).resolve()
    if not (source/"run.json").is_file() or not (source/"checkpoints").is_dir(): raise SystemExit("not a local matched-run directory")
    target.parent.mkdir(parents=True,exist_ok=True)
    with tarfile.open(target,"w:gz") as tar: tar.add(source,arcname=source.name)
    target.with_suffix(target.suffix+".sha256").write_text(sha256_file(target)+"  "+target.name+"\n",encoding="utf-8")
if __name__=="__main__": main()
