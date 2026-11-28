"""Compare regenerated notebook tables with the existing Mac analysis references."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

from bundle_io import sha256_file

# Saved CSVs are unrounded. Allow floating-point sum/reduction order only.
REL_TOL = 1e-12
ABS_TOL = 1e-9


def keyed(path, key):
    result = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            value = tuple(row[field] for field in key)
            if value in result:
                raise ValueError(f"Duplicate key {value} in {path.name}")
            result[value] = row
    return result


def compare(actual, expected, tables, references, *, key, counts=(), floats=(), subset=None):
    rows, saved = keyed(tables / actual, key), keyed(references / expected, key)
    if subset is not None:
        rows = {k: r for k, r in rows.items() if subset(r)}
    assert rows.keys() == saved.keys(), (actual, sorted(rows.keys() ^ saved.keys()))
    max_abs_difference = 0.0
    for identity, observed in rows.items():
        for left, right in counts:
            a, b = observed[left], saved[identity][right]
            if a in ("", "N/A") or b in ("", "N/A"):
                assert a in ("", "N/A") and b in ("", "N/A"), (identity, left, a, b)
            else:
                assert float(a).is_integer() and float(b).is_integer() and int(float(a)) == int(float(b)), (identity, left, a, b)
        for left, right in floats:
            a, b = observed[left], saved[identity][right]
            if a in ("", "N/A") or b in ("", "N/A"):
                assert a in ("", "N/A") and b in ("", "N/A"), (identity, left, a, b)
            else:
                error = abs(float(a) - float(b))
                assert math.isclose(float(a), float(b), rel_tol=REL_TOL, abs_tol=ABS_TOL), (identity, left, a, b)
                max_abs_difference = max(max_abs_difference, error)
    output = Path("data", Path(actual).name) if actual.startswith("../data/") else Path("tables", actual)
    return {"output": output.as_posix(), "reference": expected, "reference_sha256": sha256_file(references / expected),
            "key": key, "matched_rows": len(rows), "count_columns": counts, "float_columns": floats,
            "max_abs_float_difference": max_abs_difference}


def reconcile(tables, references):
    ar_path = "analysis_20261124/tables/"
    rows = [
        compare("../data/steps.csv", "tables/all_steps.csv", tables, references, key=("run_id","step"),
                subset=lambda r: not r["run_id"].startswith("queue-theta"),
                floats=tuple((v,v) for v in ("timing_s/gen","timing_s/step","actor/kl_loss","actor/grad_norm","critic/rewards/mean"))),
        compare("01_run_totals.csv", "eda_outputs/runs.csv", tables, references, key=("run_id",),
                subset=lambda r: r["family"] in ("comparison_new", "comparison_old"),
                counts=(("response_tokens","tokens"), ("proposed","proposed"), ("accepted","accepted"), ("verify","verify")),
                floats=(("gen_s","gen_s"),("full_step_s","step_s"),("strict_reward","reward"),
                        ("throughput_tok_s","tps"),("acceptance","micro"))),
        compare("T06_budget_by_run.csv", ar_path+"06_run_metrics.csv", tables, references, key=("run_id",),
                subset=lambda r: r["family"] == "ar_repeats",
                counts=(("response_tokens","response_tokens"), ("answers","answers")),
                floats=(("gen_s","gen_s"),("full_step_s","full_grpo_steps_s"), ("throughput_tok_s","throughput_tok_s"),
                        ("initialization_s","initialization_s"),("command_wall_s","command_wall_s"))),
        compare("T04_ar_repeat_summary.csv", ar_path+"07_checkpoint_mean_sd_min_max.csv", tables, references,
                key=("checkpoint",), counts=(("n_runs","gen_s__count"),),
                floats=(("gen_step_mean","gen_s_per_step__mean"),("gen_step_sd","gen_s_per_step__std"),
                        ("throughput_mean","throughput_tok_s__mean"),("throughput_sd","throughput_tok_s__std"),
                        ("mean_length","mean_length__mean"))),
        compare("04_completion_example.csv", ar_path+"26_completion_seed42_step8.csv", tables, references,
                key=("checkpoint", "seed", "step"),
                floats=tuple((v,v) for v in ("engine_request_envelope_s","last1_completion_tail_s","last3_completion_tail_s"))),
        compare("T06_budget_by_run.csv", "tables/training_totals.csv", tables, references, key=("run_id",),
                subset=lambda r: r["family"] in ("training_grpo200", "training_grpo450"),
                counts=(("answers","answers"),("response_tokens","tokens"), ("proposed","proposed"),("accepted","accepted")),
                floats=(("gen_s","gen_time"),("full_step_s","total_step_time"),("strict_reward","strict_reward"),
                        ("command_wall_s","command_wall_s"))),
    ]
    return {"status": "PASS", "relative_tolerance": REL_TOL, "absolute_tolerance": ABS_TOL, "comparisons": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tables", type=Path, required=True)
    parser.add_argument("--references", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(reconcile(args.tables, args.references), ensure_ascii=False, indent=2))
