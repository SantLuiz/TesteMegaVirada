"""Check a local CSV against Claude's public structure without displaying games."""
import argparse
import csv
import hashlib
import hmac
import subprocess
from collections import Counter
from itertools import combinations
from pathlib import Path


def parse(data):
    rows = []
    for i, row in enumerate(csv.reader(data.decode("utf-8-sig").splitlines()), 1):
        if len(row) != 6 or not all(x.strip().isascii() and x.strip().isdigit() for x in row):
            raise ValueError(f"Formato inválido na linha {i}")
        numbers = list(map(int, row))
        if numbers != sorted(set(numbers)) or numbers[0] < 1 or numbers[-1] > 60:
            raise ValueError(f"Dezenas inválidas ou fora de ordem na linha {i}")
        rows.append(frozenset(numbers))
    if len(rows) != 126 or len(set(rows)) != 126:
        raise ValueError("São necessários 126 jogos distintos")
    return set(rows)


def canonical(games):
    # Refine number classes by the other classes appearing on each ticket.
    colors = dict.fromkeys(range(1, 61), 0)
    for _ in range(60):
        tickets = {g: tuple(sorted(colors[x] for x in g)) for g in games}
        keys = {x: (colors[x], tuple(sorted(t for g, t in tickets.items() if x in g)))
                for x in colors}
        ranks = {k: i for i, k in enumerate(sorted(set(keys.values())))}
        colors = {x: ranks[k] for x, k in keys.items()}
        if len(ranks) == 60:
            return {frozenset(colors[x] for x in g) for g in games}
    raise ValueError("Não foi possível distinguir todas as dezenas")


def audit(games):
    counts = Counter()
    doubles = set()
    for a, b in combinations(games, 2):
        common = a & b
        counts[len(common)] += 1
        if len(common) == 2:
            for x in combinations(a - b, 2):
                for y in combinations(b - a, 2):
                    doubles.add(common.union(x, y))
    if counts != {0: 3623, 1: 4107, 2: 145} or len(doubles) != 5220:
        raise ValueError("Sobreposições incompatíveis com A")
    return 126 * (1 + 6 * 54 + 15 * 54 * 53 // 2) - len(doubles)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?")
    parser.add_argument("--sha256", help="Hash recebido por canal privado")
    args = parser.parse_args()
    ref = "e7f9379:optimizer/best_structure.csv"
    public = subprocess.check_output(["git", "show", ref], cwd=Path(__file__).resolve().parents[2])
    try:
        raw = args.csv.read_bytes() if args.csv else public
        games = parse(raw)
        if canonical(games) != canonical(parse(public)):
            parser.error("Estrutura diferente do conjunto A")
        print("Estrutura A confirmada. Resultados cobertos:", audit(games))
        if args.sha256:
            if not args.csv or not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), args.sha256.lower()):
                parser.error("Arquivo ausente ou SHA-256 divergente")
            print("SHA-256 confirmado.")
        else:
            print("Identidade do arquivo privado não verificada.")
    except (OSError, UnicodeError, csv.Error, TypeError):
        parser.error("Falha de leitura ou codificação")
    except ValueError as error:
        parser.error(str(error))
