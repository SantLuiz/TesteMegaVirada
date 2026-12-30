"""Exact probability and combinatorial audit for a portfolio of 6/60 tickets."""
import argparse
import csv
import itertools
import json
import math
import pathlib
from collections import Counter

N = math.comb(60, 6)
BINOM = [[math.comb(n,k) if n>=k else 0 for n in range(60)] for k in range(1,7)]
B = {k: sum(math.comb(6,t)*math.comb(54,6-t) for t in range(k,7)) for k in (4,5,6)}

def load_tickets(path):
    rows=[]
    with open(path, encoding='utf-8-sig', newline='') as file:
        sample=file.read(4096); file.seek(0)
        try: dialect=csv.Sniffer().sniff(sample, delimiters=',;\t ')
        except csv.Error: dialect='excel'
        for row in csv.reader(file,dialect):
            row=[x.strip() for x in row if x.strip()]
            if not row: continue
            try:
                numbers=tuple(map(int,row))
            except ValueError:
                if not rows: continue
                raise ValueError(f'Unexpected nonnumeric row: {row}')
            if len(numbers)==7: numbers=numbers[1:]
            if len(numbers)!=6 or len(set(numbers))!=6 or not all(1<=v<=60 for v in numbers):
                raise ValueError(f'Invalid ticket: {row}')
            rows.append(tuple(sorted(numbers)))
    if len(set(rows))!=len(rows): raise ValueError('Duplicate tickets')
    return rows

def rank(draw):
    a,b,c,d,e,f=sorted(draw)
    x,y,z,q,w,u=BINOM
    return x[a-1]+y[b-1]+z[c-1]+q[d-1]+w[e-1]+u[f-1]

def audit(tickets):
    m=len(tickets)
    if len(set(tickets))!=m: raise ValueError('Duplicate tickets')
    # Combinadic rank enumerates each of the N draws exactly once.
    # For each ticket enumerate all draws with exactly k matches, k=4,5,6.
    # Store each result's highest match count in a dense 50 MB bytearray.
    marks=bytearray(N)
    universe=set(range(1,61))
    for ticket in tickets:
        outside=tuple(sorted(universe-set(ticket)))
        for k in (4,5,6):
            outsiders=list(itertools.combinations(outside,6-k))
            for inside in itertools.combinations(ticket,k):
                for out in outsiders:
                    i=rank(inside+out)
                    if marks[i]<k: marks[i]=k
    exact={k:marks.count(k) for k in (4,5,6)}
    coverage={k:sum(exact[t] for t in range(k,7)) for k in (4,5,6)}
    degrees=Counter(x for ticket in tickets for x in ticket)
    pairs=Counter(p for ticket in tickets for p in itertools.combinations(ticket,2))
    triples=Counter(p for ticket in tickets for p in itertools.combinations(ticket,3))
    intersections=Counter(len(a&b) for a,b in itertools.combinations(map(set,tickets),2))
    return {
      'tickets':m, 'unique_tickets':m, 'total_possible_draws':N,
      'matched_exactly_as_maximum':exact, 'covered_at_least':coverage,
      'probability_at_least':{k:coverage[k]/N for k in (4,5,6)},
      'one_in_at_least':{k:N/coverage[k] if coverage[k] else None for k in coverage},
      'single_ticket_coverage':B,
      'sum_of_ticket_coverages_upper_bound':{k:m*B[k] for k in B},
      'loss_from_upper_bound':{k:m*B[k]-coverage[k] for k in B},
      'random_distinct_ticket_portfolio_expected_coverage':{
          k:N*(-math.expm1(sum(math.log1p(-B[k]/(N-i)) for i in range(m)))) for k in B},
      'number_frequency':{n:degrees.get(n,0) for n in range(1,61)},
      'frequency_range':[min(degrees.get(n,0) for n in range(1,61)),max(degrees.get(n,0) for n in range(1,61))],
      'distinct_pairs':len(pairs),
      'pair_multiplicities':dict(sorted(Counter(pairs.values()).items())),
      'distinct_triples':len(triples),
      'pairwise_ticket_intersections':dict(sorted(intersections.items()))
    }

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv')
    args=parser.parse_args()
    print(json.dumps(audit(load_tickets(args.csv)),indent=2,sort_keys=True))
