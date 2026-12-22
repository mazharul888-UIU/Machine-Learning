"""Reproduce the exploratory scores using only training and validation examples.
Run from any directory. Does not train a production model or score test rows.
"""
import csv
import hashlib
from pathlib import Path
from collections import Counter
import sqlite3
import sys

import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'reference'
EXPECTED_SHA = 'f2709337c9316c7a070a4888f133608071053fba81fb0419bbe1c207af36479b'


def load_data():
    path = DATA / 'PanicShield.csv'
    if hashlib.sha256(path.read_bytes()).hexdigest() != EXPECTED_SHA:
        raise ValueError('The reference CSV changed. Restore the original before reproducing this pilot.')
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    db = sqlite3.connect((DATA / 'PanicShield.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
    try:
        fields = ['message_id','text','label','split','source_id','source_row']
        stored = db.execute('SELECT message_id,text,label,split,source_id,source_row FROM messages ORDER BY message_id')
        if [tuple(row[k] for k in fields) for row in rows] != [tuple(map(str,r)) for r in stored]:
            raise ValueError('CSV and SQLite message tables disagree.')
    finally:
        db.close()
    if len(rows) != 7407 or any(not r['text'].strip() for r in rows):
        raise ValueError('Invalid input row count or empty message.')
    included = [r for r in rows if r['label'] in ('normal','promo','smishing')]
    if Counter(r['split'] for r in included) != {'train':4854,'validation':1072,'test':1048}:
        raise ValueError('Unexpected split counts.')
    return [r for r in included if r['split']=='train'], [r for r in included if r['split']=='validation']


def text(rows):
    return [r['text'] for r in rows]


def target(rows):
    return [int(r['label']=='smishing') for r in rows]


def report(name, rows, pred):
    actual = target(rows)
    tn, fp, fn, tp = confusion_matrix(actual, pred, labels=[0,1]).ravel()
    p,r,f,_ = precision_recall_fscore_support(actual, pred, average='binary', zero_division=0)
    print(f'{name:24} {len(rows):5} {tn:5} {fp:4} {fn:4} {tp:4} {p:8.3f} {r:8.3f} {f:8.3f}')


def main():
    train, val = load_data()
    print(f'Python {sys.version.split()[0]} / scikit-learn {sklearn.__version__}')
    print(f'Training {len(train)}. Validation {len(val)}. Test data checked structurally only.')
    print('Positive = smishing. General spam excluded. Threshold 0.50 throughout.')
    print('Validation group             n    TN   FP   FN   TP   Precis   Recall       F1')
    report('Predict none',val,[0]*len(val))
    report('Masked token rule',val,[int(any(t in r['text'] for t in ('[NUMBER]','[URL]','[EMAIL]'))) for r in val])
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True),
        LogisticRegression(C=1.0,class_weight='balanced',max_iter=1000,solver='liblinear',random_state=42)
    )
    model.fit(text(train),target(train))
    for name,group in [('All',val)] + [(src,[r for r in val if r['source_id']==src]) for src in ['MS22','SI']]:
        report('Word LR / '+name,group,(model.predict_proba(text(group))[:,1] >= .50).astype(int))
    print('Pilot only. No outage-linked data or sender authentication. No test predictions.')

if __name__=='__main__':
    main()
