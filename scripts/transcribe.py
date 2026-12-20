"""Generate a first-pass subtitle file from prepared local audio only."""
import argparse
import json
from pathlib import Path
import subprocess

def cues(words, start_us, duration_us):
    floor=(start_us+999)//1000
    limit=(start_us+duration_us)//1000
    line=''
    end=floor
    for word in words:
        text=''.join(word.word.split())
        if not text:
            continue
        a=max(floor, round(start_us/1000+word.start*1000))
        b=min(limit, round(start_us/1000+word.end*1000))
        if line and (len(line+text)>18 or a-end>=200):
            yield begin,end,line
            line=''
        if not line:
            begin=max(end,a)
        line+=text
        end=max(end,b)
    if line:
        yield begin,end,line

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--model',default='small')
    p.add_argument('--out',type=Path,default=Path('captions.tsv'))
    x=p.parse_args()
    if x.out.exists(): p.error('choose a new --out file')
    from faster_whisper import WhisperModel
    import numpy as np
    try:
        model=WhisperModel(x.model,device='cpu',compute_type='int8',local_files_only=True)
    except (OSError,ValueError,RuntimeError):
        p.error('provide --model with a local CTranslate2 Whisper model directory')
    plan=json.loads(Path('timeline.json').read_text())
    result=[]
    for seg in plan:
        source=seg.get('audio',seg['video'])
        raw=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',source,'-map','0:a:0',
                                     '-ac','1','-ar','16000','-f','f32le','-'])
        audio=np.frombuffer(raw,dtype='<f4')
        if abs(len(audio)/16000-seg['duration_us']/1e6)>.05:
            p.error(f'{source}: timeline and audio duration differ')
        parts,_=model.transcribe(audio,language='zh',word_timestamps=True,condition_on_previous_text=False)
        words=(w for part in parts for w in part.words)
        rows=list(cues(words,seg['start_us'],seg['duration_us']))
        if not rows or any(a>=b or len(t)>18 for a,b,t in rows):
            p.error(f'{source}: unreliable timing, transcribe manually')
        result.extend(rows)
    with x.out.open('x',encoding='utf-8') as f:
        for a,b,text in result: print(a,b,text,sep='\t',file=f)
    print('Review against intro.mp4 and narration.wav before export:',x.out)

if __name__=='__main__': main()
