from titles import add_text, preview, titles, standard
import os, argparse, json, subprocess, shutil, math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

def run(*args):
    subprocess.run(list(map(str,args)),check=True)

def ff(*args):
    run('ffmpeg','-loglevel','error','-nostdin','-n',*args)

def duration(file):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',file]))

def draft(folder,plan):
    import pyJianYingDraft as j
    folder.mkdir(parents=True,exist_ok=True)
    s=j.DraftFolder(str(folder.resolve())).create_draft('Presenter',1280,720,30)
    s.append_track(j.TrackSpec(j.TrackType.video))
    s.append_track(j.TrackSpec(j.TrackType.audio))
    for seg in plan:
        tr=j.trange(seg['start_us'],seg['duration_us'])
        s.add_segment(j.VideoSegment(str(Path(seg['video']).resolve()),tr))
        if 'audio' in seg:
            s.add_segment(j.AudioSegment(str(Path(seg['audio']).resolve()),tr))
    add_text(j,s,plan)
    s.save()

def synthesize(voice,text):
    for exe,out,flags in [('say','voice.aiff',['-v',voice,'-o']),
                          ('espeak-ng','voice.wav',['-v','cmn','-w'])]:
        if not shutil.which(exe) or Path(out).exists():
            continue
        try:
            if exe=='say':
                listing=subprocess.check_output(['say','-v','?'],text=True)
                if not any(row.startswith(voice+' ') for row in listing.splitlines()):
                    continue
            run(exe,*flags,out,'--',text)
            if Path(out).is_file() and duration(out)>0:
                return out
        except (OSError,subprocess.CalledProcessError,ValueError):
            continue
    raise SystemExit('找不到可用的中文语音。请传 --audio 录音.wav 或安装中文语音。')

def revision(x):
    if not x.finish or x.prepare or x.export_only:
        raise SystemExit('--revision requires --finish only')
    if x.draft and (x.draft.is_absolute() or '..' in x.draft.parts):
        raise SystemExit('use a relative draft directory inside the revision')
    files={name:Path(name) for name in ('timeline.json','intro.mp4','card.mp4','narration.wav','card.txt')}
    files['captions.tsv']=x.captions or Path('captions.tsv')
    for name in ('shot.mp4','voice.txt','voice.aiff','voice.wav'):
        if Path(name).is_file(): files[name]=Path(name)
    for path in files.values():
        if not path.is_file(): raise SystemExit(f'Missing input: {path}')
    if x.revision.exists(): raise SystemExit('Choose an unused --revision directory')
    x.font=str(Path(x.font).resolve())
    x.revision.mkdir(parents=True)
    (x.revision/'offline-only').touch(exist_ok=False)
    for name,source in files.items():
        shutil.copyfile(source,x.revision/name)
    os.chdir(x.revision)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--start',type=float,default=0)
    p.add_argument('--end',type=float,default=8)
    p.add_argument('--audio',type=Path)
    p.add_argument('--voice',default='Tingting')
    defaults=['/System/Library/Fonts/STHeiti Medium.ttc','/System/Library/Fonts/PingFang.ttc',
              '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','C:/Windows/Fonts/msyh.ttc']
    p.add_argument('--font',default=next((f for f in defaults if Path(f).is_file()),''))
    p.add_argument('--draft',type=Path)
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--finish',action='store_true')
    p.add_argument('--export-only',action='store_true')
    p.add_argument('--revision',type=Path)
    p.add_argument('--captions',type=Path)
    x=p.parse_args()
    if x.captions and not x.revision: p.error('--captions requires --revision')
    if x.revision: revision(x)
    if not x.export_only and (Path('import').exists() or Path('final.mp4').exists()):
        p.error('已有输出，请用 --finish --revision 新目录 --draft drafts')
    if x.export_only:
        if not x.draft: p.error('need --draft')
        return draft(x.draft,json.loads(Path('timeline.json').read_text()))
    if not Path(x.font).is_file():
        p.error('supply --font /absolute/path/to/Chinese.ttf or .ttc')
    if x.finish:
        return finish(x,json.loads(Path('timeline.json').read_text()))
    if duration('shot.mp4')>8.1: p.error('expected one short shot')
    lines=Path('card.txt').read_text().strip().splitlines()
    if not 1<=len(lines)<=3: p.error('1-3 lines')
    im=Image.new('RGB',(1280,720),'#112736')
    draw=ImageDraw.Draw(im)
    im.save('card.png')
    if x.audio is None:
        if not Path('voice.txt').is_file():
            p.error('需要 voice.txt 或 --audio 录音.wav')
        x.audio=synthesize(x.voice,Path('voice.txt').read_text().strip())
    t=math.ceil((duration(x.audio)+0.35)*30)/30
    ff('-i',x.audio,'-af','apad','-t',t,'-ar',48000,'-ac',2,'narration.wav')
    ff('-loop',1,'-framerate',30,'-i','card.png','-t',t,'-pix_fmt','yuv420p','-c:v','libx264','card.mp4')
    if not 0<=x.start<x.end<=8: p.error('invalid cut')
    ff('-ss',x.start,'-i','shot.mp4','-t',round(x.end-x.start,6),'-map','0:v:0','-map','0:a:0','-vf','scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30:start_time=0','-ar',48000,'-ac',2,'-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','intro.mp4')
    n=round(duration('intro.mp4')*1e6)
    plan=[dict(video='intro.mp4',start_us=0,duration_us=n),dict(video='card.mp4',audio='narration.wav',start_us=n,duration_us=round(t*1e6))]
    Path('timeline.json').write_text(json.dumps(plan,indent=2))
    if not x.prepare: finish(x,plan)

def finish(x,plan):
    preview(ff,plan,x.font)
    standard(ff,plan,x.font)
    if x.draft: draft(x.draft,plan)
if __name__=='__main__': main()
