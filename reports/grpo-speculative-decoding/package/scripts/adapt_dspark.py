"""Verify the accepted local DSpark sources and stage lossless diagnostic records."""
import argparse
import csv
from itertools import groupby
import json
from pathlib import Path
import re
import math

from bundle_io import read_jsonl, sha256_file


def index(rows, *fields):
    result = {tuple(row[field] for field in fields): row for row in rows}
    assert len(result) == len(rows), fields
    return result


def adapt(workspace, dest):
    export = workspace / "new_ar_dspark_20261124/ar_dspark_test160_20261124"
    checks = workspace / "analysis_20261124"
    manifest_path = export / 'manifest.json'
    manifest = {row['path']: row['sha256'] for row in json.loads(manifest_path.read_text())['files']}
    origins = {}
    mapping = {}

    def read(path, kind='json'):
        path = Path(path)
        file = path if path.is_absolute() else export / path
        key = file.relative_to(workspace).as_posix()
        digest = sha256_file(file)
        if file.is_relative_to(export):
            relative = file.relative_to(export).as_posix()
            assert manifest[relative] == digest, relative
        origins[key] = digest
        if kind == 'jsonl':
            return read_jsonl(file)
        if kind == 'csv':
            with file.open(newline='') as stream:
                return list(csv.DictReader(stream))
        return json.loads(file.read_bytes())

    dest.mkdir(parents=True, exist_ok=False)

    def write(name, value, inputs, locator, omitted='None'):
        file = dest / name
        with file.open('w', encoding='utf-8') as out:
            if file.suffix == '.jsonl':
                for row in value:
                    out.write(json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n')
            else:
                json.dump(value, out, ensure_ascii=False, allow_nan=False, indent=2)
                out.write('\n')
        mapping[name] = {'inputs': sorted(inputs), 'locator': locator, 'omitted': omitted}

    review = Path('provenance/reviews/dspark/run_registry.csv')
    registry = read(review, 'csv')
    local = {r['run_id']: r for r in read('run_registry.csv', 'csv') if r['family'] == 'dspark'}
    cross = read(checks / 'dspark_final_source_check/run_registry.csv', 'csv')
    assert set(local) == {r['run_id'] for r in registry} == {r['run_id'] for r in cross}
    assert sorted(int(r['checkpoint_step']) for r in registry) == list(range(0, 451, 50))
    panel_path = Path('common/test160/manifest.json')
    panel = read(panel_path)
    panel_sha = sha256_file(export / panel_path)
    question_map = index(panel['records'], 'batch', 'question')
    run_sources = {'run_registry.csv', review.as_posix(), panel_path.as_posix()}
    inputs = {name: set() for name in ['steps', 'responses', 'probes','pre_ess','rank_ess','optimizer_ranks',
                                      'ppo_receipts','timers','overhead']}
    output = {name: [] for name in inputs}
    runs = []
    for row in registry:
        run_id = row['run_id']
        release = local[run_id]
        checkpoint = int(row['checkpoint_step'])
        assert row['status'] == release['status'] == 'PASS' and int(release['initial_checkpoint']) == checkpoint
        assert release['source_attempt'] == row['attempt']
        base = Path(release['run_path'])
        config = read(base / 'config_evidence.json')
        assert sha256_file(export / base / config['config_file']) == config['config_sha256']
        cfg = (base / config['config_file']).as_posix()
        assert manifest[cfg] == config['config_sha256']
        origins[(export / cfg).relative_to(workspace).as_posix()] = config['config_sha256']
        receipt = read(base / 'accepted_review_validation.json')
        source_panel = read(base / 'e2e_manifest.json')
        assert source_panel == panel and config['question_manifest_sha256'] == panel_sha
        assert config['fresh_optimizer_scheduler_by_launch_path'] and config['resume_mode'] == 'disable'
        assert int(row['seed']) == int(row['dataset_seed']) == config['dataset_seed'] == config['rollout_seed'] == 42
        assert receipt['status'] == 'PASS'
        run_sources |= {str(base / name) for name in ('config_evidence.json','accepted_review_validation.json','e2e_manifest.json')} | {cfg}
        runs.append({'run_id': run_id, 'family': 'dspark_diagnostics', 'checkpoint': checkpoint, 'seed': 42,
                     'dataset_seed': 42, 'panel_id': panel['panel_parquet_sha256'], 'question_manifest_sha256': panel_sha,
                     'checkpoint_key': 'base_theta0' if checkpoint == 0 else f'grpo450_theta{checkpoint}_new',
                     'status': receipt['status'], 'recorded_answers': receipt['answers'],
                     'recorded_response_tokens': receipt['response_tokens'], 'recorded_probe_states': receipt['probe_states'],
                     'recorded_attempts': receipt['optimizer_attempts'], 'recorded_applied': receipt['optimizer_applied'],
                     'recorded_skipped': receipt['optimizer_skipped'], 'config_sha256': config['config_sha256'],
                     **{k: config[k] for k in ('resume_mode','fresh_optimizer_scheduler_by_launch_path',
                                                'optimizer','scheduler','train_batch_size','n','steps','data_max_response_length')}})

        def take(table, name, kind='jsonl'):
            path = base / name
            inputs[table].add(path.as_posix())
            return read(path, kind)

        steps = take('steps', 'steps.jsonl')
        batches = index(take('steps','batch.jsonl'), 'local_step')
        raw = index(take('responses','measurement/responses.jsonl'), 'trajectory_key')
        diagnostic = index(take('responses','responses.jsonl'), 'response_key')
        assert raw.keys() == diagnostic.keys() and len(raw) == receipt['answers']
        for step in steps:
            s = step['local_step']
            batch = batches[s,]
            metrics = {}
            for key, value in step['metrics'].items():
                if isinstance(value, str):
                    match = re.fullmatch(r'np\.(?:int|float)\d+\((.+)\)', value)
                    value = float(match[1] if match else value)
                metrics[key] = value if value is None or math.isfinite(value) else None
            output['steps'].append({'run_id': run_id, 'checkpoint': checkpoint, 'local_step': s,
                                    'native_batch': {k: batch[k] for k in ('groups','answers','reward_histogram',
                                                             'mixed_groups','nonzero_advantage_answers')}, 'metrics': metrics})
            e2e = take('responses', f'e2e/batch_{s}.json', 'json')
            assert len(e2e['records']) == 64
            for answer in e2e['records']:
                key = answer['key']
                d, m = diagnostic[key,], raw[key,]
                pos = d['dispatch_position']
                assert d['run_id'] == run_id and d['local_step'] == s == m['step'] and not m['is_padding']
                question = question_map[s,pos]
                assert d['question_id'] == question['source_id'] and d['dataset_index'] == question['dataset_index'] == m['dataset_index']
                assert d['uid'] == m['uid'] == answer['uid'] and d['response_index'] == m['session_id']
                assert d['reward'] == answer['reward'] and d['reward'] in (0,1)
                ids = m['response_token_ids']
                assert ids == answer['response_ids'] == m['backend']['backend_response_token_ids']
                mask = answer['response_mask']
                mask_rle = [[v, len(list(g))] for v,g in groupby(mask)]
                assert mask_rle == [pair for pair in d['response_mask_rle'] if pair[1]]
                vals = [a for a, bit in zip(answer['advantages'], mask, strict=True) if bit]
                assert len(vals) == len(ids) == m['response_length'] and bool(any(vals)) == d['nonzero_advantage']
                if d['advantage_valid_tokens'] is not None:
                    assert vals == d['advantage_valid_tokens']
                else:
                    assert all(v == d['advantage_scalar'] for v in vals)
                output['responses'].append({'run_id': run_id, 'checkpoint': checkpoint, 'local_step': s,
                     'response_key': key, 'group_key': f'{run_id}/step/{s}/question/{pos}', 'native_uid': d['uid'],
                     'question_id': d['question_id'], 'response_index': d['response_index'], 'reward': d['reward'],
                     'length': len(ids), 'response_mask_rle': d['response_mask_rle'],
                     'valid_advantage_rle': [[v, len(list(g))] for v,g in groupby(vals)],
                     'finish_reason': answer['finish_reason'], 'stop_reason': answer['stop_reason']})
        output['probes'].extend(take('probes','probe.jsonl'))
        for table, names in {
            'pre_ess':['pre_update_ess.jsonl'], 'rank_ess':['ppo_ess_rank0.jsonl','ppo_ess_rank1.jsonl'],
            'optimizer_ranks':['optimizer_rank0.jsonl','optimizer_rank1.jsonl'], 'overhead':['overhead.jsonl'],
        }.items():
            for name in names:
                output[table].extend(take(table, name))
        inputs['ppo_receipts'].add(str(base/'accepted_review_validation.json'))
        output['ppo_receipts'].extend(dict(record, run_id=run_id) for record in receipt['global_ppo_ess'])
        driver = take('timers','driver_wall.json','json')
        init = take('timers','e2e/initialization.json','json')
        timings = receipt['timing']
        assert driver['training_command_wall_s'] == float(row['training_command_wall_s']) == timings['training_command_wall_s']
        assert init['wall_s'] == timings['initialization_parent_s']
        assert math.isclose(init['wall_s'], (init['end_ns']-init['start_ns'])/1e9, abs_tol=1e-9)
        inputs['timers'].add(str(base/'accepted_review_validation.json'))
        output['timers'].append({'run_id':run_id,'checkpoint':checkpoint,'initialization_s':init['wall_s'],
                                 **driver,'measured_setup_export':timings['measured_setup_export']})

    write('runs.jsonl', runs, run_sources, 'run_id; 10 accepted direct review entries',
          'Original server paths and remaining config fields.')
    locators = {'steps':'run_id, local_step; native metric names retained', 'responses':'run_id, local_step, response_key; mask and valid advantage RLE',
                'probes':'run_id, local_step including 0; per_question position/value pairs retained',
                'pre_ess':'run_id, local_step, policy_pair, level, view', 'rank_ess':'run_id, local_step, minibatch, optimizer_attempt, rank, view',
                'optimizer_ranks':'run_id, local_step, minibatch, optimizer_attempt, rank',
                'ppo_receipts':'run_id, local_step, minibatch, optimizer_attempt, view; accepted global reference for verification',
                'timers':'run_id; wall seconds from direct receipts', 'overhead':'run_id, local_step, component; wall seconds'}
    omitted = {'responses':'Raw text, IDs, log-probs, padding advantages and redundant summaries; lengths preserve stored EOS.',
               'steps':'NumPy scalar wrappers parsed, nonfinite values become null; batch counts retained.'}
    for name, records in output.items():
        write(f'{name}.jsonl', records, inputs[name], locators[name], omitted.get(name,'None'))
    metric = 'provenance/accepted_dspark/metric_definitions.json'
    write('metric_definitions.json', read(metric), [metric], 'versioned definitions')
    audit = checks/'dspark_loss_integrity_audit/DSPARK_LOSS_INTEGRITY_AUDIT.md'
    evidence = [audit, checks/'dspark_loss_integrity_audit/evidence.json',
                checks/'dspark_final_source_check/reproduce_dspark_tables.py',
                checks/'01_ar_repeats.ipynb']
    for path in evidence:
        origins[path.relative_to(workspace).as_posix()] = sha256_file(path)
    write('provenance.json', {
        'export_manifest_sha256':sha256_file(manifest_path),'paths_relative_to':'original Mac workspace',
        'transform_script':'scripts/adapt_dspark.py','transform_sha256':sha256_file(Path(__file__)),
        'source_files':dict(sorted(origins.items())), 'outputs':mapping,
        'units':'Native timing_s and wall_s in seconds, timestamp_ns as saved in ns; probe NLL in nats/token, fixed KL in nats; weights and ESS/N unitless.',
        'audit_scope':'Native actor/pg_loss verified in the pinned loss audit. Mislabelled sidecar scalar and replay tensors are omitted.',
    }, [], 'file hashes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    adapt(args.workspace.resolve(), args.output)
