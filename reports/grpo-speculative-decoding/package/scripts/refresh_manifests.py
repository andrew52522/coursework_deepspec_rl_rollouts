"""Record merged coverage and refresh checksums of the staged report."""
import argparse
import csv
import json
from pathlib import Path

from bundle_io import read_jsonl, sha256_file


def refresh(root):
    data = root / 'data'

    def csv_rows(name):
        with (data / name).open(newline='') as stream:
            return list(csv.DictReader(stream))

    runs = csv_rows('runs.csv')
    steps = csv_rows('steps.csv')
    short = read_jsonl(data / 'responses.jsonl')
    ds_runs = read_jsonl(data / 'dspark/runs.jsonl')
    ds_steps = read_jsonl(data / 'dspark/steps.jsonl')
    ds_answers = read_jsonl(data / 'dspark/responses.jsonl')
    assert set(r['run_id'] for r in runs).isdisjoint(r['run_id'] for r in ds_runs)
    legacy_answers = sum(int(row['answers']) for row in steps)
    ds_answer_count = sum(row['native_batch']['answers'] for row in ds_steps)
    assert ds_answer_count == len(ds_answers)
    release = data / 'release.json'
    status = json.loads(release.read_text())
    status.pop('excluded_fifth_series',None)
    status.update({
        'source_contract':'2 (linked DSpark diagnostics)',
        'runs':len(runs)+len(ds_runs), 'native_steps':len(steps)+len(ds_steps),
        'all_series_answer_count':legacy_answers+ds_answer_count,
        'individual_short_responses':len(short)+len(ds_answers),
        'dspark_runs':len(ds_runs),'dspark_steps':len(ds_steps),'dspark_responses':len(ds_answers),
    })
    assert tuple(status[k] for k in ('runs','native_steps','all_series_answer_count','individual_short_responses')) == (55,1180,75520,33920)
    release.write_text(json.dumps(status,indent=2)+'\n')
    provenance = data / 'provenance.json'
    trace = json.loads(provenance.read_text())
    trace['linked_dspark'] = {
        'provenance': 'data/dspark/provenance.json',
        'sha256': sha256_file(data / 'dspark/provenance.json'),
        'registration': 'scripts/refresh_manifests.py derives combined coverage and updates the manifest',
    }
    provenance.write_text(json.dumps(trace,ensure_ascii=False,indent=2)+'\n')


    def write_manifest(folder, file):
        paths = [p for p in folder.rglob('*') if p.is_file() and p != file and
                 '.DS_Store' != p.name and not ({'__pycache__','.venv','.ipynb_checkpoints'} & set(p.parts))]
        file.write_text(''.join(f'{sha256_file(p)}  {p.relative_to(root).as_posix()}\n' for p in sorted(paths)))

    write_manifest(data, data/'manifest.sha256')
    write_manifest(root, root/'manifest.sha256')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    refresh(parser.parse_args().root)
