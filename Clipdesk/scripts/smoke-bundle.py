"""Check bundled executables and exercise the packaged desktop application."""
import subprocess
import sys
import json
import os
import socket
import tempfile
import time
from urllib.request import Request, urlopen
from pathlib import Path

bundle=Path(sys.argv[1]).resolve()
for name in ('ffmpeg','ffprobe','whisper-cli','llama-server'):
    matches=list(bundle.rglob(name))
    if not matches:
        raise SystemExit('Missing bundled engine '+name)
    flag='-version' if name in ('ffmpeg','ffprobe') else '--help'
    subprocess.run([str(matches[0]),flag],check=True,stdout=subprocess.DEVNULL,timeout=30)
print('Bundled engines passed executable checks.')

# The runner is disposable. Optional AI acceptance downloads models; no publishing occurs.
with socket.socket() as probe:
    probe.bind(('127.0.0.1', 0))
    port=probe.getsockname()[1]
base=f'http://127.0.0.1:{port}'
data=Path.home()/'Library/Application Support/Clipdesk'
environment=dict(os.environ, CLIPDESK_PORT=str(port))
process=subprocess.Popen([str(bundle/'Contents/MacOS/Clipdesk')],env=environment)
token=None

def api(path, payload=None, method=None, content_type='application/json'):
    headers={'Authorization':'Bearer '+token}
    if payload is not None:
        headers['Content-Type']=content_type
        if not isinstance(payload,bytes): payload=json.dumps(payload).encode()
    with urlopen(Request(base+path,data=payload,headers=headers,method=method),timeout=30) as response:
        return json.load(response)

def poll(path,timeout=180):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        item=api(path)
        if item['state']=='failed': raise RuntimeError(str(item))
        if item['state']=='ready': return item
        time.sleep(1)
    raise TimeoutError('Packaged application did not finish '+path)

