"""Validation-only frequency and time-decay comparisons for self-report history."""
import argparse
import csv
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from research.baseline.eval_utils import honest_temporal_split, mean_log_loss
from research.experiments.compare_stress import MODEL, ROUNDS, folds, paired_gain, prepare
from research.experiments.data_centric import LOGISTIC, fit_versions, prediction_scores
from research.experiments.run_log import save_run

HALF_LIFE = 3
FIXED = (0, 8)
THRESHOLDS = (*FIXED, *range(1, 8))
UNIFORM = {'D0': ['history'], 'D0_14': ['history_14']}
FEATURES = {**UNIFORM, 'decay7': ['weighted7'], 'decay14': ['weighted14']}
COMPARISONS = [
    ('fixed', 'adaptive'), ('D0', 'adaptive'), ('D0_14', 'adaptive'),
    ('D0', 'decay7'), ('D0_14', 'decay14'), ('adaptive', 'adaptive_decay'),
    ('fixed', 'adaptive_decay'),
]


def add_history(rows):
    labels = {(r['user_id'], date.fromisoformat(r['day'])): r['label'] for r in rows}
    for r in rows:
        user, day = r['user_id'], date.fromisoformat(r['day'])
        count = 0
        positives = total = 0.0
        for lag in range(1, 15):
            value = labels.get((user, day - timedelta(days=lag)))
            if value is not None:
                weight = 2 ** (-(lag - 1) / HALF_LIFE)
                total += weight
                positives += weight * value
                count += 1
            if lag == 7:
                r['recent_count'] = count
            if lag in (7, 14):
                # Keep the prior's influence equal to that of the uniform window.
                effective = count * (positives / total) if count else 0
                r[f'weighted{lag}'] = (effective + 2.5) / (count + 5)


def choose_thresholds(tune):
    labels = [r['label'] for r in tune]
    # Endpoints always choose a single window and win ties.
    losses = {k: mean_log_loss(labels, [r['D0_14'] if r['recent_count'] < k else r['D0']
                                        for r in tune]) for k in THRESHOLDS}
    return min(FIXED, key=losses.__getitem__), min(losses, key=losses.__getitem__)


def evaluate(data, *, unseen=False, logistic=False):
    training, rows = prepare(data, 'validation', (), include_history14=True)
    add_history(training + rows)
    thresholds = Counter()
    fixed_14 = changed = 0
    selected = {'7': [], '14': []}
    for available, held in folds(training, rows, unseen):
        inner, tune = honest_temporal_split(available, holdout=.25)
        fit_versions(inner, tune, UNIFORM, logistic)
        fixed, threshold = choose_thresholds(tune)
        thresholds[str(threshold)] += 1
        if fixed == 8:
            fixed_14 += len(held)
        fit_versions(available, held, FEATURES, logistic)
        for r in held:
            longer = r['recent_count'] < threshold
            changed += longer != (fixed == 8)
            selected['14' if longer else '7'].append(r)
            r['fixed'] = r['D0_14'] if fixed == 8 else r['D0']
            r['adaptive'] = r['D0_14'] if longer else r['D0']
            r['adaptive_decay'] = r['decay14'] if longer else r['decay7']
    users = {k: {r['user_id'] for r in group} for k, group in selected.items()}
    return dict(
        method='history_policy', partition='validation', unseen=unseen, features=FEATURES,
        policy=dict(half_life_days=HALF_LIFE, normalization='sum of weights = observed count',
                    selection='min inner log loss, 14 days if prior 7-day count < k else 7',
                    threshold_order=THRESHOLDS, fixed_candidates=FIXED),
        n=len(rows), users=len({r['user_id'] for r in rows}), threshold_folds=dict(thresholds),
        fixed_14_days=fixed_14, adaptive_14_days=len(selected['14']),
        changed_days=changed, users_using_both=len(users['7'] & users['14']),
        gain_7_to_14_by_selected_window={
            k: paired_gain(group, 'D0', 'D0_14') for k, group in selected.items() if len(users[k]) > 1
        },
        scores=prediction_scores(rows, [*FEATURES, 'fixed', 'adaptive', 'adaptive_decay']),
        comparisons={f'{a}_to_{b}': paired_gain(rows, a, b) for a, b in COMPARISONS},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    parser.add_argument('--timezone', required=True)
    parser.add_argument('--unseen', action='store_true')
    parser.add_argument('--logistic', action='store_true')
    parser.set_defaults(partition='validation')
    args = parser.parse_args()
    with args.csv.open(newline='') as stream:
        summary = evaluate(list(csv.DictReader(stream)), unseen=args.unseen, logistic=args.logistic)
    save_run(args, summary, None, LOGISTIC if args.logistic else MODEL, None if args.logistic else ROUNDS)
    print(json.dumps(summary, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
