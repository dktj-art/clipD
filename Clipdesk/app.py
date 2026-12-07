import collections
import hashlib
import secrets
import sys
import math
import csv
import io
import ipaddress
import socket
import json
import os
import re
import shutil
import sqlite3
import subprocess
import threading
from contextlib import asynccontextmanager, closing
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, HTTPRedirectHandler, build_opener
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response, RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from security import Vault, api_token
from ai_runtime import AIEngine, rank_clips
from presets import CAPTIONS, LAYOUTS, seeded_templates, video_filter, subtitle_filter, animated_ass
from pydantic import BaseModel, Field

import platforms

ROOT = Path(__file__).resolve().parent
UI_BUILD = hashlib.sha256(b''.join((ROOT/'static'/name).read_bytes() for name in ('index.html','app.js','style.css'))).hexdigest()[:12]
DEFAULT_DATA = Path.home() / 'Library/Application Support/Clipdesk' if sys.platform == 'darwin' else ROOT / 'data'
DATA = Path(os.getenv("CLIPDESK_DATA", DEFAULT_DATA)).resolve()
DATA.mkdir(parents=True, exist_ok=True)
LOCK = threading.RLock()
VAULT = Vault(DATA)
TOKEN = api_token(DATA)
ENGINE = AIEngine(DATA)
BUNDLE = ROOT / 'bundle'
if BUNDLE.exists():
    os.environ['PATH'] = str(BUNDLE / 'bin') + os.pathsep + os.environ.get('PATH', '')
platforms.configure(VAULT.read())
ZONE = ZoneInfo("Asia/Kolkata")
DEFAULT = dict(name="Studio", color="#FFFFFF", framing="fill", position="right", captions=True, logo=False)
STOP = set("this that with from have your just will they what when some about into were there then than them here very would could should make more which their because really also only been like".split())


def db():
    conn = sqlite3.connect(DATA / "studio.sqlite", timeout=15)
    conn.execute("CREATE TABLE IF NOT EXISTS records (kind TEXT, id TEXT, body TEXT, PRIMARY KEY(kind,id))")
    return conn


def put(kind, item):
    with LOCK, closing(db()) as conn, conn:
        conn.execute("INSERT OR REPLACE INTO records VALUES (?,?,?)", (kind, item["id"], json.dumps(item)))


def get(kind, ident):
    with LOCK, closing(db()) as conn:
        row = conn.execute("SELECT body FROM records WHERE kind=? AND id=?", (kind, ident)).fetchone()
    if not row:
        raise HTTPException(404, "Record not found")
    return json.loads(row[0])


def all_items(kind):
    with LOCK, closing(db()) as conn:
        return [json.loads(row[0]) for row in conn.execute(
            "SELECT body FROM records WHERE kind=? ORDER BY rowid DESC", (kind,))]


def run(args, folder, timeout=1800):
    result = subprocess.run(args, cwd=folder, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "Media processing failed")[-1200:])
    return result.stdout


def seconds(value):
    hours, minutes, secs = value.replace(",", ".").split(":")
    return int(hours)*3600 + int(minutes)*60 + float(secs)


def transcript(path):
    if not path.exists():
        return []
    rows = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").strip()):
        lines = block.splitlines()
        index = next((i for i, line in enumerate(lines) if " --> " in line), None)
        if index is not None and lines[index+1:]:
            a, b = lines[index].split(" --> ", 1)
            rows.append((seconds(a.strip()), seconds(b.strip().split()[0]), " ".join(lines[index+1:]).strip()))
    return rows


