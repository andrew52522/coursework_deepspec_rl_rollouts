"""Verify a SOL6.2 ZIP and convert source records to the portable notebook contract."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

import yaml

from bundle_io import inside, read_jsonl, sha256_file

CLOCK_FIELDS = ("boot_id", "clock", "monotonic_offset_ns")
CHECKPOINT_KEYS = {
    ("GRPO200", 0): "base_theta0",
    ("GRPO450", 0): "base_theta0",
    ("GRPO200", 200): "grpo200_theta200_old",
    ("GRPO450", 200): "grpo450_theta200_new",
    ("GRPO450", 450): "grpo450_theta450",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def compact(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def clock_id(clock):
    return hashlib.sha256(compact([clock[field] for field in CLOCK_FIELDS]).encode()).hexdigest()


def manifest(root, dest, names):
    dest.write_text("".join(f"{sha256_file(root / rel)}  {rel}\n" for rel in sorted(names)), encoding="utf-8")


def adapt(source, output, archive_hash):
    output = output.resolve()
    data = output / "data"
    if data.exists() and any(data.iterdir()):
        raise FileExistsError(f"Choose an output with an empty data directory: {data}")
    data.mkdir(parents=True, exist_ok=True)
    provenance = {}

    def record(name, inputs, locator, transform, removed, units):
        provenance[f"data/{name}"] = {
            "inputs": [{"path": path, "sha256": sha256_file(source / path)} for path in sorted(set(inputs))],
            "locator": locator, "mapping": transform, "omitted_fields": removed, "units": units,
        }

    def write_json(name, value):
        (data / name).write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")

    def write_csv(name, rows):
        fields = list(dict.fromkeys(key for row in rows for key in row))
        with (data / name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def write_jsonl(name, rows):
        with (data / name).open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(compact(row) + "\n")

    registry = "records/runs.jsonl"
    run_records = read_jsonl(source / registry)
    panels_file = "records/panels.json"
    panels = read_json(source / panels_file)
    runs = {row["run_id"]: row for row in run_records}
    write_csv("runs.csv", [
        {"run_id": row["run_id"], "family": "ar_repeats" if row["family"] == "ar" else row["family"],
         "method": row["method"], "checkpoint": row["checkpoint_step"], "seed": row["seed"],
         "panel_id": row["panel_sha256"], "checkpoint_key": CHECKPOINT_KEYS[row["checkpoint_lineage"], row["checkpoint_step"]],
         "status": row["status"]} for row in run_records
    ])
    record("runs.csv", [registry], "run_id", "Rename ar → ar_repeats, use checkpoint step and lineage.",
           "Attempt paths, nested receipts and redundant registry metadata.", "checkpoint in outer steps")

    steps_path = "records/steps.jsonl"
    step_records = read_jsonl(source / steps_path)
    write_csv("steps.csv", [
        {"run_id": row["run_id"], "step": row["local_step"], "answers": row["batch_audit"]["answers"],
         "response_tokens": row["batch_audit"]["tokens"], **row["metrics"]} for row in step_records
    ])
    record("steps.csv", [steps_path], "(run_id, local_step)", "Copy every numeric native metric without rounding. Counts come from batch_audit.answers/tokens.",
           "Raw logged lines, scalar literal spellings, measurement event stamps, other audit metadata.",
           "timing_s/* in seconds, timing_per_token_ms/* in ms/token, response_tokens counts stored IDs, counts and fractions retain native semantics")

    old_path = "records/old_reward_format.jsonl"
    old_parse = {row["answer_key"]: row for row in read_jsonl(source / old_path)}
    responses_path = "records/responses.jsonl"
    response_records = read_jsonl(source / responses_path)
    responses = {row["answer_key"]: row for row in response_records}
    response_rows = []
    for row in response_records:
        parse = old_parse.get(row["answer_key"])
        mask = row["response_mask"]
        response_rows.append({
            "run_id": row["run_id"], "step": row["local_step"], "response_key": row["native_response_key"],
            "group_key": row["group_key"], "question_id": row["question_id"],
            "length": len(row["response_token_ids"]), "reward": row["reward"], "finish_reason": row["finish_reason"],
            "stop_reason": row["stop_reason"], "eos_id": row["eos_id"], "pad_id": row["pad_id"],
            "response_mask": mask, "loss_mask_tokens": sum(end - start for start, end in mask["one_intervals"]),
            "strict_parse_status": (None if parse is None else "strict_unparsed" if parse["strict_unparsed"]
                                    else "parsed_wrong" if parse["parsed_wrong"] else "strict_correct"),
        })
    write_jsonl("responses.jsonl", response_rows)
    record("responses.jsonl", [responses_path, old_path], "(run_id, step, response_key); old format via source answer_key",
           "Count stored response_token_ids with original EOS convention. Keep exact mask width and half-open one intervals. Transfer archived parser labels.",
           "Generated texts, token-ID arrays, checkpoint target version, dispatch fields, original backend IDs, parser answer and ground truth.",
           "length counts returned IDs; loss_mask_tokens counts ones of archived mask. Stored mask extent is distinct from output cap. Reward is binary.")

    requests_path = "records/f6_requests.jsonl"
    request_rows, clock_inputs = [], []
    for row in read_jsonl(source / requests_path):
        run_id = row["run_id"]
        series_path = runs[run_id]["series_receipt"]
        phase_path = f"records/ar_telemetry/{run_id}/phases.jsonl"
        clock_inputs.extend((series_path, phase_path))
        series = read_json(source / series_path)
        reference = clock_id(series["clock_domain"])
        request = clock_id(row["clock_domain"])
        reward = clock_id(row["reward_clock_domain"])
        answer = responses[row["answer_key"]]
        assert run_id == answer["run_id"] and row["local_step"] == answer["local_step"]
        assert row["response_key"] == answer["native_response_key"] and row["question_id"] == answer["question_id"]
        assert row["response_tokens"] == answer["response_length_tokens"]
        assert request == reference == reward
        start, end = row["timestamp_ns"], row["end_ns"]
        assert type(start) is int and type(end) is int and end-start == row["duration_ns"]
        request_rows.append({
            "run_id": run_id, "step": row["local_step"], "response_key": row["response_key"],
            "start_ns": start, "end_ns": end, "clock_domain_id": request, "reference_clock_domain_id": reference,
        })
    assert len(request_rows) == 192
    write_csv("requests.csv", request_rows)
    record("requests.csv", [requests_path, responses_path, *clock_inputs],
           "(run_id, local_step, response_key), raw join via answer_key",
           "Keep exact integer engine timestamps; domain ID is SHA256 of compact JSON list [boot_id, clock, monotonic_offset_ns] compared against trainer and reward. Source verifier checks dispatch and UTC anchor.",
           "UTC estimates, host identifiers, reward spans, request IDs and repeated labels.", "monotonic ns integers")

    timer_rows = []

    def timer(run_id, kind, value, path, boundary, step=None):
        timer_rows.append({"run_id": run_id, "kind": kind, "step": step, "wall_s": value,
                           "verified": value is not None, "source_id": path, "boundary": boundary})

    timer_inputs = [steps_path, registry]
    settings_rows, settings_inputs = [], [registry, panels_file]
    for row in run_records:
        run_id = row["run_id"]
        init_path = row["initialization_receipt"]
        init = read_json(source / init_path)
        assert math.isclose(init["wall_s"], (init["end_ns"] - init["start_ns"]) / 10**9, abs_tol=1e-9)
        timer(run_id, "initialization", init["wall_s"], init_path, init["boundary"])
        timer_inputs.append(init_path)
        command_path = row["command_receipt"]
        if command_path:
            command = read_json(source / command_path)
            timer(run_id, "command", command["command_wall_s"], command_path, command["scope"])
            timer_inputs.append(command_path)
        else:
            timer(run_id, "command", None, registry, "No separate AR command-wall receipt")
        series_path = row["series_receipt"]
        series = read_json(source / series_path)
        timer(run_id, "fit_series", series["series_wall_s"], series_path, "Instrumented series start/end")
        timer_inputs.append(series_path)

        config, hardware, prepared, runtime = [row[field] for field in
            ("effective_config", "hardware_receipt", "prepared_receipt", "runtime_receipt")]
        assert sha256_file(source / config) == row["config_sha256"]
        cfg = yaml.safe_load((source / config).read_text(encoding="utf-8"))
        meta = read_json(source / prepared)
        devices = read_json(source / hardware)["gpus"]
        assert len({gpu["rank"] for gpu in devices}) == len(devices)
        refs = cfg["actor_rollout_ref"]
        rollout, actor = refs["rollout"], refs["actor"]
        optim = actor["optim"]
        specifications = meta.get("speculative_config") or {}
        panel_record = panels[row["panel_sha256"]]
        panel = panel_record["metadata"]
        config_evidence = str(Path(config).with_name("config_evidence.json"))
        fresh = None
        if (source / config_evidence).is_file():
            fresh = read_json(source / config_evidence).get("fresh_optimizer_scheduler_by_launch_path")
            settings_inputs.append(config_evidence)
        model = refs["model"]
        resume = cfg["trainer"].get("resume_mode")
        fsdp = actor["fsdp_config"]
        draft = meta["models"].get("draft", {})
        settings_rows.append({
            "run_id": run_id, "runner": row["runner"], "python_training": read_json(source / runtime)["python"],
            "panel_split": panel_record["source_split"], "dataset_shuffle": cfg["data"].get("shuffle"),
            "actor_strategy": actor.get("strategy"), "actor_fsdp_size": fsdp.get("fsdp_size"),
            "rollout_tp": rollout.get("tensor_model_parallel_size"), "rollout_dp": rollout.get("data_parallel_size"),
            "precision_rollout": rollout.get("dtype"), "configured_reduction_dtype": (fsdp.get("mixed_precision") or {}).get("reduce_dtype"),
            "actor_revision": meta["models"]["target"].get("revision"),
            "draft_model_asset": Path(specifications["model"]).name if specifications.get("model") else None,
            "draft_revision": draft.get("revision"),
            "draft_config_sha256": draft.get("config_sha256"),
            "torch_training": meta["versions"].get("torch"), "vllm_training": meta["versions"].get("vllm"),
            "gpu_model": " / ".join(sorted({gpu["gpu"] for gpu in devices})), "gpu_count": len(devices),
            "temperature": rollout.get("temperature"), "top_p": rollout.get("top_p"), "top_k": rollout.get("top_k"),
            "max_prompt_length": cfg["data"].get("max_prompt_length"),
            "max_response_length": cfg["data"].get("max_response_length"),
            "questions_per_step": cfg["data"].get("train_batch_size"), "answers_per_question": rollout.get("n"),
            "proposal_budget": specifications.get("num_speculative_tokens"),
            "precision_actor": actor["fsdp_config"].get("model_dtype"),
            "actor_param_offload": actor["fsdp_config"].get("param_offload"),
            "optimizer_offload": actor["fsdp_config"].get("optimizer_offload"),
            "reference_offload": refs["ref"]["fsdp_config"].get("param_offload"), "fresh_optimizer": fresh,
            "actor_lr": optim.get("lr"), "kl_coefficient": actor.get("kl_loss_coef"), "resume_mode": resume,
            "adam_beta1": (optim.get("betas") or [None, None])[0], "adam_beta2": (optim.get("betas") or [None, None])[1],
            "actor_model_asset": Path(model["path"]).name if model.get("path") else None,
            "tokenizer_asset": Path(model["tokenizer_path"]).name if model.get("tokenizer_path") else None,
            "chat_template_sha256": panel.get("chat_template_sha256"),
            "max_model_len": rollout.get("max_model_len"), "max_num_seqs": rollout.get("max_num_seqs"),
            "max_num_batched_tokens": rollout.get("max_num_batched_tokens"),
            "config_source_id": config, "config_sha256": row["config_sha256"],
        })
        settings_inputs.extend((config, hardware, prepared, runtime))
    for row in step_records:
        value = row["metrics"].get("timing_s/save_checkpoint")
        if value is not None:
            timer(row["run_id"], "checkpoint_save", value, steps_path,
                  "Native historical step sub-timer; recorded zero when no save ran", row["local_step"])
    write_csv("timers.csv", timer_rows)
    record("timers.csv", timer_inputs, "(run_id, kind, step)", "Copy direct timers, exact scope. Emit explicit unverified N/A for missing AR command wall.",
           "Raw argv, original timer/process IDs, and full series event metadata.", "wall_s in seconds")
    write_csv("settings.csv", settings_rows)
    record("settings.csv", settings_inputs, "run_id; effective YAML by config_source_id",
           "Parse named effective YAML fields, hardware and versions. Strip parent directories of model asset labels. Keep config hashes.",
           "Remaining YAML, host paths, raw chat template and device metadata beyond GPU model/count.",
           "Native configured units, caps in tokens, GPU count in devices")

    # Observations for the existing A6 appendix are kept available for SOL1.
    telemetry_dir = data / "ar_telemetry"
    telemetry_dir.mkdir()
    for run in run_records:
        if run["family"] != "ar":
            continue
        run_id = run["run_id"]
        for filename in ("phases.jsonl", "host_samples.jsonl", "samples_by_phase.jsonl"):
            name = f"ar_telemetry/{run_id}/{filename}"
            old_name = f"records/{name}"
            (data / name).parent.mkdir(exist_ok=True)
            normalized = []
            for row in read_jsonl(source / old_name):
                entry = {key: row[key] for key in (
                    "run_id", "local_step", "timestamp_ns", "end_ns", "duration_ns",
                    "phase", "sample_line", "sample_end_ns", "phases", "host", "gpu_error"
                ) if key in row}
                entry["clock_domain_id"] = clock_id(row["clock_domain"])
                if "gpu" in row:
                    entry["gpu"] = [{key: val for key, val in gpu.items() if key != "uuid"} for gpu in row["gpu"]]
                normalized.append(entry)
            write_jsonl(name, normalized)
            record(name, [old_name], "source line order; sample_line is 1-based",
                   "Retain phase/sample data and hash clock identity, retain GPU index.",
                   "Host boot and namespace identifiers, PID, attempt metadata, GPU UUID and UTC fields.",
                   "Monotonic timestamps in ns; host/GPU sample units follow named fields.")

    overlaps_path = "records/panel_overlaps.json"
    overlap_summary = [{k: v for k, v in row.items() if not k.endswith("_intersection")}
                       for row in read_json(source / overlaps_path)]
    write_json("panels.json", {"panels": [{**{"panel_id": key}, "families": row["families"],
                                         "source_split": row["source_split"], "question_count": len(row["members"])}
                                        for key, row in panels.items()], "overlaps": overlap_summary})
    record("panels.json", [panels_file, overlaps_path], "panel_sha256 and (a,b)",
           "Retain panel labels, cardinalities and pre-existing overlap checks.", "Raw panel prompts, IDs, members and hash lists.",
           "question counts")
    integration_path = "evidence/integration.json"
    write_json("integration.json", read_json(source / integration_path))
    record("integration.json", [integration_path], "baseline configuration and pinned source hashes",
           "Preserve the source context record for integration.", "None.", "Native settings units")

    status = {
        "status": "COMPLETE_INPUTS", "source_archive_sha256": archive_hash, "source_contract": "1 (Mac clarification)",
        "missing_sources": [], "expected_optional_unavailable": ["command_wall for 15 AR repeats", "detailed stop_reason"],
        "runs": len(runs), "native_steps": len(step_records), "individual_short_responses": len(response_rows),
        "f6_requests": len(request_rows), "excluded_fifth_series": True,
    }
    assert (status["runs"], status["native_steps"], status["individual_short_responses"], status["f6_requests"]) == (45, 1080, 27520, 192)
    assert Counter(runs[row["run_id"]]["family"] for row in response_rows) == {"comparison_new": 11520, "comparison_old": 6400, "ar": 9600}
    write_json("release.json", status)
    record("release.json", [registry, steps_path, responses_path, requests_path], "Logical record counts",
           "Summarize verified mandatory coverage and optional unavailable fields.", "None.", "records")
    script = Path(__file__).resolve()
    write_json("provenance.json", {
        "source_archive": "coursework_report_source_bundle.zip", "source_archive_sha256": archive_hash,
        "source_manifest_sha256": sha256_file(source / "manifest.sha256"),
        "source_schema_sha256": sha256_file(source / "schema.json"),
        "transform": {"path": "scripts/adapt_source_bundle.py", "version": 1, "sha256": sha256_file(script)},
        "files": provenance,
        "metadata": {"data/provenance.json": "This mapping of sources and transforms",
                     "data/manifest.sha256": "SHA256 of all files in data/ except itself"},
    })
    names = (path.relative_to(output).as_posix() for path in data.rglob("*") if path.is_file())
    manifest(output, data / "manifest.sha256", names)
    print(compact(status))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_zip", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="coursework-source-") as directory:
        root = Path(directory)
        with ZipFile(args.source_zip) as archive:
            for item in archive.infolist():
                inside(root, item.filename)
            archive.extractall(root)
        source = root / "coursework_report_source_bundle"
        subprocess.run([sys.executable, "-B", str(source / "tools/verify_bundle.py")], check=True)
        adapt(source, args.output, sha256_file(args.source_zip))


if __name__ == "__main__":
    main()
