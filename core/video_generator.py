import os
import subprocess
import shutil
import config
from PIL import Image, ImageDraw, ImageFont


def get_ffmpeg_path():
    return os.environ.get('FFMPEG_PATH', 'ffmpeg')


def get_font_path():
    font_paths = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simkai.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for path in font_paths:
        if os.path.exists(path):
            return path
    return None


def get_system_fonts():
    fonts = {}
    font_dirs = [
        "C:/Windows/Fonts",
        os.path.expanduser("~/AppData/Local/Microsoft/Windows/Fonts"),
    ]
    
    for font_dir in font_dirs:
        if not os.path.exists(font_dir):
            continue
        
        for filename in os.listdir(font_dir):
            if filename.lower().endswith(('.ttf', '.ttc', '.otf')):
                font_name = os.path.splitext(filename)[0]
                font_path = os.path.join(font_dir, filename)
                fonts[font_name] = font_path
    
    return sorted(fonts.items())


def check_ffmpeg():
    try:
        result = subprocess.run([get_ffmpeg_path(), "-version"], capture_output=True, text=True)
        return result.returncode == 0
    except Exception:
        return False


def create_gradient_background(width, height):
    from PIL import Image
    frame = Image.new('RGBA', (width, height))
    pixels = frame.load()
    
    colors = [
        (30, 30, 60),
        (60, 30, 80),
        (100, 40, 100),
        (140, 50, 120),
        (180, 60, 140),
    ]
    
    for y in range(height):
        ratio = y / height
        color_index = int(ratio * (len(colors) - 1))
        next_color_index = min(color_index + 1, len(colors) - 1)
        local_ratio = (ratio * (len(colors) - 1)) % 1
        
        r1, g1, b1 = colors[color_index]
        r2, g2, b2 = colors[next_color_index]
        
        r = int(r1 * (1 - local_ratio) + r2 * local_ratio)
        g = int(g1 * (1 - local_ratio) + g2 * local_ratio)
        b = int(b1 * (1 - local_ratio) + b2 * local_ratio)
        
        for x in range(width):
            pixels[x, y] = (r, g, b, 255)
    
    return frame


def draw_text_normal(draw, text, x, y, font, font_color, shadow_color, shadow_offset):
    draw.text((x + shadow_offset, y + shadow_offset), text, font=font, fill=shadow_color)
    draw.text((x, y), text, font=font, fill=font_color)


def draw_text_gradient(draw, text, x, y, font):
    gradient_colors = [(255, 100, 150), (200, 100, 255), (100, 150, 255)]
    text_bbox = draw.textbbox((0, 0), text, font=font)
    text_height = text_bbox[3] - text_bbox[1]
    
    for i, color in enumerate(gradient_colors):
        offset_y = int(i * text_height / len(gradient_colors))
        alpha = int(255 * (1 - i / len(gradient_colors)))
        draw.text((x, y + offset_y), text, font=font, fill=(color[0], color[1], color[2], alpha))
    
    draw.text((x, y), text, font=font, fill=(255, 255, 255))


def draw_text_stroke(draw, text, x, y, font):
    stroke_color = (0, 0, 0)
    fill_color = (255, 255, 255)
    stroke_width = 3
    
    for dx in [-stroke_width, 0, stroke_width]:
        for dy in [-stroke_width, 0, stroke_width]:
            if dx != 0 or dy != 0:
                draw.text((x + dx, y + dy), text, font=font, fill=stroke_color)
    
    draw.text((x, y), text, font=font, fill=fill_color)


