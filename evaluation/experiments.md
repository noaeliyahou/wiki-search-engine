# Experiments

Averages over the 30 training queries. Quality is the harmonic mean of P@5 and F1@30.
Scores per query and per fold are in the results folder.

## Small index

105 query words, entire corpus, measured in Colab.

| Version | Date | Change | Quality | AP@10 | P@5 | F1@30 | Seconds |
|---|---|---|---|---|---|---|---|
| search_body | 24.12 | tf-idf with cosine similarity | 0.160 | 0.378 | 0.260 | 0.146 | 0.315 |
| search_title | 24.12 | distinct query words in the title | 0.176 | 0.644 | 0.420 | 0.124 | 0.086 |
| search_anchor | 24.12 | distinct query words in the anchor text | 0.080 | 0.435 | 0.247 | 0.049 | 0.295 |
| search_v1 | 24.12 | 0.4 body + 0.4 title + 0.2 anchor | 0.279 | 0.726 | 0.540 | 0.207 | 0.599 |
| search_v2 | 24.12 | BM25 (k1=1.5, b=0.75) instead of cosine for the body, same weights | 0.403 | 0.733 | 0.673 | 0.294 | 0.534 |
| search_v3 | 24.12 | v2 + 0.2 log PageRank, only for articles that match the query | 0.426 | 0.835 | 0.693 | 0.314 | 0.603 |

Queries with quality 0: body 11, title 3, anchor 14, search_v1 1, search_v2 0, search_v3 0. Only
"Ballet origins France Russia" got 0 in all three basic methods.

search_v2 compared with search_v1: better in 25 queries, worse in 4, equal in 1. The largest drop is
"Nanotechnology materials science", 0.380 to 0.236.

search_v3 compared with search_v2: better in 23 queries, worse in 4, equal in 3. The largest drop is
"Samurai code Bushido Japan", 0.422 to 0.322.
