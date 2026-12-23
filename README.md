# Wikipedia Search Engine

A search engine for English Wikipedia. Final project in Information Retrieval
(372-1-4406), Ben-Gurion University, winter 2026-2027.

**Status:** project setup. The endpoints exist but return empty results.

## Structure

| Path | Contents |
|---|---|
| `engine/search_frontend.py` | Flask app with the six endpoints below |
| `engine/inverted_index_gcp.py` | Reads and writes the inverted index, locally or in a GCS bucket |
| `data/queries_train.json` | 30 training queries with their relevant article IDs (IDs are strings) |
| `notebooks/run_frontend_in_colab.ipynb` | Runs and tests the engine in Colab |
| `deploy/run_frontend_in_gcp.sh` | Deployment commands, to be run one at a time from `deploy/` |
| `deploy/startup_script_gcp.sh` | Installs Python packages on the VM |
| `deploy/cleanup_gcp.sh` | Deletes the VM, firewall rule and public IP |

## Endpoints

| Endpoint | Method | Ranking |
|---|---|---|
| `/search?query=` | GET | Our best method, up to 100 results |
| `/search_body?query=` | GET | TF-IDF and cosine similarity on the body, up to 100 results |
| `/search_title?query=` | GET | Number of distinct query words in the title, all results |
| `/search_anchor?query=` | GET | Number of distinct query words in the anchor text, all results |
| `/get_pagerank` | POST, JSON list of IDs | PageRank values |
| `/get_pageview` | POST, JSON list of IDs | Page views in August 2021 |

## Run locally

```bash
pip install -r requirements.txt
python engine/search_frontend.py
```

Then open `http://127.0.0.1:8080/search?query=hello`.
