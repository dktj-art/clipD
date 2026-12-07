"""Bounded platform results sync. Missing metrics remain unknown, never synthetic zero."""
import re
import threading
from datetime import datetime,timezone
from urllib.parse import urlencode,urlsplit,parse_qs
from urllib.error import HTTPError
from fastapi import HTTPException
from pydantic import BaseModel
import platforms

SYNC_LOCK=threading.Lock()

def youtube_token():
    result,_=platforms.request('https://oauth2.googleapis.com/token',urlencode(dict(client_id=platforms.setting('YT_CLIENT_ID'),client_secret=platforms.setting('YT_CLIENT_SECRET'),refresh_token=platforms.setting('YT_REFRESH_TOKEN'),grant_type='refresh_token')).encode())
    return result['access_token']

def meta(platform):
    key='IG_ACCESS_TOKEN' if platform=='Instagram' else 'FB_ACCESS_TOKEN'
    version=platforms.setting('META_API_VERSION' if platform=='Instagram' else 'FB_API_VERSION')
    if not re.fullmatch(r'v\d+\.\d+',version):raise ValueError('Configure a valid Meta API version')
    return 'https://graph.facebook.com/'+version,{'Authorization':'Bearer '+platforms.setting(key)}

def media_id(post):
    ident=post.get('platform_media_id','')
    if ident:return ident
    url=urlsplit(post.get('url',''))
    if post['platform']=='YouTube':
        ident=parse_qs(url.query).get('v',[''])[0] or url.path.rstrip('/').split('/')[-1]
        if not re.fullmatch(r'[\w-]{6,64}',ident):raise ValueError('A valid YouTube video ID is required')
        return ident
    if post['platform']=='Facebook':
        ident=url.path.rstrip('/').split('/')[-1]
        if not ident.isdecimal():raise ValueError('A Facebook video ID is required')
        return ident
    # Older exports stored a permalink only. Resolve against the connected account.
    base,headers=meta('Instagram');account=platforms.setting('IG_ACCOUNT_ID')
    if not account.isdecimal():raise ValueError('Configure the Instagram account ID')
    result,_=platforms.request(f'{base}/{account}/media?fields=id,permalink&limit=100',headers=headers)
    for item in result.get('data',[]):
        if urlsplit(item.get('permalink','')).path.rstrip('/')==url.path.rstrip('/'):
            return item['id']
    raise ValueError('Media ID not found among the latest 100 connected-account posts')

def read_metrics(post):
    ident=media_id(post)
    platform=post['platform']
    if platform=='YouTube':
        result,_=platforms.request('https://www.googleapis.com/youtube/v3/videos?'+urlencode(dict(part='statistics',id=ident)),headers={'Authorization':'Bearer '+youtube_token()})
        if not result.get('items'):raise ValueError('Video is unavailable or the token cannot read it')
        stats=result['items'][0]['statistics']
        values={target:int(stats[source]) for source,target in [('viewCount','views'),('likeCount','likes'),('commentCount','comments')] if source in stats}
    elif platform=='Instagram':
        base,headers=meta(platform)
        result,_=platforms.request(f'{base}/{ident}/insights?metric=views,likes,comments,shares,saved',headers=headers)
        values={}
        for metric in result.get('data',[]):
            name={'saved':'saves'}.get(metric['name'],metric['name'])
            value=metric.get('total_value',{}).get('value')
            if value is None and metric.get('values'):value=metric['values'][-1].get('value')
            if name in ('views','likes','comments','shares','saves') and isinstance(value,(int,float)) and value>=0:values[name]=int(value)
    elif platform=='Facebook':
        base,headers=meta(platform)
        result,_=platforms.request(f'{base}/{ident}/video_insights?metric=blue_reels_play_count',headers=headers)
        values={}
        for metric in result.get('data',[]):
            if metric.get('values') and isinstance(metric['values'][-1].get('value'),(int,float)):
                values['views']=int(metric['values'][-1]['value'])
    else:raise ValueError('Unsupported platform')
    if not values:raise ValueError('Metrics not available yet; try later')
    return ident,values

