"""Exercise Facebook stages and secret redaction without live requests."""
import io,json,sys,tempfile
from pathlib import Path
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import platforms
platforms.configure({'fb':{'fields':{'FB_ACCESS_TOKEN':'SENSITIVE-TOKEN','FB_PAGE_ID':'123','FB_API_VERSION':'v27.0'}}})
original_open=platforms.urlopen
try:
    def fail(*args,**kwargs):raise HTTPError('https://graph.facebook.com',400,'Bad',{},io.BytesIO(json.dumps({'error':{'code':190,'error_subcode':463,'message':'Invalid token SENSITIVE-TOKEN'}}).encode()))
    platforms.urlopen=fail
    try:platforms.request('https://graph.facebook.com/test')
    except platforms.PlatformError as exc:
        text=str(exc);assert 'HTTP 400' in text and '190/463' in text and 'SENSITIVE-TOKEN' not in text and '[redacted]' in text
    else:raise AssertionError('HTTP failure swallowed')
finally:platforms.urlopen=original_open
original_request,original_stream=platforms.request,platforms.stream
try:
    calls=[]
    def fake(url,data=None,headers=None,method=None):
        calls.append(url)
        if '?fields=status' in url:return {'status':{'publishing_phase':{'status':'complete'}}},{}
        if '/me?' in url:return {'id':'123','name':'Test Page'},{}
        if data and b'upload_phase=start' in data:return {'video_id':'456','upload_url':'https://rupload.facebook.com/video-upload/456'},{}
        return {'success':True},{}
    platforms.request=fake;platforms.stream=lambda *a,**k:{'success':True}
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'clip.mp4';path.write_bytes(b'fake video')
        post={'title':'Test','description':'Test'}
        url,_=platforms.facebook(post,path)
        assert url.endswith('/456') and post['platform_media_id']=='456'
        assert post['publish_stage']=='Facebook publishing confirmed'
        def rejected(url,data=None,headers=None,method=None):
            if data and b'upload_phase=finish' in data:return {'success':False},{}
            return fake(url,data,headers,method)
        platforms.request=rejected
        try:platforms.facebook({'title':'Test','description':'Test'},path)
        except platforms.PlatformError as exc:assert 'did not confirm' in str(exc)
        else:raise AssertionError('Unconfirmed publish marked successful')
        platforms.request=lambda *a,**k:({'id':'999','name':'Wrong Page'},{})
        try:platforms.facebook({},path)
        except platforms.PlatformError as exc:assert 'does not represent' in str(exc)
        else:raise AssertionError('Wrong Page token accepted')
finally:platforms.request,platforms.stream=original_request,original_stream
print('PASS: Facebook Page identity, publishing stages, confirmation and redacted HTTP/Meta errors')
