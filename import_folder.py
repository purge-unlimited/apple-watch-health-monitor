# -*- coding: utf-8 -*-
"""扫描云盘同步文件夹里的 JSON，自动导入 health-monitor。
默认目录：~/OneDrive/HealthExport，可用 HEALTH_IMPORT_DIR 覆盖。"""

import json
import os

import core

def candidate_dirs():
    home = os.path.expanduser("~")
    override = os.environ.get("HEALTH_IMPORT_DIR")
    if override:
        return [override]
    return [
        os.path.join(home, "iCloudDrive", "HealthExport"),
        os.path.join(home, "iCloudDrive", "Auto Export"),
        os.path.join(home, "iCloudDrive"),
        os.path.join(home, "OneDrive", "HealthExport"),
    ]


def import_dir():
    dirs = candidate_dirs()
    return dirs[0] if dirs else ""


def _scan_dir(folder):
    processed = os.path.join(folder, "processed")
    os.makedirs(processed, exist_ok=True)

    ok = 0
    bad = 0
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(".json"):
            continue
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                payload = json.load(f)
            if isinstance(payload, list):
                for item in payload:
                    if isinstance(item, dict):
                        core.ingest(item)
            elif isinstance(payload, dict):
                core.ingest(payload)
            else:
                raise ValueError("unsupported json")
            target = os.path.join(processed, name)
            if os.path.exists(target):
                stem, ext = os.path.splitext(name)
                target = os.path.join(processed, "%s_%d%s" % (
                    stem, int(os.path.getmtime(path)), ext))
            os.replace(path, target)
            ok += 1
        except Exception:
            bad += 1
    return ok, bad


def scan_once(folder=None):
    dirs = [folder] if folder else candidate_dirs()
    total_ok = 0
    total_bad = 0
    for d in dirs:
        if os.path.isdir(d):
            ok, bad = _scan_dir(d)
            total_ok += ok
            total_bad += bad
    return total_ok, total_bad


if __name__ == "__main__":
    core.init_db()
    good, failed = scan_once()
    print("imported=%d failed=%d folders=%s" % (good, failed, candidate_dirs()))