def sync_one(core,ident):
    if not SYNC_LOCK.acquire(blocking=False):raise HTTPException(409,'A results sync is already running')
    try:
        post=core.get('post',ident)
        if post['mode']!='live' or post['state']!='posted':raise HTTPException(409,'Only posted live entries can sync')
        now=datetime.now(timezone.utc).isoformat()
        try:
            media,values=read_metrics(post)
        except Exception as exc:
            message=f'HTTP {exc.code}: check token expiry, account access and insights permissions.' if isinstance(exc,HTTPError) else str(exc) if isinstance(exc,(ValueError,platforms.PlatformError)) else 'Platform results request failed. Check the connection and retry.'
            with core.LOCK:
                current=core.get('post',ident)
                if current['state']=='posted':
                    current.update(metrics_error=message,metrics_attempted_at=now)
                    core.put('post',current)
            raise HTTPException(422,message) from exc
        with core.LOCK:
            current=core.get('post',ident)
            if current['state']!='posted':raise HTTPException(409,'Post state changed during sync')
            current.update(values,platform_media_id=media,metrics_synced_at=now,metrics_attempted_at=now,metrics_error='')
            history=current.get('outcome_history',[])
            history.append(dict(recorded_at=now,source='platform',**values))
            current['outcome_history']=history[-2000:]
            core.put('post',current)
        return current
    finally:SYNC_LOCK.release()

def sync_loop(core,stop):
    # One due post per cycle; per-post cooldown limits API usage and retry storms.
    while not stop.wait(20):
        now=datetime.now(timezone.utc)
        for post in core.all_items('post'):
            if post.get('mode')!='live' or post['state']!='posted' or post.get('metrics_sync_enabled',True) is False:continue
            try:last=datetime.fromisoformat(post.get('metrics_attempted_at',''))
            except ValueError:last=None
            if last and last.tzinfo is None:last=last.replace(tzinfo=timezone.utc)
            if last and (now-last).total_seconds()<3600:continue
            try:sync_one(core,post['id'])
            except Exception:pass
            break

class DeleteLive(BaseModel):
    confirmation: str


def install(core):
    app=core.app
    @app.post('/api/posts/{ident}/sync')
    def sync(ident: str):return sync_one(core,ident)

    @app.post('/api/posts/{ident}/resolve-delete')
    def resolve_delete(ident: str,body: dict[str,str]):
        if body.get('outcome') not in ('still_live','removed'):raise HTTPException(422,'Choose an outcome after checking the platform')
        with core.LOCK:
            post=core.get('post',ident)
            if post['state']!='verify_delete':raise HTTPException(409,'No uncertain deletion to resolve')
            post.update(state='posted' if body['outcome']=='still_live' else 'deleted',delete_error='',delete_resolved_at=datetime.now(timezone.utc).isoformat(),delete_resolution='user_checked_'+body['outcome'])
            core.put('post',post)
        return post

    @app.post('/api/posts/{ident}/delete-live')
    def delete_live(ident: str,body: DeleteLive):
        if body.confirmation!='DELETE':raise HTTPException(422,'Type DELETE to confirm permanent live-post deletion')
        if not SYNC_LOCK.acquire(blocking=False):raise HTTPException(409,'Wait for the current sync or deletion to finish')
        try:
            with core.LOCK:
                post=core.get('post',ident)
                if post['mode']!='live' or post['state']!='posted':raise HTTPException(409,'Only confirmed posted live entries can be deleted here')
                post['state']='deleting';core.put('post',post)
            try:
                media=media_id(post)
                if post['platform']=='YouTube':
                    platforms.request('https://www.googleapis.com/youtube/v3/videos?'+urlencode({'id':media}),headers={'Authorization':'Bearer '+youtube_token()},method='DELETE')
                else:
                    base,headers=meta(post['platform'])
                    result,_=platforms.request(f'{base}/{media}',headers=headers,method='DELETE')
                    if not result.get('success'):raise ValueError('Platform did not confirm deletion')
            except Exception as exc:
                with core.LOCK:
                    post['state']='verify_delete';post['delete_error']='Deletion was not confirmed. Check the social account before retrying; verify token permissions.'
                    core.put('post',post)
                raise HTTPException(422,post['delete_error']) from exc
            with core.LOCK:
                post.update(state='deleted',deleted_at=datetime.now(timezone.utc).isoformat(),platform_media_id=media)
                core.put('post',post)
            return post
        finally:SYNC_LOCK.release()
