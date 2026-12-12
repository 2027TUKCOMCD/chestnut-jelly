"""Compare data representations on fixed, paired stress prediction days."""
import argparse
import csv
import json
from collections import defaultdict
from datetime import date, timedelta
from math import nan
from pathlib import Path
from statistics import mean

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from research.baseline.eval_utils import (
    binary_log_loss,
    mean_log_loss,
    subject_cluster_bootstrap_ci,
)
from research.baseline.features import FEATURES, SENSORS
from research.experiments.compare_stress import (
    GROUPS,
    MODEL,
    ROUNDS,
    fit_predict,
    folds,
    model_inputs,
    paired_gain,
    prepare,
)
from research.experiments.run_log import save_run

# D3 without explicit observation features completes the 2x2 comparison of
# missingness features and personal deltas. D5 reuses predictions without fitting.
BASIC = ['history', *(k for k in FEATURES if k.endswith('_value'))]
FULL = ['history', *FEATURES]
VERSIONS = {
    'D0': ['history'],
    'D1': BASIC,
    'D2': [k for k in FULL if not k.endswith('_delta')],
    'D3': FULL,
    'D4': ['heart_rate_weighted_delta' if k == 'heart_rate_delta' else k for k in FULL],
    'D3_no_quality': [k for k in FULL if k in BASIC or k.endswith('_delta')],
}
PRIMARY = ('D1', 'D4')
LOGISTIC = dict(objective='logistic', solver='L-BFGS-B', l2=1.0, penalize_intercept=False,
                preprocessing='training observed z-score, zero for missing or constant')
COMPARISONS = [
    PRIMARY, ('D0', 'D1'), ('D1', 'D2'), ('D2', 'D3'), ('D3', 'D4'), ('D4', 'D5'),
    ('D0', 'D5'), ('D3_no_quality', 'D3'), ('D1', 'D3_no_quality'),
]


def weighted_delta(calendar, user, day):
    """Weight past daily means by observed clock hours, never by sample count."""
    current = calendar[user, day]
    if current['heart_rate'] in ('', None):
        return nan
    total = hours = 0
    for lag in range(1, 6):
        previous = calendar.get((user, day - timedelta(days=lag)))
        if previous and previous['heart_rate'] not in ('', None):
            weight = int(previous['heart_hours'])
            total += float(previous['heart_rate']) * weight
            hours += weight
    return float(current['heart_rate']) - total / hours if hours else nan


def add_weighted_delta(data, rows):
    calendar = {}
    for row in data:
        hours = row.get('heart_hours')
        if row['heart_rate'] not in ('', None):
            if hours in ('', None) or not 1 <= int(hours) <= 24 or int(hours) != float(hours):
                raise ValueError('Expected heart_hours from 1 to 24 for each daily heart rate')
        elif hours not in ('', None, 0, '0'):
            raise ValueError('Unexpected heart_hours without daily heart rate')
        calendar[row['user_id'], date.fromisoformat(row['day'])] = row
    for row in rows:
        row['heart_rate_weighted_delta'] = weighted_delta(
            calendar, row['user_id'], date.fromisoformat(row['day'])
        )


def logistic_predict(training, evaluation, names):
    train, y, held = model_inputs(training, evaluation, names)
    observed = np.ma.masked_invalid(train)
    center = observed.mean(axis=0)
    scale = observed.std(axis=0)

    def standardize(values):
        # Masked division also drops constant and entirely absent training columns.
        return np.ma.divide(values - center, scale).filled(0)

    x = standardize(observed)

    def objective(params):
        weights = params[1:]
        logits = params[0] + x @ weights
        residual = expit(logits) - y
        loss = np.logaddexp(0, (1 - 2 * y) * logits).sum() + LOGISTIC['l2'] * (weights @ weights) / 2
        gradient = np.r_[residual.sum(), x.T @ residual + LOGISTIC['l2'] * weights]
        return loss, gradient

    result = minimize(objective, np.zeros(x.shape[1] + 1), jac=True, method=LOGISTIC['solver'])
    if not result.success:
        raise RuntimeError(f'Logistic regression failed: {result.message}')
    return expit(result.x[0] + standardize(held) @ result.x[1:])


def history_sensor_versions(training):
    versions = dict(VERSIONS, D0_14=['history_14'], D4_14=['history_14', *VERSIONS['D4'][1:]])
    comparisons = [*COMPARISONS, ('D0', 'D0_14'), ('D4', 'D4_14'), ('D5', 'D5_14'),
                   ('D0_14', 'D5_14')]
    for sensor in SENSORS:
        if not any(r[f'{sensor}_observed_days'] for r in training):
            continue
        for full in ('D4', 'D4_14'):
            reduced = f'{full}_without_{sensor}'
            versions[reduced] = [k for k in versions[full] if not k.startswith(sensor + '_')]
            comparisons.append((reduced, full))
    return versions, comparisons


def fit_versions(available, held, versions, logistic):
    predict = logistic_predict if logistic else fit_predict
    for version, names in versions.items():
        predictions = predict(available, held, names)
        for row, prediction in zip(held, predictions, strict=True):
            row[version] = float(prediction)


