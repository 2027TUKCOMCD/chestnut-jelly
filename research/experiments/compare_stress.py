"""Paired comparison of recent self-reports with and without wearable observations."""
import argparse
import csv
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import mean
from typing import TypedDict

import lightgbm as lgb
import numpy as np

from research.baseline.eval_utils import (
    apply_convex_blend,
    binary_log_loss,
    exact_signflip_p,
    honest_temporal_split,
    mean_log_loss,
    predict_subject_prior,
    select_convex_blend_weight,
    subject_cluster_bootstrap_ci,
    subject_prior_shrinkage,
)
from research.baseline.features import SENSORS, daily_index, feature_names, features

MODEL = dict(objective='binary', num_leaves=7, learning_rate=0.03, num_threads=1,
             verbosity=-1, seed=2026)
ROUNDS = 100
GROUPS = ('sufficient', 'consecutive_gap', 'limited')


def history_probability(labels, user, day, days=7):
    history = [labels.get((user, day - timedelta(days=n))) for n in range(1, days + 1)]
    observed = [x for x in history if x is not None]
    return (sum(observed) + 2.5) / (len(observed) + 5)


def watch_group(index, user, day):
    # Both streams are present in both datasets. Recorded zero steps count as observed.
    paired = []
    for lag in range(6):
        values = index.get((user, day - timedelta(days=lag)), {})
        paired.append('steps' in values and 'heart_rate' in values)
    if paired[0] and sum(paired) >= 3:
        return 'sufficient'
    if not any(paired[:2]):
        return 'consecutive_gap'
    return 'limited'


def prepare(rows, partition, sensors, *, include_history14=False):
    if partition not in ('validation', 'test'):
        raise ValueError('Unknown partition')
    index = daily_index(rows)
    labeled = [r for r in rows if r['stress'] not in ('', None)]
    if not labeled or any(str(r['stress']) not in ('0', '1') for r in labeled):
        raise ValueError('Expected normalized binary stress labels')
    development, test = honest_temporal_split(labeled)
    training, validation = honest_temporal_split(development, holdout=0.25)
    evaluation = validation if partition == 'validation' else test
    if not evaluation:
        raise ValueError('No evaluable rows')
    # Only past responses may enter history. The test tail stays out of development.
    labels = {(r['user_id'], date.fromisoformat(r['day'])): int(r['stress'])
              for r in (development if partition == 'validation' else labeled)}
    names = feature_names(sensors)
    for r in training + evaluation:
        user, day = r['user_id'], date.fromisoformat(r['day'])
        r['label'] = labels[user, day]
        r['history'] = history_probability(labels, user, day)
        if include_history14:
            r['history_14'] = history_probability(labels, user, day, days=14)
        r['group'] = watch_group(index, user, day)
        r.update(zip(names, features(index, user, day, sensors), strict=True))

    return training, evaluation


def folds(training, evaluation, unseen):
    groups = sorted({r['user_id'] for r in evaluation}) if unseen else [None]
    for user in groups:
        available = [r for r in training if r['user_id'] != user]
        held = [r for r in evaluation if user is None or r['user_id'] == user]
        yield available, held


def model_inputs(training, evaluation, names):
    y = np.array([r['label'] for r in training])
    if np.unique(y).size < 2:
        raise ValueError('Both classes are required for training')

    def matrix(rows):
        return np.array([[r[k] for k in names] for r in rows], dtype=float)

    return matrix(training), y, matrix(evaluation)


def fit_predict(training, evaluation, names):
    x, y, held = model_inputs(training, evaluation, names)
    data = lgb.Dataset(x, label=y, feature_name=names)
    model = lgb.train(MODEL, data, num_boost_round=ROUNDS)
    return model.predict(held, num_threads=1)


