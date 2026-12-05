"""Q3.2: Backtest 20-year Top 3 whitelist vs blacklist (2005-2024 -> tested on 2025-2026).

Zero third-party dependencies (Python 3 standard library only).
Reuses `data/all_history_2005_2026.json` via `q3_1_repdigits.ensure_all_history()`.
"""

from __future__ import annotations

from q3_1_repdigits import ensure_all_history


def main() -> None:
    cache = ensure_all_history()
    dates = sorted(cache.keys())

    train_20y = [d for d in dates if d < "20250101"]
    test_2y = [d for d in dates if d >= "20250101"]

    seen_20y = {num for d in train_20y for num in cache[d]["top3"]}
    never_20y = set(f"{i:04d}" for i in range(10000)) - seen_20y

    hit_seen = hit_never = 0
    examples: list[tuple[str, str]] = []
    for d in test_2y:
        for num in cache[d]["top3"]:
            if num in seen_20y:
                hit_seen += 1
            else:
                hit_never += 1
                if len(examples) < 6:
                    examples.append((d, num))

    total = hit_seen + hit_never
    print(f"=== [Q3.2] 前 20 年 (2005~2024, {len(train_20y)} 期) 白名单 vs 黑名单 -> 2025~2026 检验 ===")
    print(
        f"  白名单: {len(seen_20y)} 号 ({len(seen_20y)/100:.2f}%) -> "
        f"命中 {hit_seen}/{total} ({hit_seen/total*100:.2f}%) | 单号 2 年命中率 {hit_seen/len(seen_20y)*100:.2f}%"
    )
    print(
        f"  黑名单: {len(never_20y)} 号 ({len(never_20y)/100:.2f}%) -> "
        f"命中 {hit_never}/{total} ({hit_never/total*100:.2f}%) | 单号 2 年命中率 {hit_never/len(never_20y)*100:.2f}%"
    )
    print(f"  20 年从未进 Top 3、却在 2025 初开进 Top 3 的示例: {examples}")


if __name__ == "__main__":
    main()
