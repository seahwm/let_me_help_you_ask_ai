# 【我来帮你问 AI】万字统计学 — 验算代码

本目录存放博客文章 **《【我来帮你问 AI】万字统计学》** 中所有的统计学验证与回测脚本。

👉 **阅读完整文章**：[【我来帮你问 AI】万字统计学 | xxxz的博客](https://seahwm.github.io/my-hexo-blog/2026/12/05/%E3%80%90%E6%88%91%E6%9D%A5%E5%B8%AE%E4%BD%A0%E9%97%AEAI%E3%80%91%E4%B8%87%E5%AD%97%E7%BB%9F%E8%AE%A1%E5%AD%A6/)  
👉 **所属博客专栏**：[xxxz的博客 — 我来帮你问 AI](https://seahwm.github.io/my-hexo-blog/categories/%E6%88%91%E6%9D%A5%E5%B8%AE%E4%BD%A0%E9%97%AEAI/)

---

## 环境要求

* **Python 3.10+**（所有脚本均仅使用 Python 标准库，**零第三方依赖**，无需 `pip install` 即可直接运行）。
* 首次运行会自动从开源镜像接口拉取历史开奖数据并缓存到本目录的 `data/` 下，后续脚本会自动复用本地缓存，无需重复下载。

---

## 脚本清单与运行方式

进入本目录后直接运行对应脚本：

```bash
cd lottery

# 1. 寻找趋势：2025-2026 近 2 年 Top 3 数字频率与卡方检验 (p-value)
python q1_analyze_stats.py

# 2. 下注策略：2026 全年 151 期前向回测 + 151,000 组蒙特卡洛模拟 (cold / hot / uniform)
python q2_strategy_backtest.py

# 3.1 偏门检验：22 年全样本 (2005-2026) 豹子号 (0000~9999) 与双豹子大奖统计
python q3_1_repdigits.py

# 3.2 偏门检验：前 20 年 Top 3 白名单 vs 黑名单，在 2025-2026 的实战检验
python q3_2_whitelist_20y.py

# 3.3 偏门检验：2010-2026 共 17 年的「前 5 年滑动窗口」白名单 vs 黑名单回测
python q3_3_whitelist_5y_rolling.py
```

---

## 免责声明

本项目所有代码与统计结果仅供概率论与统计学学习探讨，不构成任何购彩或投资建议。