def compare(rows, partition='validation', unseen=False, *, include_sleep=True, sensors=None):
    if sensors is None:
        sensors = SENSORS if include_sleep else ('steps', 'heart_rate')
    training, evaluation = prepare(rows, partition, sensors)
    watch = ['history', *feature_names(sensors)]

    def gated(rows, base, predictions):
        return [p if r['group'] == 'sufficient' else h for r, h, p in zip(rows, base, predictions, strict=True)]

    results = []
    weights = []
    for available, held in folds(training, evaluation, unseen):
        inner, tune = honest_temporal_split(available, holdout=0.25)
        truth = [r['label'] for r in tune]
        history = [r['history'] for r in tune]
        history_model = fit_predict(inner, tune, ['history'])
        hist_weight, _ = select_convex_blend_weight(truth, history, history_model)
        tune_base = apply_convex_blend(history, history_model, hist_weight)
        watch_model = fit_predict(inner, tune, watch)
        weight, _ = select_convex_blend_weight(truth, tune_base, gated(tune, tune_base, watch_model))
        weights.append(dict(history=hist_weight, watch=weight))

        baseline = apply_convex_blend([r['history'] for r in held],
                                      fit_predict(available, held, ['history']), hist_weight)
        ungated = apply_convex_blend(baseline, fit_predict(available, held, watch), weight)
        priors, global_prior = subject_prior_shrinkage(available, 'stress')
        personal = predict_subject_prior(held, priors, global_prior)
        for r, base, raw, candidate, prior in zip(held, baseline, ungated, gated(held, baseline, ungated), personal, strict=True):
            results.append(dict(user_id=r['user_id'], day=r['day'], target='stress', label=r['label'],
                                group=r['group'], baseline=base, candidate=candidate,
                                ungated=raw, B0=global_prior, B0p=prior, weight=weight))
    return results, weights


def paired_gain(rows, reference, candidate):
    by_user = defaultdict(list)
    for r in rows:
        a, b = binary_log_loss([r['label']] * 2, [r[reference], r[candidate]])
        by_user[r['user_id']].append(a - b)
    means = [mean(g) for g in by_user.values()]
    return dict(gain_ci=subject_cluster_bootstrap_ci(by_user),
                improved_users=sum(x > 1e-12 for x in means), users=len(means),
                signflip_p=exact_signflip_p(means) if len(means) <= 20 else None)


def metrics(rows):
    if not rows:
        return {'n': 0, 'watch_used_days': 0, 'watch_used_fraction': None}
    y = [r['label'] for r in rows]
    losses = {k: mean_log_loss(y, [r[k] for r in rows]) for k in ('B0', 'B0p', 'baseline', 'ungated', 'candidate')}
    used = sum(r['group'] == 'sufficient' and r['weight'] > 0 for r in rows)
    return dict(n=len(rows), **losses, watch_used_days=used, watch_used_fraction=used / len(rows),
                **paired_gain(rows, 'baseline', 'candidate'))


def sleep_comparison(full, common):
    paired_fields = ('user_id', 'day', 'label', 'group', 'baseline')
    for row, other in zip(full, common, strict=True):
        if any(row[key] != other[key] for key in paired_fields):
            raise ValueError('Sleep comparison requires identical evaluation days, targets, groups and baseline')
        row['without_sleep'] = other['candidate']
    labels = [r['label'] for r in full]
    return dict(n=len(full), without_sleep=mean_log_loss(labels, [r['without_sleep'] for r in full]),
                with_sleep=mean_log_loss(labels, [r['candidate'] for r in full]),
                **paired_gain(full, 'without_sleep', 'candidate'))


class GroupMetrics(TypedDict):
    days: int
    gain: float
    baseline: float
    candidate: float
    eligible_days: int
    used_days: int


class UserMetrics(GroupMetrics):
    mean_observed_hours: float | None
    days_with_heart: int
    days_with_sleep: int


