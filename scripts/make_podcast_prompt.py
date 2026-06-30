#!/usr/bin/env python3
"""Create a compliant podcast prompt from a topic and slide summary."""

from __future__ import annotations

import argparse
from pathlib import Path


ENDING = "今天聊的都是实验室里的前沿探索，不构成任何诊疗建议，大家的具体情况一定要以主治医生的判断为准。"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True)
    parser.add_argument("--slide-summary", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    summary = args.slide_summary.read_text(encoding="utf-8").strip()
    prompt = f"""请生成一段中文简体男女双主持播客，适合抖音中视频。要求一位男主持和一位女主持轻松闲聊：一人负责提问和生活化比喻，一人负责解释和医学事实纠偏。语气轻松，但所有医学表达必须严谨。

播客中心资料来自一套幻灯片，主题是：{args.topic}

请严格围绕以下幻灯片主线展开：
{summary}

事实与合规红线：
- 只能基于上面幻灯片主线和已确认来源表达，不得编造或扩展任何数据、疗效、临床结论、适应症、剂量建议或治疗建议。
- 不得篡改、扭曲、夸大事实。
- 严禁使用“治愈”、“修复”、“解决”、“排毒”等绝对化或夸大词汇。
- 涉及机制或价值时，必须优先使用严谨中立表达，例如：“减缓病灶扩张”、“调节相关通路”、“源头干预”、“前沿探索”、“研究线索”、“临床观察指标”、“可能相关”、“仍需更多研究”。
- 不要引导自行购买、服用或补充任何产品。
- 保留必要的关键术语，不要随意改写专有名词。

播客风格：
- 男女双主持自然对话，不要像论文朗读。
- 开头要有一个轻松问题引入。
- 中间用简短类比解释，但每次类比之后要回到科学边界。
- 时长控制在1分30秒到2分钟左右。
- 结尾必须逐字包含这句话，语气温和：{ENDING}
"""
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(prompt, encoding="utf-8")
    print(args.out)


if __name__ == "__main__":
    main()
