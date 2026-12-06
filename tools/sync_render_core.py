#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把扩展版（taiko-preview-web）的渲染内核同步到 HTML 版（taiko-preview）。

背景
----
两个 codebase 共享同一套渲染内核，但**不能整目录覆盖**：

  · 扩展版 `lib/*.js`  —— 被 content.js 以 window.OSU_TAIKO_* 挂载，
    要能在扩展环境里跑（无 DOM 依赖、纯计算）。
  · HTML 版 `web/*.js`  —— 被浏览器原生 ES module 直接 import。

实测：两边的 `renderer.js` 与 `layout.js` **逻辑已经完全一致**
（差异只有函数定义顺序与重复定义），且 renderer 里没有任何
`chrome.*` API 依赖 —— 所以可以**直接复制**这两个文件。

真正需要区分的是 `skin_loader.js`（HTML 版专有：扩展版用
chrome.runtime.getURL 取贴图，HTML 版用 /skin/ 路径）。

用法
----
    python tools/sync_render_core.py          # 检查差异（不写）
    python tools/sync_render_core.py --apply  # 实际写入
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# (源, 目标) —— 渲染内核，两边应逐字一致
CORE = [
    ("taiko-preview-web/lib/layout.js", "taiko-preview/web/layout.js"),
    ("taiko-preview-web/lib/renderer.js", "taiko-preview/web/renderer.js"),
]

# 算法模块：两边共用，同样应一致（dan_bridge 用 evaluateBeatmap）
ALGO = [
    ("taiko-preview-web/lib/difficulty.js", "taiko-preview/web/difficulty.js"),
    ("taiko-preview-web/lib/pp.js", "taiko-preview/web/pp.js"),
    ("taiko-preview-web/lib/sr_panel.js", "taiko-preview/web/sr_panel.js"),
    ("taiko-preview-web/lib/dan_rank.js", "taiko-preview/web/dan_rank.js"),
    ("taiko-preview-web/lib/dan_calibration.js", "taiko-preview/web/dan_calibration.js"),
    ("taiko-preview-web/lib/dan_bridge.js", "taiko-preview/web/dan_bridge.js"),
]

# ★ 禁止覆盖：HTML 版专有 / 扩展版专有
NEVER = [
    "taiko-preview/web/skin_loader.js",
    "taiko-preview/web/app.js",
    "taiko-preview/web/index.html",
    "taiko-preview-web/content.js",
    "taiko-preview-web/bridge.js",
    "taiko-preview-web/popup.js",
]


def read(p):
    with io.open(p, "r", encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def main():
    apply = "--apply" in sys.argv
    changed = []

    for group, label in ((CORE, "渲染内核"), (ALGO, "算法模块")):
        for src_rel, dst_rel in group:
            src = os.path.join(ROOT, src_rel)
            dst = os.path.join(ROOT, dst_rel)
            if not os.path.isfile(src):
                print("  ❌ 源不存在：%s" % src_rel)
                continue
            if dst_rel in NEVER:
                print("  ❌ 拒绝覆盖受保护文件：%s" % dst_rel)
                continue
            s = read(src)
            if not os.path.isfile(dst):
                if apply:
                    write(dst, s)
                    print("  ✅ 新建 %s" % dst_rel)
                    changed.append(dst_rel)
                else:
                    print("  · 目标不存在（--apply 会新建）：%s" % dst_rel)
                continue
            old = read(dst)
            if old == s:
                print("  ·  %-46s 已一致" % dst_rel)
                continue
            if apply:
                write(dst, s)
                print("  ✅ %-46s 已同步" % dst_rel)
                changed.append(dst_rel)
            else:
                print("  ⚠ %-46s 有差异（--apply 写入）" % dst_rel)

    if apply:
        print("\n已同步 %d 个文件。" % len(changed))
    else:
        print("\n（这是检查模式，加 --apply 才会写入）")


if __name__ == "__main__":
    main()
