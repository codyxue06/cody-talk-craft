"""Single shot, fail closed. Run in a new work directory."""
import argparse, datetime, hashlib, json, re, shutil, subprocess, time
from pathlib import Path

def log(**fields):
    row = dict(time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'), **fields)
    print(json.dumps(row), flush=True)
    with open('receipt.jsonl','a') as f:
        print(json.dumps(row), file=f)

def call(args):
    t=time.monotonic()
    try:
        p=subprocess.run(args, capture_output=True, timeout=900)
    except (subprocess.TimeoutExpired,KeyboardInterrupt,OSError) as exc:
        log(error=type(exc).__name__,seconds=round(time.monotonic()-t,2),
            phase='balance' if 'credits' in args else 'request',outcome='unknown')
        raise SystemExit('Interrupted. Keep locks. Reconcile before any further action.') from None
    log(rc=p.returncode, seconds=round(time.monotonic()-t,2))
    try:
        return p.returncode,json.loads(p.stdout)
    except ValueError:
        raise SystemExit('No JSON. Stop and reconcile in Flow.')

def balance(cli):
    rc,d=call(cli+['credits','user','--json'])
    n=d.get('credits')
    if rc or d.get('authenticated') is not True or type(n)!=int:
        raise SystemExit('Check login with gflow auth login --browser chrome or consult wrapper owner.')
    log(authenticated=True, credits=n)
    return n

def quote(d):
    e=d.get('error',{})
    if e.get('class')=='CreditCapExceededError' and e.get('charged')=='no':
        m=re.search(r'Flow quoted (\d+) credits, exceeding the maximum of 0\.',e.get('detail',''))
        if m:
            return int(m[1])
    return None

def inspect_shot():
    file=Path('shot.mp4')
    ok=False
    if file.is_file():
        try:
            info=json.loads(subprocess.check_output(
                ['ffprobe','-v','error','-show_streams','-of','json',str(file)],
                stderr=subprocess.DEVNULL,timeout=20))
            streams={s['codec_type']:float(s.get('duration',0)) for s in info['streams']}
            if all(0<streams.get(k,0)<=8.1 for k in ('audio','video')) and abs(streams['audio']-streams['video'])<.15:
                ok=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(file),
                                   '-map','0:v:0','-map','0:a:0','-f','null','-'],
                                  capture_output=True,timeout=60).returncode==0
        except (OSError,ValueError,KeyError,subprocess.SubprocessError):
            pass
    log(file=file.is_file(),decodable=ok)
    return ok

def main():
    a=argparse.ArgumentParser()
    a.add_argument('action',choices=['check','quote','shoot','inspect'])
    a.add_argument('--image',type=Path)
    a.add_argument('--line')
    a.add_argument('--project')
    a.add_argument('--prefix',action='append',default=[])
    a.add_argument('--approve',type=int)
    x=a.parse_args()
    if x.action=='inspect':
        if not inspect_shot(): raise SystemExit('无法验证素材。保留锁，查历史取回原片，不要重拍。')
        print('本地解码通过。另行核对扣费和内容后可离线剪辑，不要重新提交。')
        return
    if Path('offline-only').exists(): raise SystemExit('Offline revision. Do not submit.')
    g=shutil.which('gflow')
    if not g:
        raise SystemExit('See SKILL.md. Install gflow-cli from PyPI via uv.')
    v=subprocess.check_output([g,'--version'],stderr=subprocess.DEVNULL).decode().strip()
    if not re.fullmatch(r'gflow, version 0\.117\.0',v):
        raise SystemExit('Unsupported version. Keep existing installation and use isolated environment.')
    cli=[g]+x.prefix
    h=subprocess.check_output(cli+['video','i2v','--help']).decode()
    if not all(k in h for k in ('--max-credits','--count','--out-file','omni-1.2-flash')):
        raise SystemExit('Unsupported CLI')
    log(action=x.action,version=v)
    if x.action!='check' and (Path('submitted').exists() or Path('shot.mp4').exists()
                              or (x.action=='quote' and Path('probe').exists())):
        raise SystemExit('Already attempted. Keep locks.')
    n=balance(cli)
    if x.action=='check': return
    if not x.image or not x.image.is_file() or not x.line or n<1:
        raise SystemExit('Need credits, image and line')
    prompt='Locked camera. Same person speaks naturally in Mandarin, exactly: “'+x.line+'” Finish by second seven. No other speech, no music, no subtitles, no text.'
    args=cli+['video','i2v','--initial-frame',str(x.image.resolve()),prompt,'--model','omni-1.2-flash','--duration','8','--resolution','720p','--aspect','16:9','--count','1','--out-file',str(Path('shot.mp4').resolve()),'--json']
    if x.project: args+=['--project',x.project]
    key=hashlib.sha256(x.image.read_bytes()+json.dumps(args).encode()).hexdigest()
    if Path('shot.mp4').exists() or Path('submitted').exists(): raise SystemExit('Already attempted')
    if x.action=='quote':
        Path('probe').touch(exist_ok=False)
        rc,d=call(args+['--max-credits','0'])
        q=quote(d)
        log(quote=q,error_keys=list(d.get('error',{}).keys()))
        if not rc or not q or q>min(24,n) or Path('shot.mp4').exists():
            raise SystemExit('Stop. Check Flow history.')
        Path('price.json').write_text(json.dumps(dict(key=key,price=q,ts=time.time())))
    else:
        if not Path('probe').exists() or not Path('price.json').is_file():
            raise SystemExit('Missing successful probe. Stop.')
        p=json.loads(Path('price.json').read_text())
        if not (p['key']==key and 0<=time.time()-p['ts']<900 and x.approve==p['price'] and 0<x.approve<=min(24,n)):
            log(blocked='invalid_or_expired',age_s=round(time.time()-p['ts']))
            raise SystemExit('Invalid approval, inputs, balance or quote')
        Path('submitted').touch(exist_ok=False)
        log(cap=x.approve)
        try:
            rc,d=call(args+['--max-credits',str(x.approve)])
            log(delta=n-balance(cli),file=Path('shot.mp4').is_file())
        except (SystemExit,KeyboardInterrupt):
            inspect_shot()
            raise SystemExit('回执或余额异常。保留锁，对账后离线复用已验证的原片，不要重提。') from None
        valid=inspect_shot()
        if rc or not valid: raise SystemExit('核对任务历史与扣费，保留锁。不要重提。')

if __name__=='__main__': main()