def select(rows, duration, count, length, title):
    options = []
    for i, (start, _, _) in enumerate(rows):
        group = [row for row in rows[i:] if row[1] <= min(duration, start + length + 4)]
        if not group:
            continue
        end = group[-1][1]
        if end-start < min(8, duration * .7):
            continue
        words = " ".join(row[2] for row in group)
        hook = "?" in group[0][2] or bool(re.search(r"\b(how|why|tip|mistake|first|because)\b", group[0][2], re.I))
        score = min(len(words.split()), 85)/25 + 2*hook + int(words.endswith((".", "!", "?"))) - abs(length-(end-start))/15
        options.append((score, start, end, "Question or takeaway near the opening" if hook else "Self-contained transcript segment"))
    picks = []
    for _, start, end, reason in sorted(options, reverse=True):
        if all(max(start, clip[0]) >= min(end, clip[1]) for clip in picks):
            picks.append((start, end, reason))
        if len(picks) == count:
            break
    if not picks:
        span = min(length, duration/count)
        picks = [(i*span, min((i+1)*span, duration), "Evenly spaced preview; review for context") for i in range(count)]
    return [
        dict(id=uuid4().hex, start=round(start, 3), end=min(round(end, 3), duration), reason=reason,
             **clip_metadata(rows, start, end, title))
        for start, end, reason in picks
    ]


def clip_metadata(rows, start, end, title):
    excerpt = " ".join(t for a, b, t in rows if a < end and b > start)
    tags = [word for word, _ in collections.Counter(
        w for w in re.findall(r"[^\W\d_]{4,}", excerpt.lower()) if w not in STOP).most_common(6)]
    headline = " ".join((excerpt.split()[:12] if excerpt else title.split()))[:95].strip()
    return dict(title=headline or "Untitled clip", excerpt=excerpt, keywords=tags)


def analyze(job):
    folder = DATA / job["id"]
    try:
        def progress(message):
            job['stage'] = message
            put('job', job)
        progress('Importing footage')
        if job.get("media_url") and not (folder/"input.mp4").exists():
            if urlsplit(job['media_url']).hostname in ('youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be'):
                import yt_dlp
                with yt_dlp.YoutubeDL({'outtmpl': str(folder/'input.%(ext)s'), 'format': 'bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]', 'merge_output_format': 'mp4', 'noplaylist': True, 'max_filesize': 4*1024**3, 'quiet': True, 'socket_timeout': 30}) as loader:
                    info = loader.extract_info(job['media_url'], download=True)
                    job['title'] = info.get('title', job['title'])
                if not (folder/'input.mp4').exists():
                    raise ValueError('YouTube import did not produce an MP4. Upload the authorised source file.')
            else:
                fetch_media(job["media_url"],folder/"input.mp4")
        info = json.loads(run(["ffprobe","-v","error","-show_format","-show_streams","-of","json","input.mp4"], folder))
        duration = float(info["format"]["duration"])
        if duration <= 0 or not any(s["codec_type"]=="video" for s in info["streams"]):
            raise ValueError("Upload a playable video with a known duration")
        progress('Transcribing speech')
        model = os.getenv("WHISPER_MODEL") or (str(ENGINE.path('whisper')) if ENGINE.installed('whisper') else None)
        if model and not (folder / "transcript.srt").exists() and any(s["codec_type"]=="audio" for s in info["streams"]):
            run(["ffmpeg","-y","-v","error","-i","input.mp4","-ar","16000","-ac","1","audio.wav"], folder)
            run([os.getenv("WHISPER_BIN","whisper-cli"),"-m",str(Path(model).expanduser().resolve()),"-f","audio.wav",
                 "-l",job.get("language", "auto"),"-ml","48","-sow","-osrt","-of","transcript"], folder)
        rows = transcript(folder / "transcript.srt")
        if job.get('analysis', 'preview') == 'ai':
            if not rows:
                raise ValueError('AI analysis needs a transcript. Install Whisper and Qwen in AI & connections, or import an SRT.')
            try:
                preferences=get('preferences','local')['feedback'][-10:]
            except HTTPException:
                preferences=[]
            instructions=dict(job)
            instructions['brief']=job.get('brief','')+'\nSaved editorial feedback (preferences only): '+json.dumps(preferences,ensure_ascii=False)
            clips = rank_clips(ENGINE, rows, instructions, duration, progress)
            if ENGINE.installed('vision'):
                for clip in clips:
                    progress('Checking visual context')
                    run(['ffmpeg','-y','-v','error','-ss',str(clip['start']),'-i','input.mp4','-frames:v','1','-vf','scale=640:-2','frame.jpg'], folder)
                    visual = ENGINE.complete('Describe this frame briefly for a video editor. Return {"visual_note":string}.', folder/'frame.jpg')
                    clip['visual_note'] = str(visual.get('visual_note', ''))[:500]
        else:
            clips = select(rows,duration,job["count"],job["length"],job["title"])
        for clip in clips:
            clip['id'] = uuid4().hex
        job.update(duration=duration, transcript=bool(rows), clips=clips,state="ready",stage='Ready to review')
    except Exception as exc:
        job.update(state="failed", error=str(exc))
    ENGINE.stop()
    put("job", job)
    if job["state"]=="ready" and job.get("auto")=="live" and not job["transcript"]:
        job["error"]="Live autopilot held because there is no timed speech transcript."
        put("job",job)
        return
    if job["state"]=="ready" and job.get("auto","off")!="off":
        for clip in job["clips"]:
            try:
                template=get("template",job["template"])
                save_export(job["id"],Export(start=clip["start"],end=clip["end"],template=template["id"],
                    captions=template["captions"] and any(a<clip["end"] and b>clip["start"] for a,b,_ in rows),
                    logo=template["logo"]), automation=job)
            except HTTPException as exc:
                job["error"]=str(exc.detail)
                put("job",job)
                break


