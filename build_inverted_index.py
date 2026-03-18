#!/usr/bin/env python3
"""Build inverted index from per-page token/lemma files.

Input: directory with per-page files:
- tokens_by_page: one token per line
- lemmas_by_page: "<lemma> <token1> <token2> ..."
Output: text file with lines: <term>\t<doc1> <doc2> ...
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Set


def iter_token_files(input_dir: Path) -> Iterable[Path]:
    for path in sorted(input_dir.iterdir()):
        if path.is_file():
            yield path


def read_terms(path: Path) -> Set[str]:
    terms: Set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        # For lemma files the term is the first token in the line.
        term = line.split()[0]
        if term:
            terms.add(term)
    return terms


def build_index(input_dir: Path) -> Dict[str, Set[str]]:
    index: Dict[str, Set[str]] = defaultdict(set)

    for file_path in iter_token_files(input_dir):
        doc_id = file_path.stem  # e.g., 0001
        terms = read_terms(file_path)
        for term in terms:
            index[term].add(doc_id)

    return index


def write_index(index: Dict[str, Set[str]], output_path: Path) -> None:
    lines: List[str] = []
    for term in sorted(index.keys()):
        docs = sorted(index[term])
        lines.append(f"{term}\t{' '.join(docs)}")
    output_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build inverted index from per-page token files")
    parser.add_argument(
        "--input-dir",
        type=str,
        default="lemmas_by_page",
        help="Directory with per-page token/lemma files",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="inverted_index.txt",
        help="Output inverted index file",
    )

    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    if not input_dir.exists() or not input_dir.is_dir():
        print(f"Input directory not found: {input_dir}", file=sys.stderr)
        return 2

    index = build_index(input_dir)
    write_index(index, Path(args.output))
    print(f"Terms: {len(index)}")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
