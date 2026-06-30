#!/usr/bin/env python3
"""Export NotebookLM slide PDFs to editable image assets."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ModuleNotFoundError as exc:
    raise SystemExit(
        "Pillow is required. In Codex Desktop, call load_workspace_dependencies "
        "and run this script with the bundled Python executable."
    ) from exc


def render_pdf(pdf: Path, outdir: Path, dpi: int) -> list[Path]:
    slides_dir = outdir / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)
    try:
        import pypdfium2 as pdfium
    except ModuleNotFoundError:
        return render_pdf_with_pdftoppm(pdf, slides_dir, dpi)

    image_paths: list[Path] = []
    document = pdfium.PdfDocument(str(pdf))
    scale = dpi / 72
    for index in range(len(document)):
        page = document[index]
        image = page.render(scale=scale).to_pil().convert("RGB")
        path = slides_dir / f"slide_{index + 1:02d}.png"
        image.save(path)
        image_paths.append(path)
        page.close()
    document.close()
    if not image_paths:
        raise SystemExit(f"No pages rendered from {pdf}")
    return image_paths


def render_pdf_with_pdftoppm(pdf: Path, slides_dir: Path, dpi: int) -> list[Path]:
    with tempfile.TemporaryDirectory() as tmp:
        prefix = Path(tmp) / "slide"
        try:
            subprocess.run(
                ["pdftoppm", "-png", "-r", str(dpi), str(pdf), str(prefix)],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        except FileNotFoundError as exc:
            raise SystemExit("Install pypdfium2 or make pdftoppm available to render PDF pages.") from exc
        except subprocess.CalledProcessError as exc:
            raise SystemExit(f"pdftoppm failed: {exc.stderr}") from exc

        image_paths: list[Path] = []
        for index, generated in enumerate(sorted(Path(tmp).glob("slide-*.png")), 1):
            target = slides_dir / f"slide_{index:02d}.png"
            shutil.copyfile(generated, target)
            image_paths.append(target)
        if not image_paths:
            raise SystemExit(f"No pages rendered from {pdf}")
        return image_paths


def save_contact_sheet(images: list[Path], output: Path) -> None:
    thumbs = []
    for index, path in enumerate(images, 1):
        image = Image.open(path).convert("RGB")
        image.thumbnail((420, 236))
        canvas = Image.new("RGB", (440, 276), "white")
        canvas.paste(image, ((440 - image.width) // 2, 30))
        draw = ImageDraw.Draw(canvas)
        draw.text((10, 8), f"Slide {index}: {path.name}", fill=(0, 0, 0))
        thumbs.append(canvas)

    cols = 2
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 440, rows * 276), (235, 235, 235))
    for index, thumb in enumerate(thumbs):
        sheet.paste(thumb, ((index % cols) * 440, (index // cols) * 276))
    sheet.save(output, quality=90)


def save_doubao_input(images: list[Path], output: Path, topic: str) -> None:
    width, height = Image.open(images[0]).size
    instruction = Image.new("RGB", (width, height), (250, 249, 246))
    draw = ImageDraw.Draw(instruction)
    title_font = load_cjk_font(44)
    body_font = load_cjk_font(28)
    x, y = 70, 55
    draw.text((x, y), "豆包 AI 播客生成要求", fill=(28, 45, 66), font=title_font)
    y += 52
    lines = [
        f"主题：{topic}",
        "生成中文简体男女双主持播客，适合抖音中视频。",
        "一位男主持和一位女主持轻松闲聊：一人提问和比喻，一人解释和纠偏。",
        "只能基于后续幻灯片和已确认来源，不得编造、扭曲或夸大事实。",
        "严禁使用：治愈、修复、解决、排毒。",
        "优先使用：减缓病灶扩张、调节相关通路、源头干预、前沿探索、研究线索、临床观察指标、可能相关、仍需更多研究。",
        "不得提供剂量建议、适应症判断、治疗承诺或购买/服用引导。",
        "结尾必须包含：今天聊的都是实验室里的前沿探索，不构成任何诊疗建议，大家的具体情况一定要以主治医生的判断为准。",
    ]
    for line in lines:
        for chunk in wrap_cjk(line, 34):
            draw.text((x, y), chunk, fill=(28, 45, 66), font=body_font)
            y += 38
        y += 8

    pages = [instruction] + [Image.open(path).convert("RGB") for path in images]
    pages[0].save(output, save_all=True, append_images=pages[1:])


def wrap_cjk(text: str, width: int) -> list[str]:
    return [text[i : i + width] for i in range(0, len(text), width)] or [""]


def load_cjk_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        # Windows
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        # macOS
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        # Linux
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    ]
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    raise SystemExit(
        "A CJK font is required to render Chinese text into doubao_input.pdf. "
        "Install Microsoft YaHei/SimHei on Windows, PingFang/Songti on macOS, "
        "or Noto Sans CJK/WenQuanYi on Linux."
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True, type=Path, help="Watermark-free NotebookLM PDF slide deck")
    parser.add_argument("--outdir", required=True, type=Path)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--dpi", type=int, default=200)
    args = parser.parse_args()

    args.outdir.mkdir(parents=True, exist_ok=True)
    output_pdf = args.outdir / "slides.pdf"
    images = render_pdf(args.pdf, args.outdir, args.dpi)
    if args.pdf.resolve() != output_pdf.resolve():
        shutil.copyfile(args.pdf, output_pdf)
    save_contact_sheet(images, args.outdir / "contact_sheet.jpg")
    save_doubao_input(images, args.outdir / "doubao_input.pdf", args.topic)
    print(f"slides={len(images)}")
    print(f"pdf={args.outdir / 'slides.pdf'}")
    print(f"images={args.outdir / 'slides'}")
    print(f"contact_sheet={args.outdir / 'contact_sheet.jpg'}")
    print(f"doubao_input={args.outdir / 'doubao_input.pdf'}")


if __name__ == "__main__":
    main()