class Template(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    framing: str = Field(pattern=r"^(fit|fill|blur|square|landscape|top|bottom|portrait)$")
    caption_style: str = Field(default="clean", pattern=r"^(clean|bold|mint|yellow|box|center|minimal|blue|rose|top|contrast|hindi)$")
    position: str = Field(pattern=r"^(left|right)$")
    captions: bool
    logo: bool


class Export(BaseModel):
    title: str = Field(default="", max_length=100)
    description: str = Field(default="", max_length=2200)
    keywords: list[str] = Field(default_factory=list, max_length=20)
    framing: str = Field(default="", pattern=r"^(|fit|fill|blur|square|landscape|top|bottom|portrait)$")
    start: float = Field(ge=0, allow_inf_nan=False)
    end: float = Field(gt=0, allow_inf_nan=False)
    template: str = "studio"
    captions: bool = True
    crop_x: float = Field(default=0.5,ge=0,le=1,allow_inf_nan=False)
    effect: str = Field(default="none",pattern=r"^(none|vivid)$")
    animation: bool = True
    logo: bool = False


def stamp(value):
    ms = round(value*1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def render(item):
    folder = DATA / item["job"]
    p = item["style"]
    out = item["id"]
    try:
        start, end = item["start"], item["end"]
        args = ["ffmpeg","-y","-v","error","-ss",str(start),"-i","input.mp4"]
        frame = video_filter(p['framing'],p.get('crop_x',0.5))
        if p.get('effect')=='vivid':
            frame += ',eq=contrast=1.04:saturation=1.08'
        if p["captions"]:
            rows = [(max(0,a-start), min(end,b)-start,t) for a,b,t in transcript(folder/"transcript.srt") if a<end and b>start]
            if not rows:
                raise ValueError("No timed captions in this cut. Disable captions or supply a transcript.")
            (folder / f"{out}.srt").write_text("\n\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{t}" for i,(a,b,t) in enumerate(rows,1))+"\n", encoding="utf-8")
            fonts = folder/'fonts'
            if not fonts.exists():
                shutil.copytree(ROOT/'assets/fonts', fonts)
            if p.get('animation', True):
                (folder/f'{out}.ass').write_text(animated_ass(rows,p), encoding='utf-8')
                frame += f",subtitles={out}.ass:fontsdir=fonts"
            else:
                frame += subtitle_filter(p, out)
        graph = frame + '[base]'
        output = "[base]"
        if p["logo"]:
            args += ["-i",item["logo_file"]]
            x = "26" if p["position"]=="left" else "W-w-26"
            graph += f";[1:v]scale=120:100:force_original_aspect_ratio=decrease[mark];[base][mark]overlay={x}:26[v]"
            output = "[v]"
        run(args + ["-filter_complex_threads","1","-filter_complex",graph,"-map",output,"-map","0:a?",
                    "-t",str(end-start),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",
                    "-g","60","-keyint_min","60","-sc_threshold","0","-c:a","aac","-ar","48000","-ac","2","-b:a","192k","-movflags","+faststart",f"{out}.mp4"], folder)
        item["state"] = "ready"
    except Exception as exc:
        item.update(state="failed",error=str(exc))
    with LOCK:
        put("export",item)
        if item["state"]=="ready" and item.get("auto") in ("simulation", "live"):
            errors=[]
            for platform in item["platforms"]:
                try:
                    queue_post(Post(export=out,platform=platform,title=item["title"],description=item["description"],
                                    keywords=", ".join(item["keywords"]),mode=item["auto"]))
                except HTTPException as exc:
                    errors.append(f"{platform}: {exc.detail}")
            if errors:
                item["error"]="; ".join(errors)
                put("export",item)


def work(stop):
    while not stop.is_set():
        for kind, handler in (("job", analyze), ("export", render)):
            with LOCK:
                item = next((item for item in reversed(all_items(kind)) if item["state"]=="queued"), None)
                if item:
                    item.update(state="processing", error="")
                    put(kind, item)
            if item:
                handler(item)
        stop.wait(0.8)


def schedule(stop):
    while not stop.is_set():
        now = datetime.now(ZONE)
        with LOCK:
            settings = get("settings","local")
            post = next((p for p in reversed(all_items("post"))
                         if p["state"]=="scheduled" and datetime.fromisoformat(p["when"])<=now),None)
            if post and not settings["paused"]:
                post.update(state="publishing",processed=now.isoformat())
                put("post",post)
            else:
                post=None
        if post:
            try:
                if post["mode"]=="simulation":
                    post["state"]="simulated"
                else:
                    item=get("export",post["export"])
                    sender={"YouTube": platforms.youtube, "Instagram": platforms.instagram, "Facebook": platforms.facebook}[post["platform"]]
                    url, privacy=sender(post,DATA/item["job"]/(item["id"]+".mp4"))
                    post.update(state="posted",url=url,privacy=privacy)
            except Exception as exc:
                detail=str(exc) if isinstance(exc,platforms.PlatformError) else type(exc).__name__
                stage=post.get('publish_stage','Platform request')
                post.update(state="verify",error=f"{stage}: {detail}. Check the platform before re-queueing.")
            with LOCK:
                current=get("post",post["id"])
                current.update({key:post[key] for key in ("state","url","privacy","error","platform_media_id","publish_stage") if key in post})
                put("post",current)
        stop.wait(1)


def metrics_worker(stop):
    from metrics import sync_loop
    sync_loop(sys.modules[__name__],stop)


def growth_worker(stop):
    from growth import loop
    loop(sys.modules[__name__], stop)


@asynccontextmanager
async def lifespan(app):
    if not all_items("template"):
        put("template",dict(id="studio",**DEFAULT))
    for template in seeded_templates():
        if not any(t['id'] == template['id'] for t in all_items('template')):
            put('template', template)
    if not all_items("settings"):
        put("settings",dict(id="local",paused=False, slots=["12:30","19:00"], adaptive=False))
    for kind in ("job","export"):
        for item in all_items(kind):
            if item["state"]=="processing":
                item["state"]="queued"
                put(kind,item)
    for post in all_items("post"):
        if post["state"]=="deleting":
            post.update(state="verify_delete",delete_error="Restart during deletion. Check the platform before taking further action.")
            put("post",post)
        if post["state"]=="publishing":
            post.update(state="verify",error="Restart during publication. Verify the platform.")
            put("post",post)
    stop = threading.Event()
    for worker in (work,schedule,metrics_worker,growth_worker):
        threading.Thread(target=worker,args=(stop,),daemon=True).start()
    yield
    stop.set()
    ENGINE.stop()


app = FastAPI(title="Clipdesk API", version="2.0.0", lifespan=lifespan, docs_url=None, redoc_url=None)
app.mount("/assets", StaticFiles(directory=ROOT/"assets"), name="assets")


@app.middleware("http")
async def local_only(request: Request, call_next):
    if request.url.hostname not in ("127.0.0.1","localhost","::1"):
        return Response("Use the loopback address.",403)
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).netloc != request.url.netloc:
        return Response("Cross-origin requests are disabled.",403)
    if request.url.path.startswith('/api') or request.url.path == '/openapi.json':
        supplied = request.headers.get('authorization', '').removeprefix('Bearer ')
        cookie = request.cookies.get('clipdesk_session', '')
        if not secrets.compare_digest(supplied, TOKEN) and not secrets.compare_digest(cookie, TOKEN):
            return Response('Authentication required', 401, media_type='text/plain')
    response = await call_next(request)
    if request.url.path in ('/','/app.js','/style.css','/api-explorer.js','/docs') or request.url.path.startswith('/api'):
        response.headers['Cache-Control']='no-store, max-age=0'
        response.headers['Pragma']='no-cache'
        response.headers['Expires']='0'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    return response


