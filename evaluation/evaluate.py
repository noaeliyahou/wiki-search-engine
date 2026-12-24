"""Measure a running search engine on the training queries.

Example:
    python evaluation/evaluate.py --name bm25 --url http://127.0.0.1:8080
"""
import argparse
import json
from pathlib import Path
from statistics import mean
from time import time

import requests

ROOT = Path(__file__).resolve().parent.parent
QUERIES_PATH = ROOT / 'data' / 'queries_train.json'
FOLDS_PATH = ROOT / 'evaluation' / 'folds.json'
RESULTS_DIR = ROOT / 'evaluation' / 'results'
TIMEOUT = 35  # seconds per query, the limit in the project requirements
METRICS = ['quality', 'ap@10', 'p@5', 'f1@30', 'seconds']


# --- Metrics, copied unchanged from notebooks/run_frontend_in_colab.ipynb ---

def average_precision(true_list, predicted_list, k=40):
    true_set = frozenset(true_list)
    predicted_list = predicted_list[:k]
    precisions = []
    for i,doc_id in enumerate(predicted_list):
        if doc_id in true_set:
            prec = (len(precisions)+1) / (i+1)
            precisions.append(prec)
    if len(precisions) == 0:
        return 0.0
    return round(sum(precisions)/len(precisions),3)

def precision_at_k(true_list, predicted_list, k):
    true_set = frozenset(true_list)
    predicted_list = predicted_list[:k]
    if len(predicted_list) == 0:
        return 0.0
    return round(len([1 for doc_id in predicted_list if doc_id in true_set]) / len(predicted_list), 3)
def recall_at_k(true_list, predicted_list, k):
    true_set = frozenset(true_list)
    predicted_list = predicted_list[:k]
    if len(true_set) < 1:
        return 1.0
    return round(len([1 for doc_id in predicted_list if doc_id in true_set]) / len(true_set), 3)
def f1_at_k(true_list, predicted_list, k):
    p = precision_at_k(true_list, predicted_list, k)
    r = recall_at_k(true_list, predicted_list, k)
    if p == 0.0 or r == 0.0:
        return 0.0
    return round(2.0 / (1.0/p + 1.0/r), 3)
def results_quality(true_list, predicted_list):
    p5 = precision_at_k(true_list, predicted_list, 5)
    f1_30 = f1_at_k(true_list, predicted_list, 30)
    if p5 == 0.0 or f1_30 == 0.0:
        return 0.0
    return round(2.0 / (1.0/p5 + 1.0/f1_30), 3)


# --- Running the engine ---

def evaluate_query(url, query, true_ids):
    """ Send one query and score its results. A failed query scores 0 and its
        error is kept, so that it is not mistaken for a bad ranking. """
    predicted_ids, error = [], None
    start = time()
    try:
        response = requests.get(url, {'query': query}, timeout=TIMEOUT)
        response.raise_for_status()
        predicted_ids = [doc_id for doc_id, title in response.json()]
    except (requests.RequestException, ValueError, TypeError) as e:
        error = f'{type(e).__name__}: {e}'
    seconds = time() - start
    return {
        'query': query,
        'quality': results_quality(true_ids, predicted_ids),
        'ap@10': average_precision(true_ids, predicted_ids, k=10),
        'p@5': precision_at_k(true_ids, predicted_ids, 5),
        'f1@30': f1_at_k(true_ids, predicted_ids, 30),
        'seconds': round(seconds, 3),
        'error': error,
    }


def average(rows):
    """ Mean of every metric over the given query results. """
    return {m: round(mean(row[m] for row in rows), 3) for m in METRICS}


def print_row(label, scores):
    print(f'{label[:45]:<45}' + ''.join(f'{scores[m]:>9.3f}' for m in METRICS))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--name', required=True,
                        help='name of this engine version, used as the file name')
    parser.add_argument('--url', default='http://127.0.0.1:8080')
    parser.add_argument('--endpoint', default='search',
                        help='search, search_body, search_title or search_anchor')
    args = parser.parse_args()

    queries = json.loads(QUERIES_PATH.read_text(encoding='utf-8'))
    folds = json.loads(FOLDS_PATH.read_text(encoding='utf-8'))
    url = f"{args.url.rstrip('/')}/{args.endpoint}"

    print(f'{"":<45}' + ''.join(f'{m:>9}' for m in METRICS))
    rows = {}
    for query, true_ids in queries.items():
        rows[query] = evaluate_query(url, query, true_ids)
        print_row(query, rows[query])

    print()
    fold_scores = [average([rows[q] for q in fold]) for fold in folds]
    for i, scores in enumerate(fold_scores, start=1):
        print_row(f'fold {i}', scores)
    overall = average(list(rows.values()))
    print_row('ALL QUERIES', overall)

    errors = {q: row['error'] for q, row in rows.items() if row['error']}
    if errors:
        print(f'\nWARNING: {len(errors)} queries failed and were scored 0:')
        for query, error in errors.items():
            print(f'  {query}: {error}')

    RESULTS_DIR.mkdir(exist_ok=True)
    out_path = RESULTS_DIR / f'{args.name}.json'
    out_path.write_text(json.dumps({
        'name': args.name,
        'endpoint': args.endpoint,
        'average': overall,
        'folds': fold_scores,
        'queries': list(rows.values()),
    }, indent=2), encoding='utf-8')
    print(f'\nSaved to {out_path}')


if __name__ == '__main__':
    main()
