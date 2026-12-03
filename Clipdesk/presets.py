"""Caption and framing presets shared by the renderer and visual gallery."""
CAPTIONS = [
    dict(id='clean', name='Clean', color='#FFFFFF', size=18, outline=2, bold=False, alignment=2, box=False),
    dict(id='bold', name='Bold statement', color='#FFFFFF', size=23, outline=3, bold=True, alignment=2, box=False),
    dict(id='mint', name='Mint highlight', color='#A2F3CD', size=21, outline=2, bold=True, alignment=2, box=False),
    dict(id='yellow', name='Golden hour', color='#FFE36D', size=22, outline=3, bold=True, alignment=2, box=False),
    dict(id='box', name='Editorial box', color='#FFFFFF', size=19, outline=2, bold=False, alignment=2, box=True),
    dict(id='center', name='Centre stage', color='#FFFFFF', size=22, outline=3, bold=True, alignment=5, box=False),
    dict(id='minimal', name='Quiet minimal', color='#FFFFFF', size=16, outline=1, bold=False, alignment=2, box=False),
    dict(id='blue', name='Electric blue', color='#A9D4FF', size=21, outline=3, bold=True, alignment=2, box=False),
    dict(id='rose', name='Rose', color='#FFBBCD', size=20, outline=2, bold=True, alignment=2, box=False),
    dict(id='top', name='Top line', color='#FFFFFF', size=19, outline=2, bold=True, alignment=8, box=False),
    dict(id='contrast', name='High contrast', color='#FFFF00', size=23, outline=4, bold=True, alignment=2, box=True),
    dict(id='hindi', name='Devanagari', color='#FFFFFF', size=22, outline=2, bold=True, alignment=2, box=False),
]
LAYOUTS = ['fit', 'fill', 'blur', 'square', 'landscape', 'top', 'bottom', 'portrait']


def seeded_templates():
    return [dict(id='preset-'+style['id'], name=style['name'], color=style['color'], framing='fit',
                 position='right', captions=True, logo=False, caption_style=style['id'], builtin=True)
            for style in CAPTIONS]


def video_filter(framing):
    if framing == 'blur':
        return '[0:v]split[bg][fg];[bg]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,boxblur=20:2[back];[fg]scale=720:1280:force_original_aspect_ratio=decrease[front];[back][front]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30'
    width, height = (1080, 1080) if framing == 'square' else (1280, 720) if framing == 'landscape' else (720, 1280)
    if framing == 'portrait':
        return '[0:v]scale=620:1180:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2:color=0x101513,setsar=1,fps=30'
    if framing == 'fill':
        return f'[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1,fps=30'
    vertical = '0' if framing == 'top' else 'oh-ih' if framing == 'bottom' else '(oh-ih)/2'
    return f'[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:{vertical}:color=0x101513,setsar=1,fps=30'


def subtitle_filter(style, name):
    preset = next((p for p in CAPTIONS if p['id'] == style.get('caption_style')), CAPTIONS[0])
    color = style['color']
    ass_color = '&H00'+color[5:7]+color[3:5]+color[1:3]
    font = 'Noto Sans Devanagari' if preset['id'] == 'hindi' else 'Noto Sans'
    return f",subtitles={name}.srt:fontsdir=fonts:force_style='FontName={font},FontSize={preset['size']},Bold={int(preset['bold'])},Outline={preset['outline']},MarginV=45,Alignment={preset['alignment']},BorderStyle={3 if preset['box'] else 1},PrimaryColour={ass_color}'"
