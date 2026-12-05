"""Q1: Statistical analysis & Chi-Square goodness-of-fit test for 2025-2026 Da Ma Cai draws.

Zero third-party dependencies (Python 3 standard library only).
If `data/damacai_2025_2026.csv` does not exist yet, this script automatically fetches
the 2025-2026 draw results from the open-source mirror API and saves them under `data/`
so subsequent runs and Q2/Q3/Q4 scripts can reuse the local files directly.
"""

from __future__ import annotations

import concurrent.futures
import csv
import json
import math
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = "https://damacai.hongineer.com/results"
TARGET_YEARS = {"2025", "2026"}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) lottery-blog/1.0",
    "Accept": "application/json",
}

DATA_DIR = Path(__file__).resolve().parent / "data"
CSV_PATH = DATA_DIR / "damacai_2025_2026.csv"
PROBS_JSON_PATH = DATA_DIR / "top3_digit_probs.json"

POS_NAMES = ["千位 (Pos 0)", "百位 (Pos 1)", "十位 (Pos 2)", "个位 (Pos 3)"]


# ---------------------------------------------------------------------------
# Data fetching (auto-runs only when data/damacai_2025_2026.csv is missing)
# ---------------------------------------------------------------------------
def _fetch_json(url: str, retries: int = 3) -> dict | list:
    last_err: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            last_err = err
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def _clean_4d(val: object) -> str:
    if val is None:
        return ""
    s = re.sub(r"\D", "", str(val))
    return s if len(s) == 4 else ""


def _parse_draw_record(date_str: str, raw: dict) -> dict[str, str]:
    p1 = _clean_4d(raw.get("p1") or raw.get("first") or raw.get("1st"))
    p2 = _clean_4d(raw.get("p2") or raw.get("second") or raw.get("2nd"))
    p3 = _clean_4d(raw.get("p3") or raw.get("third") or raw.get("3rd"))

    starters: list[str] = []
    for key in ("starterList", "starter", "special"):
        if isinstance(raw.get(key), list):
            starters = [_clean_4d(x) for x in raw[key] if _clean_4d(x)]
            break

    consolations: list[str] = []
    for key in ("consolidateList", "consolation"):
        if isinstance(raw.get(key), list):
            consolations = [_clean_4d(x) for x in raw[key] if _clean_4d(x)]
            break

    draw_no = str(raw.get("drawNo") or raw.get("draw_no") or raw.get("drawno") or "")
    return {
        "draw_date": date_str,
        "draw_no": draw_no,
        "p1": p1,
        "p2": p2,
        "p3": p3,
        "starters": "|".join(starters),
        "consolations": "|".join(consolations),
    }