@app.get("/",include_in_schema=False)
def home(token: str = ''):
    if token and secrets.compare_digest(token, TOKEN):
        response = RedirectResponse('/', status_code=303)
        response.set_cookie('clipdesk_session', TOKEN, httponly=True, samesite='strict')
        return response
    html=(ROOT/'static/index.html').read_text()
    html=html.replace('/style.css',f'/style.css?v={UI_BUILD}').replace('/app.js',f'/app.js?v={UI_BUILD}')
    html=html.replace('Clipdesk 2.0 · Local AI studio',f'Clipdesk · UI {UI_BUILD}')
    return HTMLResponse(html)


@app.get("/docs",include_in_schema=False)
def api_docs():
    return FileResponse(ROOT/"static/docs.html")


@app.get("/api-explorer.js",include_in_schema=False)
def api_explorer_script():
    return FileResponse(ROOT/"static/docs.js",media_type="text/javascript")


@app.get("/app.js",include_in_schema=False)
def script():
    return FileResponse(ROOT/"static/app.js", media_type="text/javascript")


@app.get("/style.css",include_in_schema=False)
def css():
    return FileResponse(ROOT/"static/style.css", media_type="text/css")


@app.get("/api/state")
def state():
    return {kind+"s":all_items(kind) for kind in ("job","template","export","post","campaign")} | {
        "growth":__import__("growth").snapshot(sys.modules[__name__]), "ui_build":UI_BUILD, "settings":get("settings","local"), "models":ENGINE.status(), "caption_styles":CAPTIONS, "layouts":LAYOUTS,
        "checks":{"ffmpeg":bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), "whisper":bool(os.getenv("WHISPER_MODEL") or ENGINE.installed("whisper")), "llama":bool(shutil.which("llama-server")), "qwen":ENGINE.installed("qwen"), "live":platforms.connections()},
    }


