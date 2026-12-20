"""Check the exported files against the editable source cues. No GUI needed."""
from pathlib import Path
import json, subprocess, sys
from titles import titles, stamp

def verify(folder):
    plan=json.loads(Path('timeline.json').read_text())
    d=json.loads((Path(folder)/'Presenter/draft_content.json').read_text())
    total=plan[1]['start_us']+plan[1]['duration_us']
    assert d['duration']==total
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json','final.mp4']))['streams']
    assert {s['codec_type'] for s in streams}=={'audio','video'}
    for s in streams:
        assert abs(float(s['start_time']))<.001 and abs(float(s['duration'])-total/1e6)<.034
    mats={m['id']:m for k in ('videos','audios','texts') for m in d['materials'][k]}
    rows=[]
    media=[]
    for track in d['tracks']:
        last=0
        for seg in track['segments']:
            m=mats[seg['material_id']]
            a=seg['target_timerange']['start']
            b=a+seg['target_timerange']['duration']
            assert last<=a<b<=total
            last=b
            if track['type']=='text':
                rows.append((track['name'],a,b,json.loads(m['content'])['text'],seg['clip']['transform']['y']))
            else:
                f=Path(m['path'])
                assert f.is_file() and f.resolve()==Path(f.name).resolve()
                media.append((f.name,a,b))
    assert rows==titles(plan)
    assert media==[(s[k],s['start_us'],s['start_us']+s['duration_us']) for s in plan for k in ('video','audio') if k in s]
    for i,(_,a,b,_,y) in enumerate(rows):
        for _,c,e,_,z in rows[:i]:
            assert b<=c or e<=a or abs(y-z)>.3
    raw=subprocess.check_output(['ffmpeg','-v','error','-i','card.mp4','-pix_fmt','gray','-f','rawvideo','-'])
    assert raw and max(raw)-min(raw)<=4, 'card background contains detail'
    for f,kind in [('import/clean.mp4','video'),('import/mix.wav','audio')]:
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',f]))['streams']
        assert len(info)==1 and info[0]['codec_type']==kind
        assert abs(float(info[0]['duration'])-total/1e6)<.034
        assert abs(float(info[0].get('start_time',0)))<.001
    cues=Path('import/speech.srt').read_text(encoding='utf-8').strip().split('\n\n')
    expected=[(a,b,text) for k,a,b,text,_ in rows if k=='Speech']
    assert len(cues)==len(expected)
    for i,(cue,(a,b,text)) in enumerate(zip(cues,expected),1):
        assert cue.splitlines()==[str(i),f'{stamp(a)} --> {stamp(b)}',text]
    print('PASS clean video, WAV and UTF-8 SRT',len(cues),'cues')
    print('PASS',total,'us',len(rows),'native text segments',len(media),'media, plain background')

if __name__=='__main__': verify(sys.argv[1])