try:
    deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        if process.poll() is not None: raise RuntimeError('Packaged app exited before startup')
        try:
            token=(data/'api-token').read_text().strip()
            api('/api/health')
            break
        except (OSError,ValueError): time.sleep(1)
    else: raise RuntimeError('Packaged app did not start its service')
    state=api('/api/state')
    assert state['ui_build']==api('/api/health')['ui_build']
    assert 'growth' in state and state['growth']['settings']['discovery_enabled'] is False
    assert api('/api/growth')['accounts'] == state['growth']['accounts']
    with urlopen(base+'/',timeout=30) as response:
        html=response.read().decode()
        assert response.headers['Cache-Control']=='no-store, max-age=0'
        assert '/app.js?v='+state['ui_build'] in html
        assert '/style.css?v='+state['ui_build'] in html
        assert 'href="#ready"' in html
    with urlopen(base+'/app.js?v='+state['ui_build'],timeout=30) as response:
        js=response.read().decode()
        assert response.headers['Cache-Control']=='no-store, max-age=0'
        assert 'function analytics()' in js and 'function readyReview(' in js
        assert '/thumbnail' in js and 'function hookLab(' in js
    assert 'Trend Autopilot' in html and 'Growth & monetisation' in html
    print('PASS: growth/discovery endpoints and navigation bundled.')
    print('PASS: versioned UI assets, no-cache policy, Analytics, thumbnails and review entry points bundled.')
    with tempfile.TemporaryDirectory(prefix='clipdesk-bundle-test-') as tmp:
        fixture=Path(tmp)/'sample.mp4'
        ffmpeg=next(bundle.rglob('ffmpeg'))
        subprocess.run([str(ffmpeg),'-v','error','-y','-f','lavfi','-i',
                        'color=c=green:s=320x180:r=24','-t','5','-c:v','libx264',str(fixture)],check=True,timeout=30)
        boundary='clipdesk-bundle-smoke'
        parts=[]
        def field(name,value,filename=None):
            disposition=f'Content-Disposition: form-data; name="{name}"'
            if filename: disposition+=f'; filename="{filename}"'
            eol=bytes((13,10))
            parts.append(('--'+boundary).encode()+eol+disposition.encode()+eol+eol+value+eol)
        for key,value in {'rights':'true','analysis':'preview','count':'1','length':'8'}.items(): field(key,value.encode())
        field('video',fixture.read_bytes(),'sample.mp4')
        field('subtitles',chr(10).join(['1','00:00:00,000 --> 00:00:04,500','Hello world. नमस्ते दुनिया।','']).encode(),'captions.srt')
        body=b''.join(parts)+('--'+boundary+'--').encode()+bytes((13,10))
        job=api('/api/jobs',body,content_type='multipart/form-data; boundary='+boundary)
        job_id=job['id']
        poll('/api/jobs/'+job_id)
        clip=api('/api/jobs/'+job_id+'/exports',{'start':0,'end':5,'template':'preset-hindi','framing':'blur','captions':True})
        clip_id=clip['id']
        poll('/api/exports/'+clip_id)
        with urlopen(Request(base+'/api/exports/'+clip_id+'/video',headers={'Authorization':'Bearer '+token,'Range':'bytes=0-99'}),timeout=30) as response:
            assert response.status==206, 'Video range playback failed'
        api('/api/exports/'+clip_id,method='DELETE')
        api('/api/jobs/'+job_id,method='DELETE')
    print('PASS: native app startup, authenticated API, MP4/SRT import, caption render, playback and deletion.')
    if os.getenv('CLIPDESK_SMOKE_AI') == '1':
        print('Installing verified models through the packaged app...', flush=True)
        for name in ('qwen', 'vision', 'whisper'):
            api('/api/models/' + name + '/install', method='POST')
        deadline=time.monotonic()+1200
        while time.monotonic()<deadline:
            models=api('/api/state')['models']
            failed=[m for m in models if m.get('state') == 'failed']
            if failed: raise RuntimeError(str(failed))
            if all(m['installed'] for m in models): break
            time.sleep(3)
        else: raise TimeoutError('Model installation did not finish')
        print('PASS: packaged HTTPS model downloads and checksums.', flush=True)
        with tempfile.TemporaryDirectory(prefix='clipdesk-ai-test-') as tmp:
            speech=Path(tmp)/'speech.wav'
            with urlopen('https://raw.githubusercontent.com/ggml-org/whisper.cpp/v1.9.6/samples/jfk.wav', timeout=60) as response:
                speech.write_bytes(response.read())
            fixture=Path(tmp)/'speech.mp4'
            subprocess.run([str(ffmpeg),'-v','error','-y','-f','lavfi','-i',
                            'color=c=blue:s=320x180:r=24','-i',str(speech),'-shortest',
                            '-c:v','libx264','-c:a','aac',str(fixture)],check=True,timeout=60)
            parts=[]
            for key,value in {'rights':'true','analysis':'ai','language':'en','count':'1','length':'12'}.items():
                field(key,value.encode())
            field('video',fixture.read_bytes(),'speech.mp4')
            body=b''.join(parts)+('--'+boundary+'--').encode()+bytes((13,10))
            job=api('/api/jobs',body,content_type='multipart/form-data; boundary='+boundary)
            job=poll('/api/jobs/'+job['id'],timeout=1800)
            assert job['transcript'] and job['clips'], 'AI did not produce timed clips'
            selected=job['clips'][0]
            assert selected['title'] and selected['description'] and selected['keywords'], 'Post copy is incomplete'
            assert selected.get('visual_note'), 'Visual context is missing'
            clip=api('/api/jobs/'+job['id']+'/exports',{'start':selected['start'],
                     'end':selected['end'],'template':'preset-clean','framing':'blur','captions':True})
            poll('/api/exports/'+clip['id'],timeout=300)
            api('/api/exports/'+clip['id'],method='DELETE')
            api('/api/jobs/'+job['id'],method='DELETE')
        print('PASS: packaged Whisper transcription, Qwen clip/copy generation, visual context and captioned export.', flush=True)
finally:
    process.terminate()
    try: process.wait(timeout=15)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
