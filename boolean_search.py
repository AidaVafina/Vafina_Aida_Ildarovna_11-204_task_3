#!/usr/bin/env python3
"""Boolean search over an inverted index.

Supports AND, OR, NOT and parentheses.
Query terms are lemmatized before search.
Example: (Клеопатра AND Цезарь) OR (Антоний AND Цицерон) OR Помпей
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Set

try:
    import pymorphy2  # type: ignore
except Exception:  # pragma: no cover - optional
    pymorphy2 = None

TOKEN_RE = re.compile(r"\(|\)|AND|OR|NOT|[А-Яа-яЁё]+", re.IGNORECASE)

PRECEDENCE = {"NOT": 3, "AND": 2, "OR": 1}
ASSOC = {"NOT": "right", "AND": "left", "OR": "left"}

MORPH = pymorphy2.MorphAnalyzer() if pymorphy2 else None


def load_index(path: Path) -> Dict[str, Set[str]]:
    index: Dict[str, Set[str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        if "\t" not in line:
            continue
        term, docs_str = line.split("\t", 1)
        docs = {d for d in docs_str.split() if d}
        index[term] = docs
    return index


def tokenize_query(query: str) -> List[str]:
    tokens = TOKEN_RE.findall(query)
    if not tokens:
        return []
    normalized: List[str] = []
    for t in tokens:
        upper = t.upper()
        if upper in {"AND", "OR", "NOT"}:
            normalized.append(upper)
        elif t in {"(", ")"}:
            normalized.append(t)
        else:
            token = t.lower()
            if MORPH:
                token = MORPH.parse(token)[0].normal_form or token
            normalized.append(token)
    return normalized


def shunting_yard(tokens: List[str]) -> List[str]:
    output: List[str] = []
    stack: List[str] = []

    for token in tokens:
        if token in {"AND", "OR", "NOT"}:
            while stack:
                top = stack[-1]
                if top == "(":
                    break
                if (
                    ASSOC[token] == "left"
                    and PRECEDENCE[token] <= PRECEDENCE[top]
                ) or (
                    ASSOC[token] == "right"
                    and PRECEDENCE[token] < PRECEDENCE[top]
                ):
                    output.append(stack.pop())
                else:
                    break
            stack.append(token)
        elif token == "(":
            stack.append(token)
        elif token == ")":
            while stack and stack[-1] != "(":
                output.append(stack.pop())
            if not stack or stack[-1] != "(":
                raise ValueError("Mismatched parentheses")
            stack.pop()
        else:
            output.append(token)

    while stack:
        top = stack.pop()
        if top in {"(", ")"}:
            raise ValueError("Mismatched parentheses")
        output.append(top)

    return output


def evaluate_postfix(
    postfix: List[str],
    index: Dict[str, Set[str]],
    universe: Set[str],
) -> Set[str]:
    stack: List[Set[str]] = []

    for token in postfix:
        if token == "NOT":
            if not stack:
                raise ValueError("NOT requires one operand")
            a = stack.pop()
            stack.append(universe - a)
        elif token in {"AND", "OR"}:
            if len(stack) < 2:
                raise ValueError(f"{token} requires two operands")
            b = stack.pop()
            a = stack.pop()
            stack.append(a & b if token == "AND" else a | b)
        else:
            stack.append(index.get(token, set()))

    if len(stack) != 1:
        raise ValueError("Invalid query")
    return stack[0]


def main() -> int:
    parser = argparse.ArgumentParser(description="Boolean search over inverted index")
    parser.add_argument(
        "--index",
        type=str,
        default="inverted_index.txt",
        help="Inverted index file",
    )
    parser.add_argument(
        "--query",
        type=str,
        default="",
        help="Query string (if empty, read from stdin)",
    )

    args = parser.parse_args()

    index_path = Path(args.index)
    if not index_path.exists():
        print(f"Index file not found: {index_path}", file=sys.stderr)
        return 2

    index = load_index(index_path)
    universe: Set[str] = set()
    for docs in index.values():
        universe.update(docs)

    query = args.query.strip()
    if not query:
        print("Enter query:")
        query = sys.stdin.readline().strip()

    tokens = tokenize_query(query)
    if not tokens:
        print("Empty query", file=sys.stderr)
        return 1

    try:
        postfix = shunting_yard(tokens)
        result = evaluate_postfix(postfix, index, universe)
    except ValueError as exc:
        print(f"Query error: {exc}", file=sys.stderr)
        return 1

    print(" ".join(sorted(result)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
