"""Offline storyboard renderer. Times in seconds, cuts on a 24 fps grid."""
import argparse
import json

from pathlib import Path
import subprocess
import tempfile
import wave
from PIL import Image, ImageDraw, ImageFont
from titles import stamp

FF=['ffmpeg','-nostdin','-v','error','-xerror','-n']
ENC=['-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709']
FPS=24
SR=48000
ROLES=('on-camera','narration')
FONTS=['/System/Library/Fonts/STHeiti Medium.ttc','/System/Library/Fonts/PingFang.ttc',
       '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','C:/Windows/Fonts/msyh.ttc']

def run(args):
    subprocess.run(FF+list(map(str,args)),check=True)

def stream(args,images):
    with subprocess.Popen(FF+list(map(str,args)),stdin=subprocess.PIPE) as proc:
        for image in images:
            proc.stdin.write(image)
    if proc.returncode:
        raise RuntimeError('Video encoder failed')

def pcm(file,offset,n,gain):
    if not file.is_file() or offset<0 or not 0<=gain<=4:
        raise ValueError(f'Invalid audio source, offset or gain: {file.name}')
    data=subprocess.check_output(FF+['-ss',str(offset),'-i',str(file),'-map','0:a:0','-t',str(n/SR),
                                      '-af',f'volume={gain}','-ar',str(SR),'-ac','1','-f','s16le','-'])
    if not data: raise ValueError(f'Empty audio: {file.name}')
    return data[:2*n].ljust(2*n,b'\0')

def wav(file,data):
    with wave.open(str(file),'wb') as f:
        f.setparams((1,2,SR,0,'NONE','not compressed'))
        f.writeframes(data)

def card(lines,count,font):
    if not isinstance(lines,list) or not 1<=len(lines)<=4:
        raise ValueError('card needs a title and up to three points')
    base=Image.new('RGB',(1280,720),'#102635')
    draw=ImageDraw.Draw(base)
    for i,text in enumerate(lines):
        face=ImageFont.truetype(font,65 if not i else 46)
        if not text.strip() or '\n' in text or draw.textlength(text,font=face)>1040:
            raise ValueError(f'Shorten card text: {text}')
        draw.text((100,93+112*i),text,font=face,fill='#ffb477' if not i else '#f7f2e9')
    for frame in range(count):
        im=base.copy()
        d=ImageDraw.Draw(im)
        for i in range(len(lines)):
            progress=min(1,max(0,(frame/count-i*.65/len(lines))/.13))
            y=93+112*i
            if progress<1:
                d.rectangle((100+1080*progress,y,1200,y+105),fill='#102635')
        d.rectangle((100,555,100+1080*(frame+1)/count,561),fill='#ffb477')
        yield im.tobytes()

def strip(cues,total,font):
    blank=bytes(1280*144*4)
    pos=0
    for start,end,text in cues:
        first,last=round(start*FPS/1000),round(end*FPS/1000)
        if first>=last: raise ValueError('Caption shorter than a frame')
        while pos<first:
            yield blank
            pos+=1
        im=Image.new('RGBA',(1280,144))
        draw=ImageDraw.Draw(im)
        for size in range(42,23,-2):
            face=ImageFont.truetype(font,size)
            x,y,r,b=draw.multiline_textbbox((0,0),text,font=face,stroke_width=3)
            if r-x<=1190 and b-y<=112: break
        else: raise ValueError(f'Shorten caption: {text}')
        draw.multiline_text(((1280-r-x)/2,(124-b-y)/2),text,font=face,align='center',
                            fill='white',stroke_width=3,stroke_fill='#101820')
        pixels=im.tobytes()
        while pos<last:
            yield pixels
            pos+=1
    while pos<total:
        yield blank
        pos+=1

