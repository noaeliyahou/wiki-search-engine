# Wikipedia Search Engine

A search engine for all of English Wikipedia (6,348,910 articles). Final project in Information
Retrieval (372-1-4406), Ben-Gurion University, winter 2026-2027.

By Coral Goldman and Noa Eliyahou.

## How it works

`engine/search_frontend.py` receives the query and `engine/search_engine.py` computes the results.
When the server starts it loads the dictionaries of three inverted indexes (body, title and anchor
text) and the values of every article (title, length, tf-idf norm, PageRank and page views). The
posting lists stay on the disk, and only those of the query words are read. Results are not cached.

`search` adds five scores, each between 0 and 1:

| Score | Weight |
|---|---|
| BM25 of the body (k1=1.5, b=0.75) | 0.4 |
| Page views in August 2021 (log) | 0.4 |
| Share of the query words that appear in the title | 0.1 |
| Share of the query words that appear in the anchor text | 0.05 |
| PageRank (log) | 0.05 |

PageRank and page views are added only to articles that match the query.

The weights are the best combination on the 30 training queries. In 5-fold cross-validation the average
quality was 0.544, compared to 0.438 with the previous weights.

## Results

Averages over the training queries. Quality is the harmonic mean of P@5 and F1@30.

| | Quality | AP@10 | P@5 | F1@30 | Seconds per query |
|---|---|---|---|---|---|
| `search` on the GCP server | 0.553 | 0.882 | 0.840 | 0.420 | 0.79 |

All the versions and experiments are in [evaluation/experiments.md](evaluation/experiments.md).

## Structure

**`engine/`** - the code that runs on the server

| File | Contents |
|---|---|
| `search_frontend.py` | Flask app with the six endpoints below |
| `search_engine.py` | `SearchEngine`: loads the data, computes the scores and ranks the articles |
| `inverted_index_gcp.py` | Reads and writes the inverted index, locally or in a GCS bucket |

**`notebooks/`** - building the indexes and running the experiments

| File | Contents |
|---|---|
| `build_small_index_gcp.ipynb` | Index of the words in the training queries, and the statistics of every article |
| `build_full_index_gcp.ipynb` | Index of all the words. The body postings are from assignment 3 |
| `run_small_index_colab.ipynb` | Page views file, and measurements of all the versions of `search` |
| `tune_weights_colab.ipynb` | Choosing the weights of `search` |
| `anchor_score_colab.ipynb` | Comparing three scores for the anchor text |
| `run_full_index_colab.ipynb` | Measurements of the full index |
| `run_frontend_in_colab.ipynb` | Staff notebook for running the frontend in Colab |

**`evaluation/`** - measuring the engine

| File | Contents |
|---|---|
| `evaluate.py` | Sends the training queries to a running server and saves the scores and times |
| `folds.json` | Division of the training queries into 5 groups |
| `experiments.md` | Log of all the experiments |
| `results_small_index/`, `results_full_index/`, `results_server/` | Scores of every query in each measurement |

**`deploy/`** - running the engine in GCP

| File | Contents |
|---|---|
| `run_frontend_in_gcp.sh` | Commands for creating the machine and copying the code and the index, to be run one at a time |
| `startup_script_gcp.sh` | Installs the packages and defines the service that starts the engine with the machine |

**`data/queries_train.json`** - 30 training queries with their relevant article IDs

## Endpoints

| Endpoint | Method | Ranking |
|---|---|---|
| `/search?query=` | GET | Our best method, up to 100 results |
| `/search_body?query=` | GET | TF-IDF and cosine similarity on the body, up to 100 results |
| `/search_title?query=` | GET | Number of distinct query words in the title, all results |
| `/search_anchor?query=` | GET | Number of distinct query words in the anchor text, all results |
| `/get_pagerank` | POST, JSON list of IDs | PageRank values |
| `/get_pageview` | POST, JSON list of IDs | Page views in August 2021 |

## Index data

The data is in the bucket `gs://ir-final-project`, 7.4 GB:

| Path | Contents |
|---|---|
| `full_index/` | Title and anchor text indexes, and the dictionary of the body index |
| `postings_gcp/` | Postings of the body index |
| `doc_stats/` | Title, length and tf-idf norm of every article |
| `pr/` | PageRank |
| `pageviews.pkl` | Page views in August 2021 |

## Run

The engine needs about 5 GB of memory, and reads the data from `index_data` in the directory it runs from.

```bash
pip install -r requirements.txt
mkdir -p index_data
gcloud storage cp -r gs://ir-final-project/full_index gs://ir-final-project/postings_gcp gs://ir-final-project/doc_stats gs://ir-final-project/pr gs://ir-final-project/pageviews.pkl index_data/
python engine/search_frontend.py
```

Then open `http://127.0.0.1:8080/search?query=hello`.

To measure it on the training queries:

```bash
python evaluation/evaluate.py --name my_version --url http://127.0.0.1:8080
```
