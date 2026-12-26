"""README の要約表の速度・VRAM の値を、記録済みの results.jsonl から計算し直す。

計測はしない。標準ライブラリだけで動き、GPU もサーバも要らない。
  python3 analysis/readme_table.py

値の定義（捨ての1回 warmup は除く）:
  decode   全リクエストの decode_tps の中央値（トラックC は1ターン目だけ）
  TTFT     コード・1ターン目の ttft_s の中央値（入力 1K と 30K）。トラックC は 2・3ターン目も出す
  VRAM     リクエストごとに記録した vram_used_max_gib の最大
"""

import glob
import json
import os
import statistics

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
RUNS = [
    ("A", "results/2026-10-31_trackA"),
    ("B", "results/2026-11-01_trackB"),
    ("C", "results/2026-11-01_trackC"),
]


def rows(run_dir):
    for path in sorted(glob.glob(os.path.join(ROOT, run_dir, "*", "results.jsonl"))):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                record = json.loads(line)
                if not record.get("warmup") and not record.get("error"):
                    yield record


def median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def fmt(value, digits):
    return "-" if value is None else f"{value:.{digits}f}"


def main():
    print("| トラック | エンジン | リクエスト数 | decode tok/s | TTFT 1K s | TTFT 30K s | TTFT 2・3ターン目 s | VRAM 最大 GiB |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for track, run_dir in RUNS:
        by_engine = {}
        for record in rows(run_dir):
            by_engine.setdefault(record["engine"], []).append(record)
        for engine, records in sorted(by_engine.items()):
            first = [r for r in records if r.get("turn", 0) == 0]
            code = [r for r in first if r["prompt_kind"] == "code"]
            later = [r["ttft_s"] for r in records if r.get("turn", 0) >= 1]
            print(" | ".join([
                f"| {track}", engine, str(len(records)),
                fmt(median(r["decode_tps"] for r in first), 1),
                fmt(median(r["ttft_s"] for r in code if r["input_len"] == 1024), 2),
                fmt(median(r["ttft_s"] for r in code if r["input_len"] == 30720), 2),
                fmt(median(later), 2) if later else "-",
                fmt(max((r.get("vram_used_max_gib") or 0) for r in records) or None, 1),
            ]) + " |")


if __name__ == "__main__":
    main()
