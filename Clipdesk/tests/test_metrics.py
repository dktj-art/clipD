"""No live platforms: test sync, unknown values, permission failure and delete safety."""
import os,sys,tempfile
from pathlib import Path
from urllib.error import HTTPError
os.environ['CLIPDESK_DATA']=tempfile.mkdtemp(prefix='clipdesk-metrics-')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
import app,metrics,platforms

with TestClient(app.app,base_url='http://127.0.0.1') as client:
    client.headers['Authorization']='Bearer '+app.TOKEN
    platforms.configure({'test':{'fields':{'META_API_VERSION':'v27.0','IG_ACCESS_TOKEN':'test-secret','IG_ACCOUNT_ID':'123'}}})
    post=dict(id='post-test',mode='live',state='posted',platform='Instagram',platform_media_id='456',title='Test',url='https://www.instagram.com/reel/test/',when='2026-12-07T01:00:00+00:00',views=10,payout=100)
    app.put('post',post)
    original=platforms.request
    calls=[]
    def fake(url,data=None,headers=None,method=None):
        calls.append((url,method))
        if method=='DELETE':return {'success':True},{}
        return {'data':[{'name':'views','values':[{'value':150}]},{'name':'saved','values':[{'value':0}]}]},{}
    platforms.request=fake
    try:
        result=client.post('/api/posts/post-test/sync')
        assert result.status_code==200,result.text
        data=result.json()
        assert data['views']==150 and data['saves']==0 and 'likes' not in data
        assert data['payout']==100 and data['outcome_history'][-1]['source']=='platform'
        def fail(*args,**kwargs):raise HTTPError('https://graph.facebook.com/test',403,'Forbidden',{},None)
        platforms.request=fail
        result=client.post('/api/posts/post-test/sync')
        assert result.status_code==422 and '403' in result.text and 'test-secret' not in result.text
        assert app.get('post','post-test')['views']==150
        assert client.post('/api/posts/post-test/delete-live',json={'confirmation':'wrong'}).status_code==422
        result=client.post('/api/posts/post-test/delete-live',json={'confirmation':'DELETE'})
        assert result.status_code==422
        assert app.get('post','post-test')['state']=='verify_delete'
        assert client.post('/api/posts/post-test/resolve-delete',json={'outcome':'still_live'}).json()['state']=='posted'
        platforms.request=fake
        result=client.post('/api/posts/post-test/delete-live',json={'confirmation':'DELETE'})
        assert result.status_code==200,result.text
        assert result.json()['state']=='deleted' and result.json()['views']==150
        assert calls[-1]==('https://graph.facebook.com/v27.0/456','DELETE')
        assert client.post('/api/posts/post-test/sync').status_code==409
        app.put('post',dict(post,id='simulation',mode='simulation'))
        assert client.post('/api/posts/simulation/delete-live',json={'confirmation':'DELETE'}).status_code==409
    finally:platforms.request=original
print('PASS: automatic metrics mapping, missing values, preserved payout/history, permission errors, deletion confirmation and recovery')
