"""Discovery deduplication, permissions, daily limits and real/unknown data separation."""
import os,sys,tempfile
from pathlib import Path
from datetime import datetime,timezone
os.environ['CLIPDESK_DATA']=tempfile.mkdtemp(prefix='clipdesk-growth-')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
import app,growth

stamp=datetime.now(timezone.utc).isoformat()
feed=f'''<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"><entry><yt:videoId>abcdefghijk</yt:videoId><title>Example &amp; topic</title><published>{stamp}</published></entry></feed>'''.encode()
source=dict(id='source',name='Channel',kind='youtube',query='UC'+'a'*22)
items=growth.parse_feed(feed,source)
assert len(items)==1 and items[0]['rights']=='unknown'
assert 'popularity' in items[0]['reason'] and items[0]['title']=='Example & topic'
assert not growth.parse_feed(feed.replace(stamp.encode(),b'2020-01-01T00:00:00Z'),source)
with TestClient(app.app,base_url='http://127.0.0.1') as client:
    assert client.get('/api/growth').status_code==401
    client.headers['Authorization']='Bearer '+app.TOKEN
    initial=client.get('/api/growth').json()
    assert initial['settings']['discovery_enabled'] is False
    assert initial['audience_reports']==[] and len(initial['accounts'])==3
    assert client.post('/api/discovery/sources',json=dict(name='Bad',kind='youtube',query='https://127.0.0.1')).status_code==422
    r=client.post('/api/discovery/sources',json={k:v for k,v in source.items() if k!='id'})
    assert r.status_code==201,r.text
    assert client.post('/api/discovery/sources',json={k:v for k,v in source.items() if k!='id'}).status_code==409
    original=growth.read_feed;growth.read_feed=lambda s:growth.parse_feed(feed,s)
    try:
        assert client.post('/api/discovery/scan').json()['added']==1
        assert client.post('/api/discovery/scan').json()['added']==0
        candidate=client.get('/api/growth').json()['candidates'][0];ident=candidate['id']
        assert client.post(f'/api/discovery/candidates/{ident}/project').status_code==422
        body=dict(rights='licensed',evidence='',media_url='')
        assert client.put(f'/api/discovery/candidates/{ident}',json=body).status_code==422
        body.update(evidence='Creator licence on file')
        assert client.put(f'/api/discovery/candidates/{ident}',json=body).status_code==200
        # No download required here: permission evidence without a source file still cannot queue a project.
        assert client.post(f'/api/discovery/candidates/{ident}/project').status_code==422
        original_check=app.check_media_url
        app.check_media_url=lambda url:None
        body['media_url']='https://example.com/source.mp4'
        assert client.put(f'/api/discovery/candidates/{ident}',json=body).status_code==200
        app.check_media_url=original_check
        original_upload=app.upload
        app.upload=lambda **kw: dict(id='new-job',state='queued',auto=kw['auto'],output_language=kw['output_language'])
        try:
            queued=client.post(f'/api/discovery/candidates/{ident}/project')
            assert queued.status_code==202,queued.text
            assert queued.json()['auto']=='render' and queued.json()['rights_evidence']==body['evidence']
            assert client.post(f'/api/discovery/candidates/{ident}/project').status_code==409
            second=dict(items[0],id='second',job_id=None);app.put('candidate',second)
            assert client.post('/api/discovery/candidates/second/project').status_code==422
            second.update(body);app.put('candidate',second)
            assert client.post('/api/discovery/candidates/second/project').status_code==409
        finally:app.upload=original_upload
        def failed(_):raise OSError('sensitive response')
        growth.read_feed=failed
        assert client.post('/api/discovery/scan').status_code==200
        assert 'sensitive response' not in str(client.get('/api/growth').json())
    finally:growth.read_feed=original
    assert client.put('/api/growth/settings',json=dict(niche='Gaming',countries=['USA'])).status_code==422
    assert client.post('/api/growth/audience',json=dict(platform='Instagram',metric='views',start='2026-12-01',end='2026-12-07',counts={'US':12,'IN':30})).status_code==200
    assert client.post('/api/growth/audience',json=dict(platform='Instagram',metric='views',start='2026-12-07',end='2026-12-01',counts={'US':12})).status_code==422
    r=client.post('/api/growth/eligibility',json=dict(platform='Facebook',programme='Content Monetisation',status='not_eligible',note='Invitation not available'))
    assert r.json()['source']=='user_confirmed'
    state=client.get('/api/state').json()
    assert state['growth']['audience_reports'][0]['source']=='manual_import'
    assert state['growth']['programmes'][0]['status']=='not_eligible'
print('PASS: authenticated growth routes, feed parsing, deduplication, safe failures, permission gate, render handoff, daily limits and evidence labels')
