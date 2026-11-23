#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查「今天有没有该发的长文通告」，有就发一条。

为什么不用独立 cron：新加的定时任务在 GitHub 上常要等到下一个调度周期
才生效，当天那次会被跳过。把它并进每天稳定运行的 daily 管道，就不依赖
新 cron 是否注册成功。

队列文件：articles/_longform_queue.json
  {"queue": [{"date": "2026-11-23", "index": 4}, ...]}

环境变量：
  FORCE_DATE   当成某一天（测试用）
  DRY_RUN      只打印不发
"""
import datetime
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from send import parse_article, today_beijing  # noqa: E402
import notify_longform  # noqa: E402

QUEUE = os.path.join(HERE, "..", "articles", "_longform_queue.json")


def main():
    today = today_beijing()
    if not os.path.exists(QUEUE):
        print("没有长文通告队列，跳过。")
        return

    with open(QUEUE, encoding="utf-8") as f:
        data = json.load(f)

    todo = [x for x in data.get("queue", []) if x.get("date") == today.isoformat()]
    if not todo:
        print("%s 没有排长文通告。" % today)
        return

    files = sorted(glob.glob("articles/longform/*.md"))
    if not files:
        print("没有长文文件。")
        return

    for item in todo:
        idx = max(1, min(int(item["index"]), len(files)))
        title, body, _ = parse_article(files[idx - 1])
        print("今天该发长文第 %d 篇：%s" % (idx, title))
        if os.environ.get("DRY_RUN"):
            print("[DRY] 不发。")
            continue
        os.environ["LF_TITLE"] = title
        os.environ.setdefault("LF_SUMMARY", "约 %d 字，手机上读 10 分钟左右。" % len(body))
        notify_longform.main()


if __name__ == "__main__":
    main()
