import re


def parse_lrc(lrc_content):
    lines = parse_lrc_manual(lrc_content)
    lines.sort(key=lambda x: x['time'])
    return lines


def parse_lrc_manual(lrc_content):
    lines = []
    time_tag_pattern = re.compile(r'\[(\d{2}):(\d{2})\.(\d{2,3})\]')
    
    for line in lrc_content.split('\n'):
        matches = time_tag_pattern.findall(line)
        text = time_tag_pattern.sub('', line).strip()
        
        if matches and text:
            for match in matches:
                minutes = int(match[0])
                seconds = int(match[1])
                milliseconds = int(match[2])
                
                if len(match[2]) == 2:
                    milliseconds *= 10
                
                total_time = minutes * 60 + seconds + milliseconds / 1000
                lines.append({'time': total_time, 'text': text})
    
    return lines