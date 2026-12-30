"""Reproduce the neutral mathematical certificate; relabel privately if desired."""
import csv, sys
from collections import Counter
from itertools import combinations
base = [(0,1,3,7,16,37),(0,5,14,25,33,43)]
tickets = [tuple(sorted((x+i)%60+1 for x in b)) for b in base for i in range(60)]
tickets += [(1,13,25,37,49,54),(4,16,26,28,40,52),(10,22,34,46,50,58),
            (11,23,35,47,51,59),(8,20,21,32,44,56),(5,7,19,31,43,55)]
assert len(tickets)==len(set(tickets))==126
assert Counter(Counter(x for t in tickets for x in t).values()) == {12:24,13:36}
assert Counter(len(set(a)&set(b)) for a,b in combinations(tickets,2)) == {0:3633,1:4092,2:150}
with open(sys.argv[1] if len(sys.argv)>1 else 'candidate_neutral.csv','w',newline='') as f:
    csv.writer(f).writerows(tickets)