def predict_versions(training, evaluation, unseen=False, *, logistic=False, versions=VERSIONS):
    for available, held in folds(training, evaluation, unseen):
        fit_versions(available, held, versions, logistic)
        for row in held:
            row['D5'] = row['D4'] if row['group'] == 'sufficient' else row['D0']
            if 'D4_14' in versions:
                row['D5_14'] = row['D4_14'] if row['group'] == 'sufficient' else row['D0_14']


def primary_gain_difference(training, rows, unseen):
    """Paired change in D1 − D4 gain, logistic minus LightGBM."""
    by_user = defaultdict(list)
    for available, held in folds(training, rows, unseen):
        labels = [r['label'] for r in held]
        differences = []
        for version in PRIMARY:
            baseline = fit_predict(available, held, VERSIONS[version])
            logistic_loss = binary_log_loss(labels, [r[version] for r in held])
            differences.append(np.subtract(logistic_loss, binary_log_loss(labels, baseline)))
        for row, change in zip(held, differences[0] - differences[1], strict=True):
            by_user[row['user_id']].append(float(change))
    return subject_cluster_bootstrap_ci(by_user)


def prediction_scores(rows, scored):
    labels = [r['label'] for r in rows]
    scores = {}
    for version in scored:
        probs = [r[version] for r in rows]
        scores[version] = dict(
            log_loss=mean_log_loss(labels, probs),
            brier=mean((y - p) ** 2 for y, p in zip(labels, probs, strict=True)),
        )
    return scores


def describe(rows, scored):
    if not rows:
        return {'n': 0}
    scores = prediction_scores(rows, scored)
    audit = quality(rows)
    used = audit['eligible_days']
    return dict(**audit, scores=scores, D5_watch_days=used, D5_watch_fraction=used / len(rows),
                D5_fallback_days=len(rows) - used, D5_fallback_fraction=(len(rows) - used) / len(rows))


def quality(rows):
    observed = [int(r['heart_hours']) for r in rows if r['heart_rate'] not in ('', None)]
    used = sum(r['group'] == 'sufficient' for r in rows)
    return dict(
        n=len(rows), users=len({r['user_id'] for r in rows}),
        missing_fraction={s: mean(r[s] in ('', None) for r in rows) for s in SENSORS},
        mean_heart_hours=mean(observed) if observed else None,
        paired_fraction=mean(r['steps'] not in ('', None) and r['heart_rate'] not in ('', None)
                             for r in rows),
        eligible_days=used, eligible_fraction=used / len(rows),
    )


def evaluate(data, partition='validation', unseen=False, *, logistic=False, history_sensors=False):
    if (logistic or history_sensors) and partition != 'validation':
        raise ValueError('Sensitivity analysis is validation-only')
    training, rows = prepare(data, partition, SENSORS, include_history14=history_sensors)
    add_weighted_delta(data, training + rows)
    versions, comparisons = VERSIONS, COMPARISONS
    if history_sensors:
        versions, comparisons = history_sensor_versions(training)
    predict_versions(training, rows, unseen, logistic=logistic, versions=versions)
    scored = [*versions, 'D5']
    policy = 'D5 uses D4 when sufficient, D0 otherwise'
    if history_sensors:
        scored.append('D5_14')
        policy += '. D5_14 applies the same rule to D4_14 and D0_14'
    summary = dict(
        method='data_centric', partition=partition, unseen=unseen, features=versions,
        training_pool=quality(training), policy=policy,
        primary='_to_'.join(PRIMARY), all=describe(rows, scored),
        groups={g: describe([r for r in rows if r['group'] == g], scored) for g in GROUPS},
        comparisons={f'{a}_to_{b}': paired_gain(rows, a, b) for a, b in comparisons},
    )
    if logistic:
        summary['model'] = LOGISTIC
        summary['logistic_minus_lightgbm'] = dict(
            reference_model=MODEL, rounds=ROUNDS,
            primary_gain_difference_ci=primary_gain_difference(training, rows, unseen),
        )
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    parser.add_argument('--timezone', required=True, help='Time zone used during preprocessing')
    parser.add_argument('--partition', choices=['validation', 'test'], default='validation')
    parser.add_argument('--unseen', action='store_true', help='Exclude each evaluated user from fitting')
    parser.add_argument('--logistic', action='store_true', help='L2 logistic sensitivity analysis (validation only)')
    parser.add_argument('--history-sensors', action='store_true',
                        help='Compare 7 and 14 days of history and omit one sensor at a time (validation only)')
    args = parser.parse_args()
    if (args.logistic or args.history_sensors) and args.partition == 'test':
        parser.error('--logistic and --history-sensors are validation-only')
    with args.csv.open(newline='') as stream:
        summary = evaluate(list(csv.DictReader(stream)), args.partition, args.unseen,
                           logistic=args.logistic, history_sensors=args.history_sensors)
    save_run(args, summary, None, summary.get('model', MODEL), None if args.logistic else ROUNDS)
    print(json.dumps(summary, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
