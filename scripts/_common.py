import json
import os
import platform
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from semcache.config import load_config, paths  # noqa: E402


def setup():
    cfg = load_config()
    return cfg, paths(cfg)


def save_json(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2, default=float)
    print(f"[saved] {path}")


def load_json(path):
    with open(path) as f:
        return json.load(f)


def environment_info(cfg):
    """Recorded with every result so the run is traceable (instance, versions, time)."""
    info = {"utc_time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "python": platform.python_version(), "platform": platform.platform(),
            "cpu_count": os.cpu_count(), "seed": cfg["seed"], "aws_region": cfg["aws_region"]}
    try:  # EC2 instance metadata (IMDSv2); absent when not on EC2
        import urllib.request
        tok = urllib.request.urlopen(urllib.request.Request(
            "http://169.254.169.254/latest/api/token", method="PUT",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"}), timeout=1).read().decode()
        def md(p):
            return urllib.request.urlopen(urllib.request.Request(
                f"http://169.254.169.254/latest/meta-data/{p}",
                headers={"X-aws-ec2-metadata-token": tok}), timeout=1).read().decode()
        info.update(ec2_instance_id=md("instance-id"), ec2_instance_type=md("instance-type"),
                    ec2_az=md("placement/availability-zone"))
    except Exception:
        info["ec2_instance_type"] = "NOT ON EC2"
    for mod in ("numpy", "pandas", "faiss", "sentence_transformers", "torch", "boto3"):
        try:
            info[f"v_{mod}"] = __import__(mod).__version__
        except Exception:
            pass
    return info