def copy_upload(upload, target, limit):
    size = 0
    with target.open("wb") as dest:
        while chunk := upload.file.read(1024*1024):
            size += len(chunk)
            if size > limit:
                raise HTTPException(413,"File exceeds the import limit")
            dest.write(chunk)
    if not size:
        raise HTTPException(422,"File is empty")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def check_media_url(url):
    target=urlsplit(url)
    if target.scheme!="https" or not target.hostname or target.username or target.password or target.port not in (None,443):
        raise ValueError("Use a public HTTPS direct media link")
    host=target.hostname.lower()
    if host=="youtu.be" or host=="youtube.com" or host.endswith(".youtube.com"):
        raise ValueError("A YouTube watch link goes in Original source URL. Upload the authorized MP4.")
    if any(not ipaddress.ip_address(addr[4][0]).is_global for addr in socket.getaddrinfo(host,443)):
        raise ValueError("Direct media links must resolve to public addresses")


def fetch_media(url, target):
    check_media_url(url)
    temporary=target.with_suffix(".part")
    try:
        with build_opener(ProxyHandler({}),NoRedirect()).open(url,timeout=40) as response, temporary.open("wb") as output:
            if response.headers.get_content_type() not in ("video/mp4","application/octet-stream"):
                raise ValueError("The URL must return an MP4 directly")
            total=0
            while chunk:=response.read(1024*1024):
                total+=len(chunk)
                if total>4*1024**3:
                    raise ValueError("The video exceeds 4 GB")
                output.write(chunk)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


