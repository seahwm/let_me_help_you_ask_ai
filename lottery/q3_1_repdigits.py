"""Q3.1: Check 22-year repdigits (0000..9999) and double-repdigit (e.g. 1111+2222) Top 3 / All-23 hits.

Zero third-party dependencies (Python 3 standard library only).
Auto-fetches 2005-2026 Da Ma Cai history into `data/all_history_2005_2026.json` if missing,
so `q3_2_whitelist_20y.py` and `q3_3_whitelist_5y_rolling.py` can reuse it directly.
"""

from __future__ import annotations

import concurrent.futures
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = "https://damacai.hongineer.com/results"
HEADERS = {"User-Agent": "Mozilla/5.0 lottery-blog/1.0", "Accept": "application/json"}
DATA_DIR = Path(__file__).resolve().parent / "data"
ALL_HISTORY_PATH = DATA_DIR / "all_history_2005_2026.json"


def _fetch_json(url: str, retries: int = 3) -> dict | list:
    last_err: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            last_err = err
            time.sleep(0.4 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def _clean_4d(val: object) -> str:
    if val is None:
        return ""
    s = re.sub(r"\D", "", str(val))
    return s if len(s) == 4 else ""


def _parse_minimal(raw: dict) -> dict[str, list[str]]:
    top3 = [
        _clean_4d(raw.get("p1") or raw.get("first") or raw.get("1st")),
        _clean_4d(raw.get("p2") or raw.get("second") or raw.get("2nd")),
        _clean_4d(raw.get("p3") or raw.get("third") or raw.get("3rd")),
    ]
    top3 = [x for x in top3 if x]
    others: list[str] = []
    for key in ("starterList", "starter", "special", "consolidateList", "consolation"):
        val = raw.get(key)
        if isinstance(val, list):
            others.extend(_clean_4d(x) for x in val if _clean_4d(x))
    return {"top3": top3, "all23": top3 + others}


def ensure_all_history() -> dict[str, dict[str, list[str]]]:
    """Load `data/all_history_2005_2026.json`, fetching from API automatically if missing."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if ALL_HISTORY_PATH.exists():
        return json.loads(ALL_HISTORY_PATH.read_text(encoding="utf-8"))

    print(f"未找到 22 年全量缓存，正在自动拉取历史开奖数据 -> {ALL_HISTORY_PATH} ...")
    payload = _fetch_json(f"{BASE_URL}/draw_dates.json")
    found: set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, str):
            found.update(re.findall(r"\b((?:19|20)\d{6})\b", node))
        elif isinstance(node, list):
            for x in node:
                walk(x)
        elif isinstance(node, dict):
            for k, v in node.items():
                walk(k)
                walk(v)

    walk(payload)
    all_dates = sorted(found)

    def fetch_one(d: str) -> tuple[str, dict[str, list[str]] | None]:
        try:
            raw = _fetch_json(f"{BASE_URL}/{d[:4]}/{d}.json")
            if isinstance(raw, dict):
                parsed = _parse_minimal(raw)
                if len(parsed["top3"]) == 3:
                    return d, parsed
        except Exception:
            pass
        return d, None

    cache: dict[str, dict[str, list[str]]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        for d, parsed in pool.map(fetch_one, all_dates):
            if parsed is not None:
                cache[d] = parsed

    ALL_HISTORY_PATH.write_text(json.dumps(cache), encoding="utf-8")
    print(f"拉取完成，共 {len(cache)} 期。\n")
    return cache


def main() -> None:
    cache = ensure_all_history()
    dates = sorted(cache.keys())
    n_draws = len(dates)
    rep_set = {str(x) * 4 for x in range(10)}

    print(f"=== [Q3.1] 22 年全样本豹子号 (0000~9999) 与双豹子大奖统计 ({dates[0]} ~ {dates[-1]}, {n_draws} 期) ===")
    tot_t3 = tot_a23 = 0
    for d_ch in range(10):
        num = str(d_ch) * 4
        t3_d = [d for d in dates if num in cache[d]["top3"]]
        a23_d = [d for d in dates if num in cache[d]["all23"]]
        tot_t3 += len(t3_d)
        tot_a23 += len(a23_d)
        print(f"  {num}: Top 3 = {len(t3_d):2d} 次 {t3_d} | 全 23 奖 = {len(a23_d):2d} 次")
    print(
        f"  10 个豹子号合计: Top 3 = {tot_t3} 次 (理论期望 {n_draws*3*10/10000:.2f}) | "
        f"全 23 奖 = {tot_a23} 次 (理论期望 {n_draws*23*10/10000:.2f})"
    )

    j1_drep, j2_drep, a23_drep = [], [], []
    for d in dates:
        t3 = cache[d]["top3"]
        a23 = cache[d]["all23"]
        st = a23[3:13]
        t3_r = [x for x in t3 if x in rep_set]
        st_r = [x for x in st if x in rep_set]
        a23_r = [x for x in a23 if x in rep_set]
        if len(t3_r) >= 2:
            j1_drep.append((d, t3_r))
        if len(t3_r) >= 1 and len(st_r) >= 1:
            j2_drep.append((d, t3_r, st_r))
        if len(a23_r) >= 2:
            a23_drep.append((d, a23_r))

    print(f"  Jackpot 1 双豹子 (Top3 同开 >=2 个豹子号): {len(j1_drep)} 次 (22年理论期望 {n_draws*45/16665000:.5f} 次)")
    print(f"  Jackpot 2 双豹子 (Top3豹子 + 特别奖豹子) : {len(j2_drep)} 次")
    print(f"  全 23 奖同开 >=2 个豹子号                : {len(a23_drep)} 次 {a23_drep}")


if __name__ == "__main__":
    main()
