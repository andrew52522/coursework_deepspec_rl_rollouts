"""Reconcile new diagnostic outputs with the saved Mac audit and check legacy regression."""
import argparse
import csv
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path

from reconcile_saved_references import keyed


def compare(tables, reference, actual_file, ref_file, keys, counts, floats,
            names=None):
    actual = keyed(tables / actual_file, keys)
    saved = {}
    with (reference / ref_file).open(newline='') as stream:
        for source_row in csv.DictReader(stream):
            row = dict(source_row)
            if names:
                names(row)
            k = tuple(row[key] for key in keys)
            assert k not in saved
            saved[k] = row
    assert actual.keys() == saved.keys(), (actual_file, len(actual), len(saved))
    maximum = 0
    for k, row in actual.items():
        for field in counts:
            assert Decimal(row[field]) == Decimal(saved[k][field]), (actual_file, k, field)
        for field in floats:
            a, b = float(row[field]), float(saved[k][field])
            assert math.isclose(a, b, abs_tol=1e-9, rel_tol=1e-12), (actual_file, k, field, a, b)
            maximum = max(maximum, abs(a-b))
    return dict(output=actual_file, reference=ref_file, rows=len(actual),
                reference_sha256=hashlib.sha256((reference / ref_file).read_bytes()).hexdigest(),
                max_abs_float_difference=maximum)


def verify(report, legacy, reference):
    tables = report / 'tables'
    old = sorted((legacy / 'tables').glob('*.csv'))
    for path in old:
        assert path.read_bytes() == (tables / path.name).read_bytes(), path.name
    q = lambda s: s.replace('/', '_over_')

    def ess_keys(row):
        pair, level = row['family'].split()
        row.update(policy_pair=q(pair), level=level)

    results = [
        compare(tables,reference,'D01_reward_steps.csv','ds_sol2_advantages_100_steps.csv',
                ('run_id','local_step'),
                ['correct_answers','response_tokens','nonzero_advantage_answers','nonzero_advantage_tokens',
                 'optimizer_attempts','optimizer_applied','optimizer_skipped']+[f'groups_{k}_correct' for k in range(5)],
                ['strict_reward','mixed_group_fraction','nonzero_advantage_token_fraction']),
        compare(tables,reference,'D02_probe_states.csv','ds_15_fixed_probe_states.csv',
                ('run_id','probe_state'), ['questions','kl_positions'],
                ['nll_token_mean','nll_question_mean','kl_actor_to_ref','elapsed_wall_s'],
                names=lambda row:row.update(elapsed_wall_s=row['probe_elapsed_s'])),
        compare(tables,reference,'D03_ess_measurements.csv','ds_sol2_ess_all_measurements.csv',
                ('run_id','local_step','policy_pair','level','view','optimizer_attempt','minibatch'),
                ['N'], ['ESS','relative_ESS'], names=ess_keys),
        compare(tables,reference,'D04_acceptance_steps.csv','ds_sol2_acceptance_100_steps.csv',
                ('run_id','local_step'), ['proposed','accepted','verify'], ['acceptance','accepted_per_verify']),
    ]
    wins = keyed(tables / 'D01_reward_windows.csv', ('checkpoint','window'))
    acc = keyed(tables / 'D04_acceptance_checkpoints.csv', ('checkpoint',))
    values = {}
    for cp, reward, mixed, pooled, first in [('0',.5375,.51875,.654948,.631775),
                                             ('450',.871875,.20625,.654292,.582468)]:
        actual = wins[cp,'all10']
        assert Decimal(actual['strict_reward']) == Decimal(str(reward))
        assert Decimal(actual['mixed_group_fraction']) == Decimal(str(mixed))
        for key, number in [('pooled_acceptance',pooled),('first_acceptance',first)]:
            # Target anchors are given to four decimals in percentage points.
            assert math.isclose(float(acc[cp,][key]),number,abs_tol=5e-7,rel_tol=0)
        values[cp] = dict(reward=float(actual['strict_reward']),mixed=float(actual['mixed_group_fraction']),
                          **{k:float(acc[cp,][k]) for k in ('pooled_acceptance','first_acceptance')})
    print(json.dumps(dict(status='PASS', legacy_csv_byte_equal=len(old),
                          controls=values, comparisons=results, abs_tol=1e-9, rel_tol=1e-12),indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--legacy',type=Path,required=True)
    parser.add_argument('--reference',type=Path,required=True)
    args=parser.parse_args()
    verify(args.report,args.legacy,args.reference)
