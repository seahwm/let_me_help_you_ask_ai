"""Q3.3: Backtest 5-year rolling Top 3 whitelist vs blacklist year-by-year (2010-2026, 17 years).

Zero third-party dependencies (Python 3 standard library only).
Reuses `data/all_history_2005_2026.json` via `q3_1_repdigits.ensure_all_history()`.
"""

from __future__ import annotations

from q3_1_repdigits import ensure_all_history


def main() -> None:
    cache = ensure_all_history()
    dates = sorted(cache.keys())

    by_year: dict[int, list[str]] = {}
    for d in dates:
        by_year.setdefault(int(d[:4]), []).append(d)

    print("=== [Q3.3] 5 年滑动窗口白名单 vs 黑名单回测 (2010~2026 共 17 年) ===")
    print("测试年 | 白名单数 | 白名单命中 | 白单号率 | 黑单号率 | 胜出")
    print("-" * 62)

    w_wins = b_wins = 0
    tw_h = tw_s = tb_h = tb_s = 0

    for test_y in range(2010, 2027):
        seen = {
            num
            for y in range(test_y - 5, test_y)
            for d in by_year.get(y, [])
            for num in cache[d]["top3"]
        }
        w_s, b_s = len(seen), 10000 - len(seen)
        w_h = sum(1 for d in by_year.get(test_y, []) for num in cache[d]["top3"] if num in seen)
        b_h = sum(1 for d in by_year.get(test_y, []) for num in cache[d]["top3"] if num not in seen)
        w_r, b_r = w_h / w_s * 100.0, b_h / b_s * 100.0
        tw_h += w_h
        tw_s += w_s
        tb_h += b_h
        tb_s += b_s

        if w_r > b_r:
            w_wins += 1
            win = "白名单"
        else:
            b_wins += 1
            win = "黑名单"
        print(f"{test_y:6d} | {w_s:8d} | {w_h:4d}/{w_h+b_h:<5d} | {w_r:7.2f}% | {b_r:7.2f}% | {win}")

    print("-" * 62)
    print(f"17 年汇总: 白名单赢 {w_wins} 年 vs 黑名单赢 {b_wins} 年")
    print(f"17 年平均单号年命中率: 白名单 = {tw_h/tw_s*100:.3f}% vs 黑名单 = {tb_h/tb_s*100:.3f}%")


if __name__ == "__main__":
    main()
