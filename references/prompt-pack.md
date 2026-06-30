# Prompt Pack

## Slide Focus Prompt

Use this prompt as the base for `nlm slides create --focus`. Fill `{topic}`.

```text
请为“{topic}”生成一套面向抖音中视频的中文简体科普幻灯片。

硬性事实规则：
- 必须只基于已上传/已导入来源生成内容。
- 不得编造任何数据、统计、剂量、疗效比例、研究结论、适应症、引用或临床建议。
- 如果来源证据不足，请明确使用“来源未充分说明”或弱化表达。
- 保留关键医学/科学术语，不要随意翻译或改写专有名词。
- 面向公众传播，避免治疗承诺；结尾必须有“本内容仅作科普，不替代医生诊疗建议”。

风格提示词：
# Pediatric Wellness & Science Communication Presentation System
# Archetype: 8-Slide Micro-Text Layouts with Dominant Hand-Drawn 2D Illustrations

design_system:
  global_style:
    theme: "Hand-drawn pediatric infographic. Friendly, soft vector sketches, massive illustration occupancy, minimal text cards, ample breathing room."
    typography:
      headings: "Source Han Sans, Bold, 64-80pt"
      body_text: "Source Han Sans, Regular, 32-44pt"
    color_palette:
      primary: "#4A90E2"
      secondary: "#80CBC4"
      accent: "#FFF176"
      background: "#FAF9F6"
      surface: "#E1F5FE"
      text_main: "#1C2D42"
      text_secondary: "#5C6F84"
    key_visuals:
      - "Illustration-Dominant: 50%-60% of each slide must be occupied by large, cute 2D sketch illustrations."
      - "Ultra-Minimal Text: Dense paragraphs forbidden. Short bullet points only. Extreme white space."
      - "Textures & Borders: 2D vector style with pencil/crayon textures and 1.5px irregular hand-sketched borders."
      - "Flow Elements: Floating hand-drawn dotted lines, curved sketch arrows, and speech bubbles."

  narrative_style:
    tonality: "Conversational, metaphorical, encouraging, highly condensed for the public."
    visual_metaphors: "Personification (smiling cells, protective shields, cute fruits) to simplify clinical concepts."
    fact_integrity: "Absolute fidelity to source data. Zero alteration. Protect technical terms via clean layout."

  image_generation_prompts:
    style: "Hand-drawn flat 2D vector illustration, organic sketchy outlines, colored pencil/crayon texture, no harsh gradients, friendly pediatric wellness theme, soft pastel palette. NO exposure, NO realistic anatomy, NO blood."
    themes:
      - target: "Preventive Care: Large cute sketch of a female pediatrician high-fiving a smiling toddler, off-white background."
      - target: "Nutrition & Growth: Playful 2D doodle of fresh cute fruits with happy faces, a milk bottle, and a measuring tape."
      - target: "Medical Tech: Friendly vector sketch of a cartoon medical monitor showing a happy beating heart with stars."

slide_layout_templates:
  - slide_1_cover: "60% canvas massive doctor-and-child sketch. 40% large deep navy title (64-80pt) on off-white backdrop."
  - slide_2_intro: "Core concept. Single large irregular hand-drawn white card with micro-text, paired with a smiling character doodle."
  - slide_3_comparison: "Two side-by-side contrasting cards (one soft yellow, one pale blue) with cute personified sketches and wavy arrows."
  - slide_4_risk_grid: "1x3 or 2x2 grid of rounded white cards for clinical risks. Each card is dominated by a cute sketch icon + 1-2 lines of text."
  - slide_5_timeline: "Horizontal growth/progress tracker. Steps connected by a sketchy dotted line with cute milestone doodles; sparse text."
  - slide_6_action: "Pale-blue canvas with a massive encouraging slogan title, a bold supportive mascot, and maximum breathing space."
  - slide_7_habits_grid: "Horizontal row of 3 pure-white rectangular cards topped with small bold tags to maximize visual flow."
  - slide_8_conclusion: "Centered quote block enclosed by large sketch quotation marks, an encouraging silhouette icon, and a tiny scientific disclaimer at the footer."
```

## Doubao Podcast Rules

Use this as the exact compliance base for Doubao AI podcast prompts.

```text
请生成一版中文简体男女双主持播客，形式为一位男主持和一位女主持轻松闲聊。内容必须以这套幻灯片为中心，适合抖音中视频配音。

事实与合规要求：
- 必须只基于幻灯片和已确认来源，不得篡改、扭曲、夸大事实。
- 不得编造任何数据、疗效、临床结论、适应症、剂量建议或治疗建议。
- 严禁使用“治愈”、“修复”、“解决”、“排毒”等绝对化或夸大词汇。
- 涉及机制或价值时，优先使用严谨中立表达，例如：“减缓病灶扩张”、“调节相关通路”、“源头干预”、“前沿探索”、“研究线索”、“临床观察指标”、“可能相关”、“仍需更多研究”。
- 不做治疗承诺，不引导自行用药、购买或补充任何产品。

表达风格：
- 男女双主持自然对话，轻松闲聊，不像论文朗读。
- 一人负责提问和生活化比喻，一人负责解释和医学事实纠偏。
- 开头要有一个轻松问题引入。
- 中间可以用简短类比解释，但每次类比后要回到科学边界。
- 时长控制在1分30秒到2分钟左右。

结尾必须逐字包含这句话，语气温和：
“今天聊的都是实验室里的前沿探索，不构成任何诊疗建议，大家的具体情况一定要以主治医生的判断为准。”
```
