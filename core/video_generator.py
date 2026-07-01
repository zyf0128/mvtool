import os
import subprocess
import shutil
import config
from PIL import Image, ImageDraw, ImageFont


FFMPEG_PATH = os.environ.get('FFMPEG_PATH', getattr(config, 'FFMPEG_PATH', 'ffmpeg'))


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
        result = subprocess.run([FFMPEG_PATH, "-version"], capture_output=True, text=True)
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


def render_lyric_frame(text, bg_image, font_path=None):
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
    
    draw.text((x + config.SHADOW_OFFSET, y + config.SHADOW_OFFSET), text, font=font, fill=config.SHADOW_COLOR)
    draw.text((x, y), text, font=font, fill=config.FONT_COLOR)
    
    return frame


def generate_video(mp3_path, lrc_lines, bg_image, output_path, font_path=None):
    if not os.path.exists(config.TEMP_DIR):
        os.makedirs(config.TEMP_DIR)
    
    if not os.path.exists(config.OUTPUT_DIR):
        os.makedirs(config.OUTPUT_DIR)
    
    temp_frames_dir = os.path.join(config.TEMP_DIR, "frames")
    if os.path.exists(temp_frames_dir):
        shutil.rmtree(temp_frames_dir)
    os.makedirs(temp_frames_dir)
    
    try:
        ffprobe_path = FFMPEG_PATH.replace('ffmpeg', 'ffprobe') if 'ffmpeg' in FFMPEG_PATH else 'ffprobe'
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
    except Exception as e:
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
        
        frame = render_lyric_frame(text, bg_image, font_path)
        
        frame_path = os.path.join(temp_frames_dir, f"frame_{frame_num:06d}.png")
        frame.save(frame_path)
    
    temp_video_path = os.path.join(config.TEMP_DIR, "temp_video.mp4")
    
    ffmpeg_cmd = [
        FFMPEG_PATH,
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
    
    subprocess.run(ffmpeg_cmd, check=True)
    
    if os.path.exists(output_path):
        os.remove(output_path)
    shutil.move(temp_video_path, output_path)
    
    shutil.rmtree(temp_frames_dir)
    
    return output_path