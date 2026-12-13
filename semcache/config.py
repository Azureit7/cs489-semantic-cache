import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load_config(path: str | None = None) -> dict:
    path = path or os.environ.get("SEMCACHE_CONFIG", ROOT / "config.yaml")
    with open(path) as f:
        cfg = yaml.safe_load(f)
    for key, value in list(cfg.items()):
        env = os.environ.get(key.upper())
        if env is None:
            continue
        if isinstance(value, bool):
            cfg[key] = env.lower() in ("1", "true", "yes")
        elif isinstance(value, int):
            cfg[key] = int(env)
        elif isinstance(value, float):
            cfg[key] = float(env)
        elif isinstance(value, list):
            cfg[key] = [float(x) for x in env.split(",")]
        else:
            cfg[key] = None if env.lower() == "null" else env
    cfg["data_dir"] = str((ROOT / cfg["data_dir"]).resolve()) if not os.path.isabs(cfg["data_dir"]) else cfg["data_dir"]
    return cfg


def paths(cfg: dict) -> dict:
    d = Path(cfg["data_dir"])
    p = {
        "raw": d / "raw",
        "processed": d / "processed",
        "embeddings": d / "embeddings",
        "results": d / "results",
        "figures": d / "results" / "figures",
    }
    for v in p.values():
        v.mkdir(parents=True, exist_ok=True)
    return p
