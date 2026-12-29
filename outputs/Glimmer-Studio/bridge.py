"""Loopback transport and launcher for Glimmer Workshop. No firewall rule or startup entry."""
import hmac, os, secrets, socket, subprocess, sys, time
from pathlib import Path
import win32crypt,requests
D=Path(__file__).resolve().parent
WORK=D.parent.parent/'work/studio-install'
PORT=18871
URL=f'http://127.0.0.1:{PORT}'
def key(create=False):
    file=WORK/'bridge.bin'
    if not file.is_file() and create:
        WORK.mkdir(parents=True,exist_ok=True)
        with file.open('xb') as f:f.write(win32crypt.CryptProtectData(secrets.token_bytes(32),'Glimmer Workshop',None,None,None,1))
    return win32crypt.CryptUnprotectData(file.read_bytes(),None,None,None,1)[1]
def headers():
    return {'Authorization':'Bearer '+key().hex()}
def probe():
    challenge=secrets.token_hex(16)
    with requests.Session() as sess:
        sess.trust_env=False
        try:r=sess.get(URL+'/health/'+challenge,timeout=1,allow_redirects=False)
        except requests.RequestException:return False
    return r.status_code==200 and hmac.compare_digest(r.content,hmac.digest(key(),challenge.encode(),'sha256').hex().encode())
def activity():
    if not probe():raise RuntimeError('Workshop unavailable')
    with requests.Session() as sess:
        sess.trust_env=False
        r=sess.get(URL+'/activity',headers=headers(),timeout=2,allow_redirects=False)
        if r.status_code!=200:raise RuntimeError('Activity unavailable')
        return r.json()
def stop_run(run_id):
    if not probe():raise RuntimeError('Workshop unavailable')
    with requests.Session() as sess:
        sess.trust_env=False
        r=sess.post(URL+'/activity/stop',headers={**headers(),'X-Workshop-Run':run_id},
                    timeout=3,allow_redirects=False)
        if r.status_code==409:return False
        if r.status_code!=200:raise RuntimeError('Stop request unavailable')
        return r.json().get('requested') is True

def diagnostic(event, error=None):
    """Log lifecycle metadata only. Never pass a traceback, argument, URL or error message."""
    from logging import LogRecord, Formatter, ERROR
    from logging.handlers import RotatingFileHandler
    try:
        WORK.mkdir(exist_ok=True,parents=True)
        path=WORK/'helper.log'
        if path.resolve()!=path or (path.exists() and path.stat().st_nlink!=1):
            return
        handler=RotatingFileHandler(path,maxBytes=32768,backupCount=2,encoding='utf8')
        try:
            handler.setFormatter(Formatter('%(asctime)s %(message)s'))
            code=getattr(error,'winerror',None) or getattr(error,'errno',None)
            details=f'{event} pid={os.getpid()}'
            if error is not None:
                details+=f' exception={type(error).__name__}'
                if isinstance(code,int):
                    details+=f' code={code}'
            handler.emit(LogRecord('helper',ERROR,'',0,details,(),None))
        finally:
            handler.close()
    except OSError:
        pass


def serve():
    import uvicorn
    sys.path.insert(0,str(D))
    from workshop import server
    import workshop_activity
    from starlette.responses import PlainTextResponse, JSONResponse
    core=server.streamable_http_app(stateless_http=True,json_response=True,max_request_body_size=512000)
    secret=key()
    async def gate(scope,receive,send):
        if scope['type']=='lifespan':return await core(scope,receive,send)
        hdr=dict(scope['headers'])
        allowed=bool(scope.get('client')) and scope['client'][0]=='127.0.0.1' and hdr.get(b'host')==f'127.0.0.1:{PORT}'.encode() and b'origin' not in hdr
        path=scope.get('path','')
        if allowed and path.startswith('/health/') and len(path)==40:
            return await PlainTextResponse(hmac.digest(secret,path[8:].encode(),'sha256').hex())(scope,receive,send)
        if not allowed or not hmac.compare_digest(hdr.get(b'authorization',b''),b'Bearer '+secret.hex().encode()):
            return await PlainTextResponse('Unauthorized',status_code=401)(scope,receive,send)
        if path=='/activity' and scope.get('method')=='GET':
            return await JSONResponse(workshop_activity.snapshot(),headers={'Cache-Control':'no-store'})(scope,receive,send)
        if path=='/activity/stop' and scope.get('method')=='POST':
            ident=hdr.get(b'x-workshop-run',b'')
            ok=len(ident)==32 and ident.isascii() and workshop_activity.cancel(ident.decode('ascii'))
            return await JSONResponse({'requested':ok},status_code=200 if ok else 409,
                                      headers={'Cache-Control':'no-store'})(scope,receive,send)
        return await core(scope,receive,send)
    uvicorn.run(gate,host='127.0.0.1',port=PORT,proxy_headers=False,access_log=False,log_level='error',limit_concurrency=10)
def launch():
    if probe():return
    with socket.socket() as test:test.bind(('127.0.0.1',PORT))
    p=subprocess.Popen([str(Path(sys.executable).with_name('pythonw.exe')),'-I','-B',str(D/'bridge.py'),'serve'],cwd=D,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    for i in range(24):
        time.sleep(.4)
        if probe():return
        if p.poll()!=None:break
    diagnostic('launch_unverified')
    raise RuntimeError("Could not verify the local Glimmer Workshop process. Check work/studio-install/helper.log")
if __name__=='__main__':
    if sys.argv[1:] == ['serve']:
        diagnostic('starting')
        try:
            serve()
        except BaseException as exc:
            diagnostic('stopped_with_error',exc)
            raise
        else:
            diagnostic('stopped')
    else:
        launch()
        print('Glimmer Workshop is available on this computer.')
        if 'start' in sys.argv:
            app=Path.home()/'AppData/Local/Unsloth Studio (Desktop)/unsloth-studio.exe'
            if not app.is_file():raise SystemExit('Unsloth Studio was not found at the usual location. Open Unsloth Studio manually.')
            os.startfile(str(app))
