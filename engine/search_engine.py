"""Retrieval methods behind the endpoints of search_frontend.py.

All the data is read from a local directory with the same layout as the bucket:
    full_index/      body, title and anchor indexes
    postings_gcp/    postings of the body index, from assignment 3
    doc_stats/       title, length and tf-idf norm of every article (parquet)
    pr/              PageRank (csv.gz: id, score)
    pageviews.pkl    {article id: page views in August 2021}
"""
import math
import pickle
import re
from collections import Counter
from contextlib import closing
from pathlib import Path

import nltk
import numpy as np
import pandas as pd
from nltk.corpus import stopwords

from inverted_index_gcp import InvertedIndex, MultiFileReader, TUPLE_SIZE

# --- Staff tokenizer and stopwords from assignment 3 (GCP part), unchanged ---

nltk.download('stopwords', quiet=True)
english_stopwords = frozenset(stopwords.words('english'))
corpus_stopwords = ["category", "references", "also", "external", "links",
                    "may", "first", "see", "history", "people", "one", "two",
                    "part", "thumb", "including", "second", "following",
                    "many", "however", "would", "became"]

all_stopwords = english_stopwords.union(corpus_stopwords)
RE_WORD = re.compile(r"""[\#\@\w](['\-]?\w){2,24}""", re.UNICODE)

def tokenize(text):
    """ Lowercase, split into words and remove stopwords. """
    tokens = [token.group() for token in RE_WORD.finditer(text.lower())]
    return [token for token in tokens if token not in all_stopwords]


# A posting is 6 bytes: 4 for the article id and 2 for tf
POSTING = np.dtype([('id', '>u4'), ('tf', '>u2')])
assert POSTING.itemsize == TUPLE_SIZE

# Directory of the indexes. The notebooks of the small index change it to small_index
INDEX_NAME = 'full_index'

# Weight of each part in search(), the best combination on the training queries in
# notebooks/tune_weights_colab.ipynb
BODY_WEIGHT, TITLE_WEIGHT, ANCHOR_WEIGHT = 0.4, 0.1, 0.05
PAGERANK_WEIGHT, PAGEVIEWS_WEIGHT = 0.05, 0.4

# BM25 parameters, the default values from assignment 4
BM25_K1, BM25_B = 1.5, 0.75


