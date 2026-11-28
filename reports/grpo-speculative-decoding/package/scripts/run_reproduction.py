"""Run the notebook in a new isolated kernel, optionally in a relocated copy.

No analytical results are calculated here. No dependency installation or network use.
"""
from __future__ import annotations

import argparse
import atexit
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import time
import traceback


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fresh-copy", action="store_true")
    parser.add_argument("--transport", choices=["tcp", "ipc"], default="tcp",
                        help="Use ipc only on systems supporting Unix-domain sockets")
    parser.add_argument("--evidence-dir", type=Path, required=True,
                        help="External directory for the relocated run and validation receipts")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    evidence = args.evidence_dir.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    import nbformat
    from nbclient import NotebookClient
    from jupyter_client import KernelManager
    from jupyter_client.kernelspec import KernelSpecManager

    if args.fresh_copy:
        target = evidence / "relocated_copy" / "coursework_report"
        if target.exists():
            raise FileExistsError("Use a new evidence directory; never overwrite an earlier proof run")
        shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", ".ipynb_checkpoints", ".venv"))
    else:
        target = source
    from bundle_io import verify_manifest
    if (target / "manifest.sha256").is_file():
        verify_manifest(target, "manifest.sha256")
    if args.fresh_copy:
        # Old generated artifacts must not satisfy post-execution checks.
        for name in ["tables", "figures"]:
            generated = target / name
            if generated.exists():
                shutil.rmtree(generated)
            generated.mkdir()
    notebook = nbformat.read(target / "analysis.ipynb", as_version=4)
    source_cells = [(cell.cell_type, cell.source) for cell in notebook.cells]
    for cell in notebook.cells:
        if cell.cell_type == "code":
            cell.execution_count = None
            cell.outputs = []
    code_indices = [i for i, c in enumerate(notebook.cells) if c.cell_type == "code"]
    versions = {name: importlib.metadata.version(name) for name in
                ["numpy", "pandas", "matplotlib", "ipython", "nbformat", "nbclient", "ipykernel"]}
    receipt = {"python": sys.version, "python_executable": sys.executable,
               "platform": platform.platform(), "versions": versions,
               "fresh_copy": args.fresh_copy, "expected_code_cells": len(code_indices),
               "kernel_transport": args.transport,
               "cleared_all_old_outputs": True, "network_required": False,
               "cleared_generated_artifacts_in_copy": args.fresh_copy,
               "gpu_required": False, "status": "RUNNING"}
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="coursework-kernel-") as scratch:
        temp = Path(scratch)
        kernels = temp / "kernels"
        spec = kernels / "coursework-report"
        spec.mkdir(parents=True)
        (spec / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "Coursework report CPU", "language": "python"
        }))
        connection_options = {"ip": "127.0.0.1"} if args.transport == "tcp" else {
            "transport": "ipc", "ip": str(temp / "kernel-ipc")}
        manager = KernelManager(kernel_name="coursework-report", **connection_options,
                                kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernels)]))
        client = NotebookClient(notebook, timeout=180, startup_timeout=20, kernel_name="coursework-report",
                                resources={"metadata": {"path": str(target)}})
        client.km = manager
        client.owns_km = True
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        env.update(PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1", IPYTHONDIR=str(temp / "ipython"),
                   MPLCONFIGDIR=str(temp / "mpl"), MPLBACKEND="Agg",
                   CUDA_VISIBLE_DEVICES="")
        try:
            client.execute(env=env)
            assert [(c.cell_type, c.source) for c in notebook.cells] == source_cells
            assert all(notebook.cells[i].execution_count is not None for i in code_indices)
            assert not any(o.output_type == "error" for i in code_indices
                           for o in notebook.cells[i].outputs)
            expected = [f"F{i:02d}" for i in range(1, 7)] + [f"D{i:02d}" for i in range(1, 5)]
            for prefix in expected:
                for extension in ["pdf", "png"]:
                    paths = list((target / "figures").glob(f"{prefix}_*.{extension}"))
                    assert len(paths) == 1 and paths[0].stat().st_size > 0, (prefix, extension)
            validation = json.loads((target / "tables" / "analysis_validation.json").read_text())
            assert validation["status"] == "PASS" and validation["runs"] == 55
            receipt["status"] = "PASS"
            receipt["analysis_validation"] = validation
        except Exception as error:
            receipt["status"] = "BLOCKED" if "Input bundle is incomplete" in str(error) else "FAILED"
            receipt["error_type"] = type(error).__name__
            receipt["error"] = str(error)
            (evidence / "execution_traceback.txt").write_text(traceback.format_exc())
        finally:
            # nbclient may fail before entering its normal cleanup block.
            atexit.unregister(client._cleanup_kernel)
            if client.km is not None:
                client._cleanup_kernel()
            receipt["wall_s"] = time.monotonic() - start
            receipt["executed_cell_positions"] = [i + 1 for i in code_indices if notebook.cells[i].execution_count is not None]
            receipt["executed_code_cells"] = len(receipt["executed_cell_positions"])
            nbformat.write(notebook, target / "analysis.ipynb")
            # Keep the result in the evidence copy until it passes, never overwrite the source with a failed proof run.
            (evidence / "reproduction_receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2))
    print(json.dumps({"status": receipt["status"], "executed_code_cells": receipt["executed_code_cells"],
                      "expected_code_cells": receipt["expected_code_cells"]}, ensure_ascii=False))
    return 0 if receipt["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
