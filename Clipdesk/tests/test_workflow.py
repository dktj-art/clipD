"""Integration coverage for data preservation, authentication and real rendering."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ['CLIPDESK_DATA'] = tempfile.mkdtemp(prefix='clipdesk-tests-')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
import app


def wait(client, kind, predicate):
    for _ in range(200):
        rows=client.get('/api/state').json()[kind]
        result=next((r for r in rows if predicate(r)),None)
        if result:
            return result
        time.sleep(.1)
    raise AssertionError(rows)


def test_workflow():
    with TestClient(app.app,base_url='http://127.0.0.1') as client:
        assert client.get('/api/state').status_code==401
        client.headers['Authorization']='Bearer '+app.TOKEN
        assert client.get('/api/state').status_code==200
        html=client.get('/')
        assert html.headers['cache-control']=='no-store, max-age=0'
        assert '/app.js?v='+app.UI_BUILD in html.text
        assert '/style.css?v='+app.UI_BUILD in html.text
        assert 'UI '+app.UI_BUILD in html.text
        for asset in ['/app.js','/style.css']:
            response=client.get(asset)
            assert response.status_code==200
            assert response.headers['cache-control']=='no-store, max-age=0'
            assert client.get(asset,headers={'If-None-Match':response.headers.get('etag','old')}).status_code==200
        assert client.get('/api/health').json()['ui_build']==app.UI_BUILD
        assert client.get('/api/state').headers['x-content-type-options']=='nosniff'
        assert "frame-ancestors 'none'" in client.get('/api/state').headers['content-security-policy']
        assert client.get('/api/state',headers={'Origin':'https://other.example'}).status_code==403
        assert client.get('/api/state',headers={'Host':'attacker.example'}).status_code==403
        assert '/api/connections/{ident}' in client.get('/openapi.json').json()['paths']
        video=app.DATA/'fixture.mp4'
        subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=green:s=320x180:r=30','-t','10','-c:v','libx264',str(video)],check=True)
        srt='1\n00:00:00,000 --> 00:00:04,000\nThis is the first story.\n\n2\n00:00:04,000 --> 00:00:09,000\nयह एक खास पल है।\n'
        campaign=client.post('/api/campaigns',json={'name':'Test campaign','brief':'Use complete statements','rate':2}).json()
        response=client.post('/api/jobs',files={'video':('source.mp4',video.read_bytes()),'subtitles':('captions.srt',srt.encode())},data={'rights':'true','count':'1','length':'8','campaign_id':campaign['id'],'analysis':'preview'})
        assert response.status_code==202,response.text
        job=wait(client,'jobs',lambda j:j['id']==response.json()['id'] and j['state'] in ('ready','failed'))
        assert job['state']=='ready',job
        assert job['campaign']=='Test campaign'
        assert client.put(f'/api/jobs/{job["id"]}/transcript',json={'srt':'bad'}).status_code==422
        assert client.get(f'/api/jobs/{job["id"]}/transcript').json()['srt']==srt
        assert client.get(f'/api/jobs/{job["id"]}/thumbnail').headers['content-type']=='image/jpeg'
        export=client.post(f'/api/jobs/{job["id"]}/exports',json={'start':0,'end':9,'template':'preset-hindi','framing':'blur','captions':True}).json()
        clip=wait(client,'exports',lambda e:e['id']==export['id'] and e['state'] in ('ready','failed'))
        assert clip['state']=='ready',clip
        path=app.DATA/job['id']/(clip['id']+'.mp4')
        dims=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0:s=x',str(path)]).strip()
        assert dims==b'720x1280',dims
        review=client.get('/api/exports/'+clip['id']+'/review').json()
        assert any(c['name']=='Audio track' and not c['passed'] for c in review['checks'])
        assert client.post('/api/exports/'+clip['id']+'/approve').status_code==409
        rules=client.put('/api/campaigns/'+campaign['id']+'/rules',json={'minimum_seconds':8,'maximum_seconds':12,'required_tags':['#campaign'],'required_credit':'Credit Author'})
        assert rules.status_code==200,rules.text
        review=client.get('/api/exports/'+clip['id']+'/review').json()
        assert any(c['name']=='Required hashtags' and not c['passed'] for c in review['checks'])
        assert client.put('/api/campaigns/'+campaign['id']+'/rules',json={'minimum_seconds':20,'maximum_seconds':10}).status_code==422
        assert client.post('/api/jobs/'+job['id']+'/feedback',json={'decision':'reject','reason':'Avoid generic openings'}).status_code==200
        assert client.get('/api/preferences').json()['feedback'][-1]['reason']=='Avoid generic openings'
        assert client.post('/api/jobs/'+job['id']+'/batch',json={'indices':[999]}).status_code==422
        original=app.ENGINE.complete
        app.ENGINE.complete=lambda prompt:{'hooks':[{'title':f'Option {i}','caption':'A factual caption'} for i in range(3)]}
        try:
            hooks=client.post('/api/exports/'+clip['id']+'/hooks')
            assert hooks.status_code==200,hooks.text
            assert len(hooks.json()['hooks'])==3
        finally:app.ENGINE.complete=original

        assert client.get(f'/api/exports/{clip["id"]}/video',headers={'Range':'bytes=0-99'}).status_code==206
        assert client.delete(f'/api/jobs/{job["id"]}').status_code==409
        for kind in ['youtube','instagram','facebook']:
            fields={key:'example-secret' if key.endswith('TOKEN') else '' for key in __import__('extensions').CONNECTION_FIELDS[kind]}
            result=client.put('/api/connections/'+kind,json={'name':kind,'provider':kind,'fields':fields})
            assert result.status_code==200,result.text
        safe=client.get('/api/connections').text
        assert 'example-secret' not in safe
        assert b'example-secret' not in (app.DATA/'connections.enc').read_bytes()
        saved=client.put('/api/connections/instagram',json={'name':'Instagram','provider':'instagram','fields':{'IG_ACCESS_TOKEN':''}})
        assert saved.status_code==200
        assert app.VAULT.read()['instagram']['fields']['IG_ACCESS_TOKEN']=='example-secret'
        post=client.post('/api/posts',json={'export':clip['id'],'platform':'Facebook','title':'Test','description':'Story','keywords':'story','mode':'simulation'})
        assert post.status_code==201,post.text
        result=client.put('/api/posts/'+post.json()['id']+'/outcome',json={'views':1000,'likes':20,'comments':2,'shares':3,'saves':4,'payout':10})
        assert result.status_code==200,result.text
        assert result.json()['outcome_history'][0]['views']==1000
        assert client.put('/api/posts/'+post.json()['id']+'/outcome',json={'likes':-1}).status_code==422
        assert client.delete(f'/api/exports/{clip["id"]}').status_code==409
        assert client.delete('/api/posts/'+post.json()['id']).status_code==200
        assert client.delete(f'/api/exports/{clip["id"]}').status_code==200
        assert not path.exists()
        assert (app.DATA/job['id']/'input.mp4').exists()
        assert client.delete(f'/api/jobs/{job["id"]}').status_code==200
        assert client.get('/api/jobs/'+job['id']).status_code==404
        assert len(client.get('/api/state').json()['posts'])==1
        assert 'canceled' in client.get('/api/history.csv').text


if __name__=='__main__':
    test_workflow()
    print('PASS — authenticated import, subtitles, blur render, campaign attachment, encrypted secrets, schedule and deletion integrity')
