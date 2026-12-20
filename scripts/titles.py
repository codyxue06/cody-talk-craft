"""Absolute millisecond cues, shared by preview and native text tracks."""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw

def titles(plan):
    cut=plan[1]['start_us']
    end=cut+plan[1]['duration_us']
    rows=[]
    for i,line in enumerate(Path('card.txt').read_text().strip().splitlines()):
        if i>=3 or not line.strip() or len(line)>16:
            raise ValueError('card.txt: 1-3 short lines, max 16 characters each')
        rows.append((f'Card {i+1}',cut,end,line,[.54,.17,-.2][i]))
    if not rows: raise ValueError('empty card')
    last=0
    for line in Path('captions.tsv').read_text().splitlines():
        a,b,text=line.split('\t')
        a,b=int(a)*1000,int(b)*1000
        if not (last<=a<b<=end and not a<cut<b and 0<len(text.strip())<=18):
            raise ValueError('invalid or overlapping cue: '+line)
        rows.append(('Speech',a,b,text,-.76))
        last=b
    if not any(k=='Speech' and b<=cut for k,a,b,*_ in rows) or last<=cut:
        raise ValueError('caption both parts')
    return rows

def add_text(j,s,plan):
    tracks={}
    for name,a,b,text,y in titles(plan):
        if name not in tracks:
            tracks[name]=s.append_track(j.TrackSpec(j.TrackType.text,name))
        speech=name=='Speech'
        style=j.TextStyle(size=5 if speech else (8 if name=='Card 1' else 6),
                          align=1,color=(1,.68,.44) if name=='Card 1' else (1,1,1))
        s.add_segment(j.TextSegment(text,j.trange(a,b-a),style=style,
                      border=j.TextBorder() if speech else None,
                      clip_settings=j.ClipSettings(transform_y=y)),tracks[name])

def preview(ff,plan,font,clean=False):
    import tempfile
    inputs=['-i','intro.mp4','-i','card.mp4','-i','narration.wav']
    filters=['[0:v][0:a][1:v][2:a]concat=n=2:v=1:a=1[v0][a]']
    with tempfile.TemporaryDirectory() as tmp:
        layers=[row for row in titles(plan) if not clean or row[0]!='Speech']
        for i,(name,a,b,text,y) in enumerate(layers):
            size=40 if name=='Speech' else (64 if name=='Card 1' else 48)
            im=Image.new('RGBA',(1280,720))
            draw=ImageDraw.Draw(im)
            draw.text((640,round(360*(1-y))),text,font=ImageFont.truetype(font,size),
                      anchor='mm',fill='#FFAC70' if name=='Card 1' else 'white',
                      stroke_width=2 if name=='Speech' else 0,stroke_fill='black')
            path=Path(tmp)/f'{i}.png'
            im.save(path)
            inputs.extend(['-i',path])
            filters.append(f"[v{i}][{3+i}:v]overlay=enable='gte(t,{a/1e6})*lt(t,{b/1e6})'[v{i+1}]")
        if clean:
            filters.append('[a]anullsink')
            ff(*inputs,'-filter_complex',';'.join(filters),'-map',f'[v{len(layers)}]','-an',
               '-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart','import/clean.mp4')
            return
        ff(*inputs,'-filter_complex',';'.join(filters),'-map',f'[v{i+1}]','-map','[a]',
           '-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart','final.mp4')

def stamp(us):
    ms=us//1000
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def standard(ff,plan,font):
    rows=titles(plan)
    out=Path('import')
    out.mkdir()
    cues=[(a,b,text) for name,a,b,text,_ in rows if name=='Speech']
    (out/'speech.srt').write_text(''.join(
        f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n'
        for i,(a,b,text) in enumerate(cues,1)),encoding='utf-8')
    preview(ff,plan,font,clean=True)
    ff('-i','final.mp4','-vn','-ar',48000,'-ac',2,'-c:a','pcm_s16le',
       '-t',(plan[1]['start_us']+plan[1]['duration_us'])/1e6,out/'mix.wav')
