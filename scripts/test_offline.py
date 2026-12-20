import json, os, subprocess, sys, tempfile
from pathlib import Path
from unittest.mock import patch
import shoot, edit, verify

def invoke(mode,credits=30,cost=24,auth=True):
    calls=[]
    def fake(args):
        if 'credits' in args:
            return 0,dict(authenticated=auth,credits=credits)
        calls.append(args[-1])
        if args[-1]=='0':
            return 45,dict(error={'class':'CreditCapExceededError','charged':'no','detail':f'Flow quoted {cost} credits, exceeding the maximum of 0.'})
        Path('shot.mp4').write_bytes(Path('fixture.mp4').read_bytes())
        return 1,{}
    real=subprocess.check_output
    def cli(cmd,**kwargs):
        if cmd[0]=='ffprobe': return real(cmd,**kwargs)
        assert cmd[0]=='fake'
        return b'gflow, version 0.117.0' if '--version' in cmd else b'--max-credits --count --out-file omni-1.2-flash'
    with patch.object(shoot,'call',fake),patch.object(shoot.shutil,'which',return_value='fake'),patch.object(subprocess,'check_output',side_effect=cli),patch.object(sys,'argv',['test',mode,'--image','face.jpg','--line','test','--approve','24']):
        try: shoot.main()
        except SystemExit: pass
    return calls

font_args=sys.argv[1:]
root=Path.cwd()
with tempfile.TemporaryDirectory() as t:
    os.chdir(t)
    Path('face.jpg').touch()
    assert invoke('quote',auth=False)==[]
    for cost in [25,'unknown']:
        assert invoke('quote',cost=cost)==['0'] and not Path('price.json').exists()
        Path('probe').unlink()
    assert invoke('quote')==['0']
    assert invoke('quote')==[]
    with patch('time.time',return_value=json.loads(Path('price.json').read_text())['ts']+900):
        assert invoke('shoot')==[] and not Path('submitted').exists()
    assert invoke('shoot',credits=23)==[]
    with patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired(['private'],900)):
        try: shoot.call(['private'])
        except SystemExit: pass
    assert 'TimeoutExpired' in Path('receipt.jsonl').read_text() and 'private' not in Path('receipt.jsonl').read_text()
    edit.ff('-f','lavfi','-i','color=c=blue:s=640x360:r=30:d=1','-f','lavfi','-i','sine=d=1','-c:v','libx264','-c:a','aac','fixture.mp4')
    assert invoke('shoot')==['24']
    assert invoke('shoot')==[]
    assert Path('submitted').exists() and shoot.inspect_shot()
    assert invoke('quote')==[] and invoke('shoot')==[]
    assert Path('shot.mp4').read_bytes()==Path('fixture.mp4').read_bytes()
    with patch.object(edit.shutil,'which',return_value=None):
        try: edit.synthesize('Tingting','测试')
        except SystemExit as e: assert '--audio' in str(e)
        else: raise AssertionError('missing engines')
    with patch.object(edit.shutil,'which',return_value='mock'),patch.object(subprocess,'check_output',return_value='Other zh_CN'),patch.object(edit,'run') as run,patch.object(edit,'duration',return_value=1):
        run.side_effect=lambda *args: Path('voice.wav').touch()
        assert edit.synthesize('Tingting','测试')=='voice.wav'
        assert run.call_args.args[0]=='espeak-ng'
    edit.ff('-f','lavfi','-i','sine=d=1','demo.wav')
    Path('card.txt').write_text('测试\n离线合成')
    Path('captions.tsv').write_text('0\t900\t测试\n1000\t1850\t旁白\n')
    sys.argv=['test','--draft','drafts','--audio','demo.wav']+sys.argv[1:]
    edit.main()
    data=json.loads(Path('drafts/Presenter/draft_content.json').read_text())
    verify.verify('drafts')
    old=Path('final.mp4').read_bytes()
    Path('fix.tsv').write_text(Path('captions.tsv').read_text().replace('旁白','新旁白'))
    sys.argv=['test','--finish','--revision','next','--captions','fix.tsv','--draft','drafts']+sys.argv[5:]
    edit.main()
    verify.verify('drafts')
    assert '新旁白' in Path('import/speech.srt').read_text()
    assert invoke('shoot')==[]
    os.chdir('..')
    assert '新旁白' not in Path('import/speech.srt').read_text()
    assert Path('final.mp4').read_bytes()==old and Path('submitted').exists()
    try: edit.main()
    except SystemExit as error: assert 'unused' in str(error)
    else: raise AssertionError('overwrote existing revision')
    Path('captions.tsv').write_text('0\t1200\t跨界\n')
    try: edit.titles(json.loads(Path('timeline.json').read_text()))
    except ValueError: pass
    else: raise AssertionError('cross-cut cue accepted')
    assert abs(edit.duration('final.mp4')-data['duration']/1e6)<0.05
    os.chdir(root)
print('PASS')

# Exercise the reader's long-mode template with synthetic sources only.
import shutil, wave
import long
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    template=Path(__file__).resolve().parent.parent/'examples'/'board.json'
    shutil.copyfile(template,'board.json')
    edit.ff('-f','lavfi','-i','color=c=blue:s=640x360:r=24:d=4','-f','lavfi','-i','sine=d=4',
            '-c:v','libx264','-c:a','aac','opening.mp4')
    shutil.copyfile('opening.mp4','closing.mp4')
    for name,freq,length in [('voice',720,5),('music',220,11)]:
        edit.ff('-f','lavfi','-i',f'sine=frequency={freq}:d={length}',name+'.wav')
    with patch.object(sys,'argv',['long.py','board.json','--out','export']+font_args):
        long.main()
    out=Path('export')
    def sound(name):
        with wave.open(str(out/(name+'.wav'))) as src: return src.readframes(src.getnframes())
    a,b,c=map(sound,['on-camera','narration','background'])
    left,right=3*96000,8*96000
    assert any(a[:left]) and not any(a[left:right]) and any(a[right:])
    assert not any(b[:left]) and any(b[left:right]) and not any(b[right:]) and any(c)
    assert '00:00:03,000 --> 00:00:05,000' in (out/'subtitles.srt').read_text()
    def frame(t):
        return subprocess.check_output(['ffmpeg','-v','error','-ss',str(t),'-i',str(out/'clean.mp4'),'-frames:v','1','-f','rawvideo','-'])
    assert frame(3.1)!=frame(6.5)
    os.chdir(root)
print('PASS long mode: separate stems, dynamic card and local caption offsets')
