# -*- coding: utf-8 -*-
"""命令行生成日报，写入 report_latest.md；设置 BARK_URL 时顺带推送手机。"""

import os
import time
import urllib.parse
import urllib.request

import core


def wait_for_llm(seconds):
    if seconds <= 0:
        return
    deadline = time.time() + seconds
    while time.time() < deadline:
        if core.llm_available():
            return
        time.sleep(5)


def main():
    core.init_db()
    days = int(os.environ.get("HEALTH_REPORT_DAYS", "7"))
    wait_for_llm(int(os.environ.get("HEALTH_WAIT_LLM_SEC", "90")))
    rep = core.build_report(days, save=True)
    out = os.path.join(core.BASE_DIR, "report_latest.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("# 健康日报 %s\n\n%s\n" % (rep["generated_at"], rep["report"]))
    hist = os.path.join(core.BASE_DIR, "report_history.md")
    with open(hist, "a", encoding="utf-8") as f:
        f.write("\n---\n\n## %s\n\n%s\n" % (rep["generated_at"], rep["report"]))

    bark = os.environ.get("BARK_URL", "").strip()
    if bark:
        try:
            title = urllib.parse.quote("健康日报")
            body = urllib.parse.quote(rep["report"][:600])
            urllib.request.urlopen(bark.rstrip("/") + "/" + title + "/" + body, timeout=20).read()
            print("Bark 推送成功")
        except Exception as e:
            print("Bark 推送失败:", e)
    print("已保存:", out)


if __name__ == "__main__":
    main()
