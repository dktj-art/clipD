"""Publishing adapters. The desktop app supplies credentials from its encrypted vault."""
import http.client
import json
import os
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


CONFIG = {}


def configure(values):
    global CONFIG
    CONFIG = {key: value for connection in values.values() for key, value in connection.get('fields', {}).items()}


def setting(key, default=''):
    return CONFIG.get(key) or os.getenv(key, default)


def connections():
    live = []
    if all(setting(key) for key in ("YT_CLIENT_ID","YT_CLIENT_SECRET","YT_REFRESH_TOKEN")):
        live.append("YouTube")
    if all(setting(key) for key in ("IG_ACCOUNT_ID","IG_ACCESS_TOKEN","META_API_VERSION")):
        live.append("Instagram")
    if all(setting(key) for key in ("FB_PAGE_ID", "FB_ACCESS_TOKEN", "FB_API_VERSION")):
        live.append("Facebook")
    return live


def request(url, data=None, headers=None, method=None):
    with urlopen(Request(url,data=data,headers=headers or {},method=method),timeout=45) as reply:
        body = reply.read()
        return json.loads(body) if body else {}, reply.headers


def stream(url, path, method, headers, domain):
    target = urlsplit(url)
    if target.scheme!="https" or target.hostname!=domain or target.port not in (None,443):
        raise RuntimeError("Unexpected upload server returned by platform")
    conn = http.client.HTTPSConnection(domain,timeout=120)
    try:
        with path.open("rb") as video:
            conn.request(method,target.path+("?"+target.query if target.query else ""),body=video,
                         headers={**headers,"Content-Length":str(path.stat().st_size)})
            response=conn.getresponse()
            data=response.read()
            if not 200<=response.status<300:
                raise RuntimeError(f"Platform upload returned HTTP {response.status}")
            return json.loads(data) if data else {}
    finally:
        conn.close()


def youtube(post,path):
    fields = dict(client_id=setting("YT_CLIENT_ID"), client_secret=setting("YT_CLIENT_SECRET"),
                  refresh_token=setting("YT_REFRESH_TOKEN"), grant_type="refresh_token")
    token,_ = request("https://oauth2.googleapis.com/token",urlencode(fields).encode())
    headers = {"Authorization":"Bearer "+token["access_token"]}
    tags = [t.strip() for t in post["keywords"].split(",") if t.strip()]
    privacy = setting("YT_PRIVACY","private")
    if privacy not in ("private","unlisted","public"):
        raise RuntimeError("YT_PRIVACY must be private, unlisted or public")
    audience = setting("YT_MADE_FOR_KIDS")
    if audience not in ("true", "false"):
        raise RuntimeError("Set YT_MADE_FOR_KIDS to true or false for the channel's content")
    meta=dict(snippet=dict(title=post["title"],description=post["description"],tags=tags,categoryId="22"),
              status=dict(privacyStatus=privacy,selfDeclaredMadeForKids=audience=="true"))
    _, response = request("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                          json.dumps(meta).encode(),headers|{"Content-Type":"application/json","X-Upload-Content-Type":"video/mp4",
                          "X-Upload-Content-Length":str(path.stat().st_size)})
    result=stream(response["Location"],path,"PUT",headers|{"Content-Type":"video/mp4"},"www.googleapis.com")
    post['platform_media_id']=result['id']
    return f"https://www.youtube.com/watch?v={result['id']}",result.get("status",{}).get("privacyStatus","unknown")


def instagram(post,path):
    account=setting("IG_ACCOUNT_ID")
    version=setting("META_API_VERSION")
    if not account.isdecimal() or not version.startswith("v") or not version[1:].replace(".","",1).isdigit():
        raise RuntimeError("Invalid Meta API version or Instagram account ID")
    base=f"https://graph.facebook.com/{version}"
    token=setting("IG_ACCESS_TOKEN")
    headers={"Authorization":"Bearer "+token}
    caption=post["description"] or post["title"]
    box,_=request(f"{base}/{account}/media",
                  urlencode(dict(media_type="REELS",upload_type="resumable",caption=caption)).encode(),headers)
    stream(box["uri"],path,"POST",{"Authorization":"OAuth "+token,"offset":"0","file_size":str(path.stat().st_size),
                                   "Content-Type":"application/octet-stream"},"rupload.facebook.com")
    for _ in range(30):
        media,_=request(f"{base}/{box['id']}?fields=status_code",headers=headers)
        status=media.get("status_code")
        if status=="FINISHED":
            break
        if status in ("ERROR","EXPIRED"):
            raise RuntimeError("Meta rejected the video container")
        time.sleep(5)
    else:
        raise RuntimeError("Meta video processing timed out")
    published,_=request(f"{base}/{account}/media_publish",urlencode(dict(creation_id=box["id"])).encode(),headers)
    post['platform_media_id']=published.get('id','')
    return f"https://www.instagram.com/reel/" if not published.get("id") else permalink(base,published["id"],headers), "public"


def permalink(base, media_id, headers):
    try:
        media,_=request(f"{base}/{media_id}?fields=permalink",headers=headers)
        return media.get("permalink","")
    except Exception:
        return ""


def facebook(post, path):
    page = setting('FB_PAGE_ID')
    version = setting('FB_API_VERSION')
    token = setting('FB_ACCESS_TOKEN')
    if not page.isdecimal() or not version.startswith('v') or not version[1:].replace('.', '', 1).isdigit():
        raise RuntimeError('Invalid Facebook Page ID or API version')
    base = f'https://graph.facebook.com/{version}'
    headers = {'Authorization': 'Bearer '+token}
    started, _ = request(f'{base}/{page}/video_reels', urlencode({'upload_phase': 'start'}).encode(), headers)
    stream(started['upload_url'], path, 'POST', {'Authorization': 'OAuth '+token, 'offset': '0',
        'file_size': str(path.stat().st_size), 'Content-Type': 'application/octet-stream'}, 'rupload.facebook.com')
    request(f'{base}/{page}/video_reels', urlencode({'upload_phase': 'finish', 'video_id': started['video_id'],
        'video_state': 'PUBLISHED', 'title': post['title'], 'description': post['description']}).encode(), headers)
    post['platform_media_id']=started['video_id']
    return f'https://www.facebook.com/reel/{started["video_id"]}', 'public'