def ensure_2025_2026_csv() -> list[dict[str, str]]:
    """Load `data/damacai_2025_2026.csv`, fetching from API automatically if missing."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if CSV_PATH.exists():
        with CSV_PATH.open("r", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    print(f"未找到本地数据，正在自动拉取 2025-2026 大马彩开奖数据 -> {CSV_PATH} ...")
    dates_payload = _fetch_json(f"{BASE_URL}/draw_dates.json")
    found: set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, str):
            for match in re.findall(r"\b(20\d{6})\b", node):
                if match[:4] in TARGET_YEARS:
                    found.add(match)
        elif isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            for k, v in node.items():
                walk(k)
                walk(v)

    walk(dates_payload)
    target_dates = sorted(found)

    def fetch_one(date_str: str) -> tuple[str, dict | None]:
        try:
            data = _fetch_json(f"{BASE_URL}/{date_str[:4]}/{date_str}.json")
            if isinstance(data, dict):
                return date_str, data
        except Exception as err:
            print(f"[WARN] 跳过 {date_str}: {err}")
        return date_str, None

    raw_map: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        for d, data in pool.map(fetch_one, target_dates):
            if data is not None:
                raw_map[d] = data

    rows = [_parse_draw_record(d, raw_map[d]) for d in sorted(raw_map.keys())]
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["draw_date", "draw_no", "p1", "p2", "p3", "starters", "consolations"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"拉取完成，已保存 {len(rows)} 期数据至 {CSV_PATH}\n")
    return rows


# ---------------------------------------------------------------------------
# Chi-Square Goodness-of-Fit (df = 9) using Python stdlib math only
# ---------------------------------------------------------------------------
def chi2_sf_df9(x: float) -> float:
    """Exact survival function (p-value) for Chi-Square with df=9."""
    if x <= 0:
        return 1.0
    a = 4.5  # df / 2
    z = x / 2.0
    if z < a + 1.0:
        term = 1.0 / a
        total = term
        for n in range(1, 200):
            term *= z / (a + n)
            total += term
            if abs(term) < 1e-12 * abs(total):
                break
        p_lower = total * math.exp(-z + a * math.log(z) - math.lgamma(a))
        return max(0.0, min(1.0, 1.0 - p_lower))

    tiny = 1e-30
    b = z + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 200):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    q_upper = math.exp(-z + a * math.log(z) - math.lgamma(a)) * h
    return max(0.0, min(1.0, q_upper))


def analyze_pool(numbers: list[str], label: str) -> tuple[list[list[int]], list[list[float]]]:
    n = len(numbers)
    se = math.sqrt(0.1 * 0.9 / n) * 100.0 if n > 0 else 0.0
    print(f"\n=== {label} (N = {n} 个 4D 号码, 理论标准误差 SE = ±{se:.2f}%) ===")

    counts = [[0] * 10 for _ in range(4)]
    for num in numbers:
        if len(num) == 4 and num.isdigit():
            for pos, ch in enumerate(num):
                counts[pos][int(ch)] += 1

    probs: list[list[float]] = []
    expected = n / 10.0

    for pos in range(4):
        pos_counts = counts[pos]
        pos_probs = [c / n for c in pos_counts]
        probs.append(pos_probs)

        chi2 = sum(((c - expected) ** 2) / expected for c in pos_counts)
        p_val = chi2_sf_df9(chi2)

        min_d = min(range(10), key=lambda d: pos_counts[d])
        max_d = max(range(10), key=lambda d: pos_counts[d])
        pct_str = " ".join(f"{d}:{pos_probs[d]*100:5.2f}%" for d in range(10))
        sig = "显著偏离 (p<0.05)" if p_val < 0.05 else "符合随机均匀分布"
        print(f"\n[{POS_NAMES[pos]}] chi2={chi2:.3f}, p-value={p_val:.4f} -> {sig}")
        print(f"  {pct_str}")
        print(
            f"  最冷数字: {min_d} ({pos_counts[min_d]}次, {pos_probs[min_d]*100:.2f}%) | "
            f"最热数字: {max_d} ({pos_counts[max_d]}次, {pos_probs[max_d]*100:.2f}%)"
        )

    total_counts = [sum(counts[pos][d] for pos in range(4)) for d in range(10)]
    total_n = n * 4
    total_exp = total_n / 10.0
    total_chi2 = sum(((c - total_exp) ** 2) / total_exp for c in total_counts)
    total_p = chi2_sf_df9(total_chi2)
    print(f"\n[全部4位合并] N_digits={total_n}, chi2={total_chi2:.3f}, p-value={total_p:.4f}")
    print("  " + " ".join(f"{d}:{total_counts[d]/total_n*100:5.2f}%" for d in range(10)))

    return counts, probs


def main() -> None:
    rows = ensure_2025_2026_csv()

    top3_nums: list[str] = []
    all23_nums: list[str] = []
    for r in rows:
        for k in ("p1", "p2", "p3"):
            if len(r[k]) == 4 and r[k].isdigit():
                top3_nums.append(r[k])
                all23_nums.append(r[k])
        for k in ("starters", "consolations"):
            if r[k]:
                for x in r[k].split("|"):
                    if len(x) == 4 and x.isdigit():
                        all23_nums.append(x)

    print(f"加载完成: 共 {len(rows)} 期 (日期范围: {rows[0]['draw_date']} ~ {rows[-1]['draw_date']})")
    top3_counts, top3_probs = analyze_pool(top3_nums, "Top 3 (头/二/三奖)")
    analyze_pool(all23_nums, "全部 23 奖 (Top 3 + 特别 + 安慰)")

    payload = {
        "draws_count": len(rows),
        "date_start": rows[0]["draw_date"],
        "date_end": rows[-1]["draw_date"],
        "top3_count": len(top3_nums),
        "counts": top3_counts,
        "probs": top3_probs,
    }
    PROBS_JSON_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n已保存 Top 3 概率矩阵 -> {PROBS_JSON_PATH}")


if __name__ == "__main__":
    main()