@app.post("/api/jobs",status_code=202)
def upload(video: UploadFile|None=File(None), subtitles: UploadFile|None=File(None),
           media_url: str=Form(""), auto: str=Form("off"), template: str=Form("studio"),
           destinations: str=Form("YouTube"), language: str=Form("auto"), output_language: str=Form("en"), analysis: str=Form("preview"), brief: str=Form(""), campaign_id: str=Form(""),
           source: str=Form(""), credit: str=Form(""), tags: str=Form(""), campaign: str=Form(""),
           rights: bool=Form(False), count: int=Form(3,ge=1,le=10), length: int=Form(35,ge=8,le=90)):
    if output_language not in ('en','hi') or language not in ('auto', 'en', 'hi') or analysis not in ('ai', 'preview'):
        raise HTTPException(422, 'Choose a supported language and analysis mode')
    if campaign_id:
        selected_campaign = get('campaign', campaign_id)
        brief = selected_campaign['brief']
        campaign = selected_campaign['name']
        tags = selected_campaign.get('tags', tags)
    if not rights:
        raise HTTPException(422,"Confirm you have permission to clip the source")
    if source and urlsplit(source).scheme not in ("http","https"):
        raise HTTPException(422,"Enter a valid source URL")
    if bool(video) == bool(media_url):
        raise HTTPException(422,"Choose either an MP4 or a direct video URL")
    targets=sorted(set(destinations.split(",")))
    if auto not in ("off","render","simulation","live") or any(t not in ("YouTube","Instagram","Facebook") for t in targets):
        raise HTTPException(422,"Invalid automation settings")
    get("template",template)
    if auto=="live" and (any(t not in platforms.connections() for t in targets) or not campaign.strip() or not credit.strip()):
        raise HTTPException(422,"Live autopilot requires configured accounts, a campaign name and source credit")
    ident = uuid4().hex
    folder = DATA/ident
    folder.mkdir()
    try:
        if video:
            copy_upload(video,folder/"input.mp4",4*1024**3)
        if subtitles and subtitles.filename:
            copy_upload(subtitles,folder/"transcript.srt",5*1024**2)
        job = dict(id=ident,title=Path(video.filename if video and video.filename else urlsplit(media_url).path or "Untitled").stem or "Untitled",
                   language=language,output_language=output_language,analysis=analysis,brief=brief[:10000],campaign_id=campaign_id,
                   source=source, credit=credit,media_url=media_url,auto=auto,template=template,platforms=targets,
                   tags=tags,campaign=campaign,count=count,length=length,state="queued",clips=[])
        put("job",job)
    except Exception:
        shutil.rmtree(folder)
        raise
    return job


@app.get("/api/jobs/{ident}")
def job_status(ident: str):
    return get("job",ident)


@app.get("/api/jobs/{ident}/source")
def source_video(ident: str):
    job = get("job",ident)
    return FileResponse(DATA/job["id"]/"input.mp4", media_type="video/mp4")


@app.get('/api/jobs/{ident}/thumbnail')
def thumbnail(ident: str):
    job=get('job',ident)
    folder=DATA/job['id']
    target=folder/'thumbnail.jpg'
    if not target.exists():
        if not (folder/'input.mp4').exists():
            raise HTTPException(404,'Video not ready')
        with LOCK:
            run(['ffmpeg','-y','-v','error','-i','input.mp4','-frames:v','1','-vf','scale=360:-2','thumbnail.jpg'],folder,30)
    return FileResponse(target,media_type='image/jpeg')


@app.post("/api/templates", status_code=201)
def add_template(body: Template):
    item = dict(id=uuid4().hex,**body.model_dump())
    put("template",item)
    return item


@app.post("/api/logo")
def upload_logo(logo: UploadFile=File(...)):
    if Path(logo.filename or "").suffix.lower() != ".png":
        raise HTTPException(422,"Choose a PNG logo")
    ident = "logo-"+uuid4().hex+".png"
    path = DATA/ident
    try:
        copy_upload(logo,path,10*1024**2)
        with path.open("rb") as f:
            if f.read(8) != b"\x89PNG\r\n\x1a\n":
                raise HTTPException(422,"Invalid PNG image")
    except Exception:
        path.unlink(missing_ok=True)
        raise
    with LOCK:
        settings = get("settings","local")
        settings["logo_file"] = ident
        put("settings",settings)
    return {"saved":True}