def render(board,out,font,tmp):
    spec=json.loads(board.read_text(encoding='utf-8'))
    root=board.parent
    tracks={k:bytearray() for k in ROLES}
    cues=[]
    cuts=[]
    total=0
    for index,s in enumerate(spec['scenes']):
        role=s['role']
        n=s.get('frames') if 'frames' in s else round(s['duration']*FPS)
        if type(n)!=int or n<1 or role not in ROLES or not s['cues']:
            raise ValueError(f'Invalid scene {index+1}')
        start=total/FPS
        for a,b,text in s['cues']:
            lo,hi=round((start+a)*1000),round((start+b)*1000)
            if not (0<=a<b<=n/FPS+.0005 and lo<hi and (not cues or lo>=cues[-1][1])
                    and text.strip() and '\n\n' not in text):
                raise ValueError(f'Invalid caption at scene {index+1}: {text}')
            cues.append((lo,hi,text.strip()))
        offset=s.get('in',0)
        if offset<0: raise ValueError('Negative in point')
        file=tmp/f'{index}.mp4'
        if 'video' in s:
            source=(root/s['video']).resolve()
            if not source.is_file(): raise FileNotFoundError(source)
            run(['-ss',offset,'-i',source,'-map','0:v:0','-an','-vf',
                 'fps=24:start_time=0,scale=1280:720:force_original_aspect_ratio=decrease:out_range=tv:out_color_matrix=bt709,format=yuv420p,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1',
                 '-frames:v',n,*ENC,file])
        elif role=='narration':
            stream(['-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',FPS,'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv',*ENC,file],
                   card(s['card'],n,font))
        else: raise ValueError('Missing on-camera video')
        actual=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
                                        '-show_entries','stream=nb_frames','-of','json',str(file)])
        if int(json.loads(actual)['streams'][0]['nb_frames'])!=n:
            raise ValueError(f'Scene {index+1}: source does not cover requested frames')
        samples=n*(SR//FPS)
        if not s.get('audio') and not s.get('video'):
            raise ValueError(f'Scene {index+1}: provide a narration recording')
        audio=s.get('audio') or s['video']
        a_in=s.get('audio_in',0 if 'audio' in s else offset)
        chunk=pcm((root/audio).resolve(),a_in,samples,s.get('gain',1))
        for k in tracks:
            tracks[k].extend(chunk if role==k else bytes(len(chunk)))
        cuts.append(dict(scene=index+1,role=role,start_frame=total,frames=n))
        total+=n
    if not total: raise ValueError('Empty storyboard')
    bg=spec.get('background')
    tracks['background']=pcm((root/bg).resolve(),0,total*2000,spec.get('background_gain',.12)) if bg else bytes(total*4000)
    listing=tmp/'list.txt'
    listing.write_text(''.join(f"file '{i}.mp4'\n" for i in range(len(cuts))))
    out.mkdir(parents=True,exist_ok=False)
    clean=out/'clean.mp4'
    run(['-f','concat','-safe','1','-i',listing,'-an','-c:v','copy',clean])
    args=['-i',clean,'-f','rawvideo','-pix_fmt','rgba','-s','1280x144','-r',FPS,'-i','-']
    mix=[]
    for name,data in tracks.items():
        path=out/(name+'.wav')
        wav(path,data)
        mix+=['-i',str(path)]
    # Reclock the limited audio by sample count before muxing AAC.
    audio=subprocess.check_output(FF+mix+['-filter_complex','amix=inputs=3:normalize=0,alimiter=limit=0.95:level=0:latency=1','-f','s16le','-'])
    if len(audio)!=total*4000: raise ValueError('Mix sample count mismatch')
    wav(tmp/'mix.wav',audio)
    args+=['-i',tmp/'mix.wav']
    (out/'subtitles.srt').write_text(''.join(f'{i}\n{stamp(a*1000)} --> {stamp(b*1000)}\n{text}\n\n'
                                  for i,(a,b,text) in enumerate(cues,1)),encoding='utf-8')
    stream(args+['-filter_complex',f'[0:v]setpts=N/(24*TB)[base];[base][1:v]overlay=0:576:shortest=1,trim=end_frame={total}[v]',
                 '-map','[v]','-map','2:a:0',*ENC,'-c:a','aac','-b:a','192k','-movflags','+faststart',out/'final.mp4'],
           strip(cues,total,font))
    return dict(fps=FPS,frames=total,seconds=total/FPS,cuts=cuts,captions=len(cues))

def verify(out,report):
    for name in ('clean.mp4','final.mp4','on-camera.wav','narration.wav','background.wav'):
        path=out/name
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
        streams=info['streams']
        expected=['audio'] if name.endswith('.wav') else ['video']+(['audio'] if name=='final.mp4' else [])
        if [s['codec_type'] for s in streams]!=expected: raise ValueError(f'{name}: tracks')
        for s in streams:
            if abs(float(s['duration'])-report['seconds'])>.04 or abs(float(s.get('start_time',0)))>.001:
                raise ValueError(f'{name}: timing')
            if s['codec_type']=='video' and int(s['nb_frames'])!=report['frames']: raise ValueError('Wrong frame count')
            if name.endswith('.wav') and int(s['duration_ts'])!=report['frames']*2000: raise ValueError('Wrong samples')
        run(['-i',path,'-map','0','-f','null','-'])
    if len((out/'subtitles.srt').read_text(encoding='utf-8').strip().split('\n\n'))!=report['captions']:
        raise ValueError('Invalid SRT')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('board',type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--font',default=next((f for f in FONTS if Path(f).is_file()),''))
    x=p.parse_args()
    if x.out.exists(): p.error('Use a new output folder')
    if not Path(x.font).is_file(): p.error('Supply --font with a local Chinese font')
    with tempfile.TemporaryDirectory() as t:
        report=render(x.board,x.out,x.font,Path(t))
    verify(x.out,report)
    (x.out/'timeline.json').write_text(json.dumps(report,indent=2))
    print('PASS full decode:',report['frames'],'frames,',report['seconds'],'seconds,',report['captions'],'cues')

if __name__=='__main__': main()
