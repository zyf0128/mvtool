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


def process_video(mp3_file, lrc_file, bg_image, font_name, font_size, ffmpeg_path):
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
        
        generate_video(mp3_path, lrc_lines, bg_path, output_path, selected_font_path)
        
        config.FONT_SIZE = original_font_size
        
        return output_path, f"视频生成成功！字体: {font_name}, 字号: {font_size}"
    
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


custom_css = """
.gradio-container {
    font-family: 'Microsoft YaHei', sans-serif;
}

.lyrics-preview {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    border-radius: 12px;
    border: 1px solid #3a3a5c;
}

.video-output {
    border-radius: 12px;
    overflow: hidden;
}

.section-title {
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

.config-section {
    background: rgba(26, 26, 46, 0.5);
    border-radius: 12px;
    padding: 16px;
    border: 1px solid rgba(255, 255, 255, 0.1);
}

.generate-btn {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    border: none !important;
    box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4) !important;
    transition: all 0.3s ease !important;
}

.generate-btn:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6) !important;
}
"""


with gr.Blocks(title="歌词视频生成器") as demo:
    gr.Markdown(
        """
        <style>
        .gradio-container { font-family: 'Microsoft YaHei', sans-serif; }
        .lyrics-preview { background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); border-radius: 12px; border: 1px solid #3a3a5c; }
        .video-output { border-radius: 12px; overflow: hidden; }
        .generate-btn { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important; border: none !important; box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4) !important; }
        .generate-btn:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6) !important; }
        </style>
        
        # 🎵 抖音歌词视频生成器
        
        上传你的翻唱歌曲和歌词文件，自动生成带歌词字幕的精美视频
        
        ---
        """
    )
    
    ffmpeg_status = "✅ ffmpeg已安装" if check_ffmpeg() else "❌ 未检测到ffmpeg"
    
    with gr.Row():
        with gr.Column(scale=2):
            gr.Markdown("### 📤 文件上传")
            
            mp3_input = gr.Audio(
                type="filepath", 
                label="🎧 上传MP3音频文件"
            )
            
            lrc_input = gr.File(
                label="📝 上传LRC歌词文件", 
                file_types=[".lrc"]
            )
            
            bg_input = gr.Image(
                type="filepath", 
                label="🖼️ 上传背景图片（可选，不上传则使用渐变背景）"
            )
        
        with gr.Column(scale=1):
            gr.Markdown("### 📝 歌词预览")
            lyrics_preview = gr.Textbox(
                label="", 
                lines=12, 
                max_lines=12,
                elem_classes=["lyrics-preview"],
                placeholder="上传LRC歌词文件后预览歌词内容..."
            )
    
    gr.Markdown("---")
    
    with gr.Row():
        with gr.Column():
            gr.Markdown("### ⚙️ 字幕设置")
            
            font_dropdown = gr.Dropdown(
                label="🔤 选择字体",
                choices=font_names,
                value="msyh" if "msyh" in font_names else None,
                interactive=True
            )
            
            font_size_slider = gr.Slider(
                label="📏 字体大小",
                minimum=24,
                maximum=80,
                value=48,
                step=2
            )
        
        with gr.Column():
            gr.Markdown("### 🔧 高级设置")
            
            ffmpeg_input = gr.Textbox(
                label=f"ffmpeg路径 ({ffmpeg_status})", 
                placeholder="例如: C:/ffmpeg/bin/ffmpeg.exe", 
                value=""
            )
    
    gr.Markdown("---")
    
    with gr.Row():
        with gr.Column(scale=2):
            gr.Markdown("### 🎬 生成的视频")
            video_output = gr.Video(
                label="",
                elem_classes=["video-output"]
            )
        
        with gr.Column(scale=1):
            gr.Markdown("### 📊 状态信息")
            status_output = gr.Textbox(
                label="", 
                interactive=False,
                lines=3,
                placeholder="点击生成按钮开始处理..."
            )
    
    generate_btn = gr.Button(
        "🚀 生成视频", 
        variant="primary", 
        size="lg",
        elem_classes=["generate-btn"]
    )
    
    lrc_input.change(parse_and_show_lyrics, inputs=lrc_input, outputs=lyrics_preview)
    
    generate_btn.click(
        process_video,
        inputs=[mp3_input, lrc_input, bg_input, font_dropdown, font_size_slider, ffmpeg_input],
        outputs=[video_output, status_output]
    )


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)