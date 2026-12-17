import os
import unicodedata
from PIL import Image, ImageDraw, ImageFont, ImageColor

try:
    # khatt draws Arabic joined and right to left, from an Arabic font when
    # Inconsolata has no Arabic letters. Other text is still drawn by Pillow.
    from khatt import pillow as text_engine
except ImportError:
    text_engine = None


def _textbbox(draw, text, font):
    if text_engine is not None:
        return text_engine.textbbox(draw, (0, 0), text, font=font)
    return draw.textbbox((0, 0), text, font=font)


def _is_rtl(text):
    """True when the first letter is Arabic or another right-to-left script."""
    for char in text:
        direction = unicodedata.bidirectional(char)
        if direction in ("R", "AL"):
            return True
        if direction == "L":
            return False
    return False

def add_text_bar(image, info, font_size=32, background_color="#000000AA", position="overlay"):
    font_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "Inconsolata.otf")
    font = ImageFont.truetype(font_path, font_size)

    def draw_text(draw, text, font, max_width):
        lines = []
        words = text.split()
        line = []

        for word in words:
            line_width, _ = _textbbox(draw, ' '.join(line + [word]), font)[2:]
            if line and line_width > max_width:
                lines.append(' '.join(line))
                line = [word]
            else:
                line.append(word)

        if line:
            lines.append(' '.join(line))

        return lines

    max_width = image.width
    draw = ImageDraw.Draw(Image.new('RGBA', (1, 1)))  # Dummy image for text sizing
    lines = draw_text(draw, info, font, max_width)

    txt_height = sum([_textbbox(draw, line, font)[3] for line in lines]) + 5  # 5 for padding
    try:
        background_color = ImageColor.getrgb(background_color)
    except ValueError:
        print(f"[iTools] Unknown color specifier: {background_color}, using default.")
        background_color = ImageColor.getrgb("#000000AA")

    txt = Image.new('RGBA', (max_width, txt_height), color=background_color)
    draw = ImageDraw.Draw(txt)

    y = 0
    for line in lines:
        if text_engine is not None:
            # right-to-left lines start at the right edge
            x = max_width - _textbbox(draw, line, font)[2] if _is_rtl(line) else 0
            text_engine.text(draw, (x, y), line, font=font, fill=(255, 255, 255, 255))
        else:
            draw.text((0, y), line, font=font, fill=(255, 255, 255, 255))
        y += _textbbox(draw, line, font)[3]

    if position == "overlay":
        composite = Image.new('RGBA', image.size)
        composite.paste(image, (0, 0))
        composite.paste(txt, (0, image.height - txt_height), mask=txt)
    elif position == "underlay":
        new_height = image.height + txt_height
        composite = Image.new('RGBA', (image.width, new_height))
        composite.paste(image, (0, 0))
        composite.paste(txt, (0, image.height), mask=txt)
    else:
        raise ValueError("Invalid position value. Use 'overlay' or 'underlay'.")

    return composite
