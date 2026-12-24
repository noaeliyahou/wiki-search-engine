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
| search_v4 | 24.12 | v3 + 0.2 log page views | 0.440 | 0.852 | 0.733 | 0.323 | 0.594 |
| search_v4_views01 | 24.12 | v3 + 0.1 log page views | 0.438 | 0.847 | 0.713 | 0.322 | 0.602 |
| search_v5 | 24.12 | tuned weights: 0.4 body, 0.1 title, 0.05 anchor, 0.05 PageRank, 0.4 page views | 0.553 | 0.882 | 0.840 | 0.420 | 0.538 |

Queries with quality 0: body 11, title 3, anchor 14, search_v1 1, 0 in all later
versions. Only "Ballet origins France Russia" got 0 in all three basic methods.

search_v2 compared with search_v1: better in 25 queries, worse in 4, equal in 1. The largest drop is
"Nanotechnology materials science", 0.380 to 0.236.

search_v3 compared with search_v2: better in 23 queries, worse in 4, equal in 3. The largest drop is
"Samurai code Bushido Japan", 0.422 to 0.322.

Page views are from one month, so a lower weight was tested too. Compared with search_v3, weight 0.2 is
better in 15 queries and worse in 7, weight 0.1 is better in 12 and worse in 3. The difference between the
two weights (0.002) is too small to decide with 30 queries.

### Weight tuning

Done in `notebooks/tune_weights_colab.ipynb`. The body weight stays 0.4, only the ratio matters. The
weights are chosen on 4 folds and tested on the fifth, the table shows the average over the 5 test folds.

| Run | Combinations | Quality on the test folds | search_v4_views01 on the same folds |
|---|---|---|---|
| weight_tuning | 500 | 0.527 | 0.438 |
| weight_tuning_wide | 840 | 0.544 | 0.438 |

The best title and page views weights of the first run were at the edge of the range, so the second run
used a wider one. search_v5 is the best combination on all 30 queries: better in 25 queries and worse in 4
than search_v4_views01. Without the anchor text the best quality is 0.550.

### Anchor text score (search_v6, not used)

Done in `notebooks/anchor_score_colab.ipynb`. In search_v5 the anchor score counts distinct query words.
Two scores that also use the number of times each word appears were compared with it. The anchor and page
views weights were tuned for every score (144 combinations), the other weights stayed as in search_v5.

| Anchor score | Best anchor weight | Best page views weight | Quality | Quality on the test folds |
|---|---|---|---|---|
| count (search_v5) | 0.05 | 0.4 | 0.553 | 0.553 |
| log, idf * log2(1 + tf) | 0 | 0.4 | 0.548 | 0.539 |
| bm25, without the length part | 0 | 0.4 | 0.548 | 0.536 |

With both new scores the best anchor weight is 0, so they do not help and search stays as in search_v5.
The differences are small. The title and PageRank weights were tuned together with count, which gives it
a small advantage. With an anchor weight of 0.2 or more the new scores are better than count in most cases,
but the quality is lower than with 0.05.

## Full index

All the words, entire corpus, measured in Colab with `notebooks/run_full_index_colab.ipynb`.

| Version | Date | Quality | AP@10 | P@5 | F1@30 | Seconds | Slowest query |
|---|---|---|---|---|---|---|---|
| search_v5 | 24.12 | 0.553 | 0.882 | 0.840 | 0.420 | 0.571 | 1.113 |
| search_body | 24.12 | 0.160 | 0.378 | 0.260 | 0.146 | 0.269 | 0.554 |
| search_title | 24.12 | 0.176 | 0.644 | 0.420 | 0.124 | 0.060 | 0.113 |
| search_anchor | 24.12 | 0.080 | 0.435 | 0.247 | 0.049 | 0.232 | 0.711 |

The scores of all the queries are the same as in the small index. The server uses 3.1 GB of memory, 4.4 GB
while loading.

Queries with common words are slower: "football world cup" took 1.32 seconds in search and 4.04 in
search_anchor, which returned 534,080 results.

search_anchor ranks "Anarchism" first for "football world cup". This is not a bug: 39,114 articles have all
three words in their anchor text, so they get the same score and are ordered by id. The words appear 3, 5
and 6 times for "Anarchism" and 53, 6180 and 5831 times for "FIFA World Cup".

## GCP server

search_v5 with the full index on an e2-highmem-2 machine (16 GB) in GCP. The 30 training queries were sent
from Cloud Shell to the public address, so the time includes the network.

| Run | Date | Quality | Seconds | Slowest query |
|---|---|---|---|---|
| server_v5_first | 24.12 | 0.553 | 0.816 | 1.124 |
| server_v5_second | 24.12 | 0.553 | 0.804 | 1.142 |
| server_v5_nodebug | 24.12 | 0.553 | 0.792 | 1.131 |

The scores of all the queries are the same as in Colab. The third run is after debug mode was turned off in
search_frontend.py.

Queries with common words, in seconds, measured inside the server without debug mode:

| Query | search | search_body | search_title | search_anchor |
|---|---|---|---|---|
| football world cup | 1.23 | 0.71 | 0.24 | 0.94 |
| united states president | 1.26 | 0.76 | 0.12 | 0.70 |
| new york city | 1.53 | 0.99 | 0.16 | 1.20 |

search_title and search_anchor return all the results, so a query with common words has a large answer and
the time depends on the connection. With debug mode "new york city" in search_anchor was 36.2 MB and took
122 seconds from Cloud Shell and 8.3 from our computer. Without it the answer is 24.1 MB and took 5.1 seconds
from our computer. It was not measured again from Cloud Shell.

The engine starts by itself after the machine is stopped and started.
