"""Record actual hardware to artifacts/manifests/hardware.json (no model benchmark yet: see docs/compute_budget.md)."""
import json
import pathlib
import platform
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]


def smi():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return out or None
    except Exception as e:  # noqa: BLE001
        return f"unavailable: {e}"


du = shutil.disk_usage(ROOT)
info = {"platform": platform.platform(), "python": platform.python_version(), "gpu": smi(),
        "disk_free_gb": round(du.free / 1e9, 1), "disk_total_gb": round(du.total / 1e9, 1)}
p = ROOT / "artifacts/manifests/hardware.json"
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(info, indent=2), encoding="utf-8")
print(info)