class SearchEngine:
    """ Every article has a position, its place in the sorted array of ids.
        Titles, norms, PageRank and page views are arrays in the same order. """

    def __init__(self, data_dir):
        self.data_dir = Path(data_dir)
        self.indexes = {name: InvertedIndex.read_index(self.data_dir / INDEX_NAME, name)
                        for name in ['body', 'title', 'anchor']}

        docs = pd.read_parquet(self.data_dir / 'doc_stats',
                               columns=['id', 'title', 'doc_len', 'norm']).sort_values('id')
        self.doc_ids = docs['id'].to_numpy()
        self.titles = docs['title'].to_numpy()
        # doc_stats was computed with log10, the course formula uses log2
        self.norms = docs['norm'].to_numpy() * math.log2(10)
        self.n_docs = len(docs)
        # the part of the BM25 denominator that depends only on the article
        relative_len = docs['doc_len'].to_numpy() / docs['doc_len'].mean()
        self.bm25_len = BM25_K1 * (1 - BM25_B + BM25_B * relative_len)

        pagerank = pd.concat(pd.read_csv(path, names=['id', 'score'])
                             for path in self.data_dir.glob('pr/*.csv.gz'))
        self.pagerank = self._align(pagerank['id'], pagerank['score'], float)

        with open(self.data_dir / 'pageviews.pkl', 'rb') as f:
            views = pickle.load(f)
        self.pageviews = self._align(list(views.keys()), list(views.values()), int)

        self.pagerank_score = self._log_scale(self.pagerank)
        self.pageviews_score = self._log_scale(self.pageviews)

    # --- Reading the data ---

    def _positions(self, ids):
        """ Position of every id, and a mask of the ids that are in the corpus. """
        ids = np.asarray(ids, dtype=np.int64)
        positions = np.searchsorted(self.doc_ids, ids)
        positions[positions == self.n_docs] = 0
        return positions, self.doc_ids[positions] == ids

    def _align(self, ids, values, dtype):
        """ Array of values in the order of doc_ids, 0 for a missing article. """
        positions, known = self._positions(ids)
        aligned = np.zeros(self.n_docs, dtype=dtype)
        aligned[positions[known]] = np.asarray(values, dtype=dtype)[known]
        return aligned

    @staticmethod
    def _log_scale(values):
        """ Values between 0 and 1. Log because a few articles have a very high
            PageRank or number of page views. """
        logs = np.log2(1 + values)
        return logs / logs.max()

    def _read_postings(self, index, word):
        """ (positions, tf) of the articles that contain the word. Links can point
            to pages that are not in the corpus, these are dropped. """
        with closing(MultiFileReader(self.data_dir)) as reader:
            data = reader.read(index.posting_locs[word], index.df[word] * TUPLE_SIZE)
        postings = np.frombuffer(data, dtype=POSTING)
        positions, known = self._positions(postings['id'])
        return positions[known], postings['tf'][known].astype(np.float64)

    def _top(self, scores, limit=None):
        """ [(id, title), ...] of the articles with a positive score, best first.
            Ties are ordered by id. """
        found = np.flatnonzero(scores)
        best = found[np.argsort(-scores[found], kind='stable')][:limit]
        return [(str(self.doc_ids[p]), self.titles[p]) for p in best]

    # --- Scoring ---

    def _body_scores(self, query):
        """ Cosine similarity of tf-idf vectors, idf = log2(N / df).
            tf is the raw count: dividing it by the length of the article or by
            its most frequent word cancels out in the cosine. """
        index = self.indexes['body']
        scores = np.zeros(self.n_docs)
        query_norm = 0
        for word, query_tf in Counter(tokenize(query)).items():
            if word in index.df:
                idf = math.log2(self.n_docs / index.df[word])
                positions, tf = self._read_postings(index, word)
                scores[positions] += (query_tf * idf) * (tf * idf)
                query_norm += (query_tf * idf) ** 2
        found = np.flatnonzero(scores)
        scores[found] /= self.norms[found] * math.sqrt(query_norm)
        return scores

    def _bm25_scores(self, query):
        """ BM25 of the body, idf = ln((N - df + 0.5) / (df + 0.5) + 1). """
        index = self.indexes['body']
        scores = np.zeros(self.n_docs)
        for word, query_tf in Counter(tokenize(query)).items():
            if word in index.df:
                df = index.df[word]
                idf = math.log((self.n_docs - df + 0.5) / (df + 0.5) + 1)
                positions, tf = self._read_postings(index, word)
                scores[positions] += (query_tf * idf * tf * (BM25_K1 + 1)
                                      / (tf + self.bm25_len[positions]))
        return scores

    def _count_query_words(self, index, query):
        """ Number of distinct query words that every article contains. """
        counts = np.zeros(self.n_docs)
        for word in set(tokenize(query)):
            if word in index.df:
                positions, _ = self._read_postings(index, word)
                counts[positions] += 1
        return counts

    # --- Retrieval methods ---

    def search(self, query, limit=100):
        """ Weighted sum of five scores, each between 0 and 1: BM25 of the body
            relative to the best article, the share of the query words that
            appear in the title and in the anchor text, PageRank and page views. """
        n_words = len(set(tokenize(query)))
        if n_words == 0:
            return []
        body = self._bm25_scores(query)
        body /= max(body.max(), 1e-9)
        title = self._count_query_words(self.indexes['title'], query) / n_words
        anchor = self._count_query_words(self.indexes['anchor'], query) / n_words
        scores = BODY_WEIGHT * body + TITLE_WEIGHT * title + ANCHOR_WEIGHT * anchor
        # PageRank and page views do not depend on the query, add them only to
        # articles that match
        found = np.flatnonzero(scores)
        scores[found] += (PAGERANK_WEIGHT * self.pagerank_score[found]
                          + PAGEVIEWS_WEIGHT * self.pageviews_score[found])
        return self._top(scores, limit)

    def search_body(self, query, limit=100):
        return self._top(self._body_scores(query), limit)

    def search_title(self, query):
        return self._top(self._count_query_words(self.indexes['title'], query))

    def search_anchor(self, query):
        return self._top(self._count_query_words(self.indexes['anchor'], query))

    # --- Article values ---

    def _lookup(self, values, ids):
        """ Value of every id in the given order, 0 for an unknown article. """
        positions, known = self._positions([int(i) for i in ids])
        return np.where(known, values[positions], 0).tolist()

    def get_pagerank(self, ids):
        return self._lookup(self.pagerank, ids)

    def get_pageviews(self, ids):
        return self._lookup(self.pageviews, ids)
