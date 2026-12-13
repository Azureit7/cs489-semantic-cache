"""Thin S3 helper: upload / download folders under s3://bucket/prefix/<area>/."""
import os
from pathlib import Path

import boto3


def _key(cfg, *parts):
    prefix = cfg.get("s3_prefix") or ""
    return "/".join(p.strip("/") for p in (prefix, *parts) if p)


def s3_uri(cfg, *parts):
    return f"s3://{cfg['s3_bucket']}/{_key(cfg, *parts)}"


def enabled(cfg) -> bool:
    return bool(cfg.get("s3_bucket")) and "CHANGE-ME" not in cfg["s3_bucket"] and os.environ.get("NO_S3") != "1"


def client(cfg):
    return boto3.client("s3", region_name=cfg["aws_region"])


def upload_dir(cfg, local_dir: Path, area: str) -> list[str]:
    if not enabled(cfg):
        print(f"[s3] skipped upload of {local_dir} (S3 disabled)")
        return []
    s3 = client(cfg)
    done = []
    for f in sorted(Path(local_dir).rglob("*")):
        if f.is_file():
            key = _key(cfg, area, str(f.relative_to(local_dir)))
            s3.upload_file(str(f), cfg["s3_bucket"], key)
            done.append(f"s3://{cfg['s3_bucket']}/{key}")
    print(f"[s3] uploaded {len(done)} files to {s3_uri(cfg, area)}")
    return done


def download_dir(cfg, area: str, local_dir: Path) -> int:
    if not enabled(cfg):
        return 0
    s3 = client(cfg)
    prefix = _key(cfg, area) + "/"
    n = 0
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=cfg["s3_bucket"], Prefix=prefix):
        for obj in page.get("Contents", []):
            target = Path(local_dir) / obj["Key"][len(prefix):]
            target.parent.mkdir(parents=True, exist_ok=True)
            s3.download_file(cfg["s3_bucket"], obj["Key"], str(target))
            n += 1
    return n