def draw_text_glow(draw, text, x, y, font):
    glow_color = (255, 100, 200)
    fill_color = (255, 255, 255)
    
    for radius in [15, 10, 5]:
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                if dx * dx + dy * dy <= radius * radius:
                    alpha = int(255 * (1 - (dx * dx + dy * dy) / (radius * radius)))
                    draw.text((x + dx, y + dy), text, font=font, fill=(glow_color[0], glow_color[1], glow_color[2], alpha // 3))
    
    draw.text((x, y), text, font=font, fill=fill_color)


def draw_text_double(draw, text, x, y, font):
    stroke_color = (50, 50, 150)
    shadow_color = (0, 0, 0)
    fill_color = (255, 255, 255)
    
    for dx in [-2, 0, 2]:
        for dy in [-2, 0, 2]:
            if dx != 0 or dy != 0:
                draw.text((x + dx, y + dy), text, font=font, fill=stroke_color)
    
    draw.text((x + 3, y + 3), text, font=font, fill=shadow_color)
    draw.text((x, y), text, font=font, fill=fill_color)


def render_lyric_frame(text, bg_image, font_path=None, style="normal"):
    width, height = config.VIDEO_WIDTH, config.VIDEO_HEIGHT
    
    if bg_image:
        bg = Image.open(bg_image).convert('RGBA')
        bg_ratio = bg.width / bg.height
        target_ratio = width / height
        
        if bg_ratio > target_ratio:
            new_width = width
            new_height = int(width / bg_ratio)
        else:
            new_height = height
            new_width = int(height * bg_ratio)
        
        bg = bg.resize((new_width, new_height), Image.LANCZOS)
        frame = Image.new('RGBA', (width, height), (0, 0, 0, 255))
        
        offset_x = (width - new_width) // 2
        offset_y = (height - new_height) // 2
        frame.paste(bg, (offset_x, offset_y))
    else:
        frame = create_gradient_background(width, height)
    
    draw = ImageDraw.Draw(frame)
    
    if font_path is None:
        font_path = get_font_path()
    
    try:
        font = ImageFont.truetype(font_path, config.FONT_SIZE)
    except Exception:
        font = ImageFont.load_default()
    
    text_bbox = draw.textbbox((0, 0), text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]
    
    x = (width - text_width) // 2
    
    if config.LYRICS_POSITION == "bottom":
        y = height - config.LYRICS_HEIGHT - text_height // 2
    elif config.LYRICS_POSITION == "center":
        y = (height - text_height) // 2
    else:
        y = config.LYRICS_HEIGHT - text_height // 2
    
    if style == "gradient":
        draw_text_gradient(draw, text, x, y, font)
    elif style == "stroke":
        draw_text_stroke(draw, text, x, y, font)
    elif style == "glow":
        draw_text_glow(draw, text, x, y, font)
    elif style == "double":
        draw_text_double(draw, text, x, y, font)
    else:
        draw_text_normal(draw, text, x, y, font, config.FONT_COLOR, config.SHADOW_COLOR, config.SHADOW_OFFSET)
    
    return frame


def generate_video(mp3_path, lrc_lines, bg_image, output_path, font_path=None, style="normal"):
    temp_frames_dir = None
    
    try:
        if not os.path.exists(config.TEMP_DIR):
            os.makedirs(config.TEMP_DIR)
        
        if not os.path.exists(config.OUTPUT_DIR):
            os.makedirs(config.OUTPUT_DIR)
        
        temp_frames_dir = os.path.join(config.TEMP_DIR, "frames")
        if os.path.exists(temp_frames_dir):
            shutil.rmtree(temp_frames_dir)
        os.makedirs(temp_frames_dir)
        
        ffmpeg_path = get_ffmpeg_path()
        ffprobe_path = ffmpeg_path.replace('ffmpeg', 'ffprobe') if 'ffmpeg' in ffmpeg_path else 'ffprobe'
        result = subprocess.run(
            [ffprobe_path, "-v", "quiet", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", mp3_path],
            capture_output=True, text=True
        )
        if result.stdout and result.stdout.strip():
            audio_duration = float(result.stdout.strip())
        else:
            result2 = subprocess.run(
                [ffprobe_path, "-v", "quiet", "-i", mp3_path, "-show_format", "-print_format", "json"],
                capture_output=True, text=True
            )
            if result2.stdout:
                import json
                try:
                    info = json.loads(result2.stdout)
                    audio_duration = float(info['format']['duration'])
                except:
                    audio_duration = 300
            else:
                audio_duration = 300
        
        total_frames = int(audio_duration * config.FPS)
        
        if font_path is None:
            font_path = get_font_path()
        
        current_lyric_index = 0
        for frame_num in range(total_frames):
            current_time = frame_num / config.FPS
            
            while (current_lyric_index + 1 < len(lrc_lines) and
                   current_time >= lrc_lines[current_lyric_index + 1]['time']):
                current_lyric_index += 1
            
            if current_lyric_index < len(lrc_lines) and current_time >= lrc_lines[current_lyric_index]['time']:
                text = lrc_lines[current_lyric_index]['text']
            else:
                text = ""
            
            frame = render_lyric_frame(text, bg_image, font_path, style)
            
            frame_path = os.path.join(temp_frames_dir, f"frame_{frame_num:06d}.png")
            frame.save(frame_path)
        
        temp_video_path = os.path.join(config.TEMP_DIR, "temp_video.mp4")
        
        ffmpeg_cmd = [
            ffmpeg_path,
            "-framerate", str(config.FPS),
            "-i", os.path.join(temp_frames_dir, "frame_%06d.png"),
            "-i", mp3_path,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-y",
            temp_video_path
        ]
        
        result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg command failed: {result.stderr}")
        
        if os.path.exists(output_path):
            os.remove(output_path)
        shutil.move(temp_video_path, output_path)
        
        return output_path
    
    except Exception as e:
        if temp_frames_dir and os.path.exists(temp_frames_dir):
            try:
                shutil.rmtree(temp_frames_dir)
            except:
                pass
        raise
    
    finally:
        if temp_frames_dir and os.path.exists(temp_frames_dir):
            try:
                shutil.rmtree(temp_frames_dir)
            except:
                pass