def explore(data, rows, unseen=False):
    """Descriptive validation comparisons. Keep the same paired-observation gate."""
    source = {(r['user_id'], r['day']): r for r in data}
    by_user = defaultdict(list)
    quality = defaultdict(list)
    for row in rows:
        by_user[row['user_id']].append(row)
        raw = source[row['user_id'], row['day']]
        hours, samples = raw.get('heart_hours'), raw.get('heart_samples')
        if hours and samples and int(hours) > 0:
            quality['hours_12_plus' if int(hours) >= 12 else 'hours_under_12'].append(row)
            dense = int(samples) / int(hours) >= 60
            quality['samples_per_hour_60_plus' if dense else 'samples_per_hour_under_60'].append(row)
        else:
            quality['unknown_coverage'].append(row)

    def describe(group) -> GroupMetrics:
        labels = [r['label'] for r in group]
        base = mean_log_loss(labels, [r['baseline'] for r in group])
        candidate = mean_log_loss(labels, [r['candidate'] for r in group])
        return dict(days=len(group), gain=base - candidate, baseline=base, candidate=candidate,
                    eligible_days=sum(r['group'] == 'sufficient' for r in group),
                    used_days=sum(r['group'] == 'sufficient' and r['weight'] > 0 for r in group))

    individual: dict[str, UserMetrics] = {}
    for user, group in by_user.items():
        records = [source[user, r['day']] for r in group]
        coverage = [int(r['heart_hours']) for r in records if r.get('heart_hours')]
        individual[user] = dict(**describe(group),
                                mean_observed_hours=mean(coverage) if coverage else None,
                                days_with_heart=len(coverage),
                                days_with_sleep=sum(r['sleep_minutes'] not in ('', None) for r in records))

    profiles = {}
    for key, sign in [('improved', 1), ('worse', -1)]:
        subset = [r for r in individual.values() if sign * r['gain'] > 1e-12]
        hours = [r['mean_observed_hours'] for r in subset if r['mean_observed_hours'] is not None]
        if subset:
            profiles[key] = dict(users=len(subset), mean_observed_hours=mean(hours) if hours else None,
                                 mean_gain=mean(r['gain'] for r in subset),
                                 mean_eligible_fraction=mean(r['eligible_days'] / r['days'] for r in subset))
    sensors = {}
    for sensor in SENSORS:
        if all(source[r['user_id'], r['day']][sensor] in ('', None) for r in rows):
            continue
        single, weights = compare(data, unseen=unseen, sensors=(sensor,))
        for full, other in zip(rows, single, strict=True):
            if any(full[k] != other[k] for k in ('day', 'user_id', 'label', 'group', 'baseline')):
                raise ValueError('Sensor analysis requires identical paired validation rows')
        sensors[sensor] = dict(**describe(single), **paired_gain(single, 'baseline', 'candidate'),
                               weights=weights)
    return dict(single_sensor=sensors, profiles=profiles, quality={k: describe(v) for k, v in quality.items()},
                improved=sum(r['gain'] > 1e-12 for r in individual.values()),
                unchanged=sum(abs(r['gain']) <= 1e-12 for r in individual.values()),
                worse=sum(r['gain'] < -1e-12 for r in individual.values())), individual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    parser.add_argument('--partition', choices=['validation', 'test'], default='validation')
    parser.add_argument('--unseen', action='store_true', help='Hold each evaluated user out of model fitting')
    parser.add_argument('--compare-sleep', action='store_true', help='Also fit a steps and heart-rate model on the same splits')
    parser.add_argument('--predictions', type=Path, help='Private paired predictions for plotting')
    parser.add_argument('--explore', action='store_true', help='Sensor, user and quality analyses on validation only')
    parser.add_argument('--timezone', help='Time zone assumption used to prepare this input')
    args = parser.parse_args()
    if args.explore and args.partition != 'validation':
        parser.error('--explore is limited to validation')
    with args.csv.open(newline='') as stream:
        data = list(csv.DictReader(stream))
    rows, weights = compare(data, args.partition, args.unseen)
    overall = metrics(rows)
    summary = dict(partition=args.partition, unseen=args.unseen, weights=weights, all=overall,
                   eligible_fraction=sum(r['group'] == 'sufficient' for r in rows) / len(rows),
                   watch_used_fraction=overall['watch_used_fraction'],
                   groups={g: metrics([r for r in rows if r['group'] == g]) for g in GROUPS})
    if args.compare_sleep:
        common, common_weights = compare(data, args.partition, args.unseen, include_sleep=False)
        summary['sleep_comparison'] = dict(**sleep_comparison(rows, common), without_sleep_weights=common_weights)
    from research.experiments.run_log import save_run
    private = None
    if args.explore:
        summary['exploration'], private = explore(data, rows, args.unseen)
    save_run(args, summary, private, MODEL, ROUNDS)
    print(json.dumps(summary, indent=2))
    if args.predictions:
        with args.predictions.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)


if __name__ == '__main__':
    main()