@app.post("/api/jobs/{ident}/exports",status_code=202)
def create_export(ident: str, body: Export):
    return save_export(ident, body)


def save_export(ident: str, body: Export, automation=None):
    job = get("job",ident)
    if job["state"]!="ready" or not body.start < body.end <= job["duration"] or body.end-body.start>180:
        raise HTTPException(422,"Use a valid cut of up to 180 seconds")
    style = get("template",body.template)
    style.update(captions=body.captions,logo=body.logo,animation=body.animation,crop_x=body.crop_x,effect=body.effect)
    if body.framing:
        style['framing'] = body.framing
    logo = get("settings","local").get("logo_file")
    if body.logo and not logo:
        raise HTTPException(422,"Upload a PNG logo in Templates first")
    rows = transcript(DATA/ident/"transcript.srt")
    if body.captions and not any(a<body.end and b>body.start for a,b,_ in rows):
        raise HTTPException(422,"Timed transcript required for captions")
    clip = next((c for c in job['clips'] if abs(c['start']-body.start)<0.01 and abs(c['end']-body.end)<0.01), clip_metadata(rows, body.start, body.end, job['title']))
    description = "\n\n".join(filter(None,[clip.get("description") or clip["excerpt"][:900] or job["title"],job["credit"],job["source"],job["tags"]]))
    item = dict(id=uuid4().hex,job=ident,start=body.start,end=body.end,state="queued",style=style,
                logo_file=str(DATA/logo) if logo else "",title=body.title or clip["title"],description=body.description or description[:2200],keywords=body.keywords or clip["keywords"])
    item["campaign_id"] = job.get("campaign_id", "")
    if automation:
        item.update(auto=automation["auto"], platforms=automation["platforms"])
    put("export",item)
    return item


@app.get("/api/exports/{ident}/video")
def export_video(ident: str, download: bool=False):
    item=get("export",ident)
    if item["state"]!="ready":
        raise HTTPException(409,"Export is not ready")
    return FileResponse(DATA/item["job"]/(ident+".mp4"),media_type="video/mp4",filename="clip-"+ident[:8]+".mp4" if download else None)


@app.delete("/api/exports/{ident}")
def delete_export(ident: str):
    with LOCK:
        item = get("export", ident)
        if item["state"] == "processing":
            raise HTTPException(409, "Wait for this clip to finish rendering.")
        if any(post["export"] == ident and post["state"] in ("scheduled", "publishing")
               for post in all_items("post")):
            raise HTTPException(409, "Cancel this clip’s scheduled posts or wait for publishing to finish.")
        folder = DATA / item["job"]
        try:
            (folder / f"{ident}.srt").unlink(missing_ok=True)
            (folder / f"{ident}.mp4").unlink(missing_ok=True)
        except OSError as exc:
            raise HTTPException(409, "Could not remove the clip files. Close the video and retry.") from exc
        with closing(db()) as conn, conn:
            conn.execute("DELETE FROM records WHERE kind=? AND id=?", ("export", ident))
    return {"deleted": ident}


class Settings(BaseModel):
    paused: bool
    slots: list[str] = Field(min_length=1,max_length=12)
    adaptive: bool


