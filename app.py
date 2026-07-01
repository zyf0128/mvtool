import os
import gradio as gr
from core.lrc_parser import parse_lrc
from core.video_generator import generate_video, check_ffmpeg, get_system_fonts


def get_file_path(file_obj):
    if isinstance(file_obj, str):
        return file_obj
    elif hasattr(file_obj, 'name'):
        return file_obj.name
    elif hasattr(file_obj, 'path'):
        return file_obj.path
    return None


fonts = get_system_fonts()
font_names = [name for name, path in fonts]
font_paths = {name: path for name, path in fonts}

LYRIC_STYLES = [
    ("普通", "normal"),
    ("渐变", "gradient"),
    ("描边", "stroke"),
    ("发光", "glow"),
    ("双层", "double"),
]


def process_video(mp3_file, lrc_file, bg_image, font_name, font_size, lyric_style, ffmpeg_path):
    if not check_ffmpeg():
        return None, "错误: 未检测到ffmpeg。请安装ffmpeg并配置环境变量，或在下方输入ffmpeg路径"
    
    if ffmpeg_path:
        os.environ['FFMPEG_PATH'] = ffmpeg_path
    
    mp3_path = get_file_path(mp3_file)
    if mp3_path is None:
        return None, "请上传MP3音频文件"
    
    lrc_path = get_file_path(lrc_file)
    if lrc_path is None:
        return None, "请上传LRC歌词文件"
    
    try:
        with open(lrc_path, 'r', encoding='utf-8') as f:
            lrc_content = f.read()
        
        lrc_lines = parse_lrc(lrc_content)
        
        if not lrc_lines:
            return None, "无法解析歌词文件，请检查格式"
        
        bg_path = get_file_path(bg_image) if bg_image else None
        
        selected_font_path = font_paths.get(font_name) if font_name else None
        
        import config
        original_font_size = config.FONT_SIZE
        config.FONT_SIZE = font_size
        
        output_path = os.path.join("output", "output_video.mp4")
        
        generate_video(mp3_path, lrc_lines, bg_path, output_path, selected_font_path, lyric_style)
        
        config.FONT_SIZE = original_font_size
        
        style_name = dict(LYRIC_STYLES).get(lyric_style, lyric_style)
        return output_path, f"视频生成成功！字体: {font_name}, 字号: {font_size}, 样式: {style_name}"
    
    except Exception as e:
        return None, f"生成失败: {str(e)}"


def parse_and_show_lyrics(lrc_file):
    if lrc_file is None:
        return "请上传LRC歌词文件"
    
    lrc_path = get_file_path(lrc_file)
    if lrc_path is None:
        return "无法获取歌词文件路径"
    
    try:
        with open(lrc_path, 'r', encoding='utf-8') as f:
            lrc_content = f.read()
        
        lrc_lines = parse_lrc(lrc_content)
        
        if not lrc_lines:
            return "无法解析歌词文件，请检查格式"
        
        result = ""
        for line in lrc_lines:
            time_str = f"{int(line['time'] // 60):02d}:{int(line['time'] % 60):02d}.{int((line['time'] % 1) * 100):02d}"
            result += f"[{time_str}] {line['text']}\n"
        
        return result
    
    except Exception as e:
        return f"解析失败: {str(e)}"


with gr.Blocks(title="歌词视频生成器") as demo:
    gr.Markdown("# 🎵 抖音歌词视频生成器")
    gr.Markdown("上传翻唱歌曲和歌词，一键生成精美视频")
    
    ffmpeg_status = "✅ ffmpeg已安装" if check_ffmpeg() else "❌ 未检测到ffmpeg"
    
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### 📤 素材上传")
            
            mp3_input = gr.Audio(type="filepath", label="音频文件")
            
            lrc_input = gr.File(label="歌词文件", file_types=[".lrc"])
            
            bg_input = gr.Image(type="filepath", label="背景图片")
            
            gr.Markdown("---")
            
            gr.Markdown("### 📝 歌词预览")
            lyrics_preview = gr.Textbox(
                label="",
                lines=8,
                max_lines=8,
                placeholder="上传歌词文件后预览..."
            )
        
        with gr.Column(scale=2):
            gr.Markdown("### 🎬 视频预览")
            video_output = gr.Video(label="", height=500)
            
            gr.Markdown("---")
            
            generate_btn = gr.Button("🚀 生成视频", variant="primary", size="lg")
            
            status_output = gr.Textbox(
                label="",
                interactive=False,
                lines=2,
                placeholder="点击生成按钮开始处理..."
            )
        
        with gr.Column(scale=1):
            gr.Markdown("### ⚙️ 字幕样式")
            
            style_radio = gr.Radio(
                label="选择样式",
                choices=LYRIC_STYLES,
                value="normal"
            )
            
            gr.Markdown("---")
            
            gr.Markdown("### 🔤 字体设置")
            
            font_dropdown = gr.Dropdown(
                label="字体",
                choices=font_names,
                value="msyh" if "msyh" in font_names else None,
                interactive=True
            )
            
            font_size_slider = gr.Slider(
                label="字号",
                minimum=24,
                maximum=80,
                value=48,
                step=2
            )
            
            gr.Markdown("---")
            
            gr.Markdown("### 🔧 高级设置")
            
            ffmpeg_input = gr.Textbox(
                label=f"ffmpeg路径",
                placeholder="例如: C:/ffmpeg/bin/ffmpeg.exe",
                value=""
            )
            gr.Markdown(f"{ffmpeg_status}")
    
    lrc_input.change(parse_and_show_lyrics, inputs=lrc_input, outputs=lyrics_preview)
    
    generate_btn.click(
        process_video,
        inputs=[mp3_input, lrc_input, bg_input, font_dropdown, font_size_slider, style_radio, ffmpeg_input],
        outputs=[video_output, status_output]
    )


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7862)