@app.put("/api/settings")
def save_settings(body: Settings):
    if any(not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",slot) for slot in body.slots):
        raise HTTPException(422,"Use 24-hour HH:MM posting times")
    with LOCK:
        item=get("settings","local")
        item.update(body.model_dump())
        item["slots"]=sorted(set(item["slots"]))
        put("settings",item)
    return item


class Post(BaseModel):
    export: str
    platform: str = Field(pattern=r"^(Instagram|YouTube|Facebook)$")
    when: str = ""
    mode: str = Field(default="simulation",pattern=r"^(simulation|live)$")
    title: str = Field(min_length=1,max_length=100)
    description: str = Field(max_length=2200)
    keywords: str = Field(max_length=500)


@app.post("/api/posts",status_code=201)
def queue_post(body: Post):
    if body.mode=="live" and body.platform not in platforms.connections():
        raise HTTPException(422,"Configure the platform credentials before enabling live posting")
    with LOCK:
        if get("export",body.export)["state"]!="ready":
            raise HTTPException(409,"Wait for the clip to render")
        posts=all_items("post")
        active=[p for p in posts if p["platform"]==body.platform and p["state"] not in ("canceled","deleted") and p["mode"]==body.mode]
        if any(p["export"]==body.export for p in active):
            raise HTTPException(409,"This export is already in the queue for that platform")
        now=datetime.now(ZONE)
        if body.when:
            try:
                when=datetime.fromisoformat(body.when)
                when=when.replace(tzinfo=ZONE) if when.tzinfo is None else when.astimezone(ZONE)
            except ValueError:
                raise HTTPException(422,"Enter a valid posting time")
            if when <= now:
                raise HTTPException(422,"Choose a future posting time")
        else:
            settings=get("settings","local")
            occupied={p["when"] for p in active}
            scores=collections.defaultdict(list)
            for p in active:
                if p.get("views") is not None and p.get("url"):
                    scores[datetime.fromisoformat(p["when"]).strftime("%H:%M")].append(p["views"])
            order=settings["slots"]
            if settings["adaptive"] and len([s for s in order if len(scores[s])>=3])>=2 and len(active)%4!=3:
                order=sorted(order,key=lambda s: sum(scores[s])/len(scores[s]) if len(scores[s])>=3 else -1,reverse=True)
            candidates=(datetime.combine(now.date()+timedelta(days=day),datetime.strptime(slot,"%H:%M").time(),ZONE)
                        for day in range(len(active)+2) for slot in order)
            when=next(t for t in candidates if t>now and t.isoformat() not in occupied)
        item=body.model_dump() | dict(id=uuid4().hex,state="scheduled",when=when.isoformat())
        put("post",item)
    return item


class Outcome(BaseModel):
    views: int|None = Field(default=None,ge=0)
    payout: float|None = Field(default=None,ge=0,allow_inf_nan=False)
    likes: int|None = Field(default=None,ge=0)
    comments: int|None = Field(default=None,ge=0)
    shares: int|None = Field(default=None,ge=0)
    saves: int|None = Field(default=None,ge=0)
    url: str = ""
    submission: str = Field(default="",max_length=60)


@app.put("/api/posts/{ident}/outcome")
def outcome(ident: str, body: Outcome):
    if body.url and urlsplit(body.url).scheme not in ("https","http"):
        raise HTTPException(422,"Enter an HTTP or HTTPS URL")
    with LOCK:
        item=get("post",ident)
        item.update(body.model_dump())
        history=item.get('outcome_history',[])
        history.append(dict(recorded_at=datetime.now(ZONE).isoformat(),**body.model_dump()))
        item['outcome_history']=history[-365:]
        put("post",item)
    return item


@app.delete("/api/posts/{ident}")
def cancel(ident: str):
    with LOCK:
        item=get("post",ident)
        if item["state"]!="scheduled":
            raise HTTPException(409,"Only scheduled posts can be canceled")
        item["state"]="canceled"
        put("post",item)
    return item


@app.get("/api/history.csv")
def history():
    output=io.StringIO()
    writer=csv.writer(output)
    fields=["title","platform","when","state","views","payout","url","submission"]
    writer.writerow(fields)
    for post in all_items("post"):
        values=[post.get(key,"") for key in fields]
        writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v for v in values])
    return Response(output.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=clipdesk-history.csv"})


from extensions import install_routes
install_routes(sys.modules[__name__])
from review import install as install_review
install_review(sys.modules[__name__])
from metrics import install as install_metrics
install_metrics(sys.modules[__name__])
from growth import install as install_growth
install_growth(sys.modules[__name__])


if __name__=="__main__":
    import uvicorn
    print('Open Clipdesk at http://127.0.0.1:'+os.getenv('CLIPDESK_PORT','8765')+'/?token='+TOKEN)
    uvicorn.run(app,host="127.0.0.1",port=int(os.getenv("CLIPDESK_PORT","8765")), access_log=False)
