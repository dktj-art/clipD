"""Desktop settings, campaign management and automation endpoints."""
import secrets
import shutil
from pathlib import Path
from fastapi import HTTPException, File, UploadFile
from pydantic import BaseModel, Field

CONNECTION_FIELDS = {
    'youtube': ['YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN', 'YT_PRIVACY', 'YT_MADE_FOR_KIDS'],
    'instagram': ['IG_ACCOUNT_ID', 'IG_ACCESS_TOKEN', 'META_API_VERSION'],
    'facebook': ['FB_PAGE_ID', 'FB_ACCESS_TOKEN', 'FB_API_VERSION'],
}
SECRET_FIELDS = {'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN', 'IG_ACCESS_TOKEN', 'FB_ACCESS_TOKEN', 'API_KEY'}


class Connection(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    provider: str = Field(pattern=r'^(youtube|instagram|facebook|custom)$')
    fields: dict[str, str]


class Campaign(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    url: str = Field(default='', max_length=2000)
    brief: str = Field(default='', max_length=10000)
    tags: str = Field(default='', max_length=500)
    deadline: str = ''
    currency: str = Field(default='USD', pattern=r'^(USD|INR|EUR|GBP)$')
    rate: float = Field(default=0, ge=0, allow_inf_nan=False)
    status: str = Field(default='active', pattern=r'^(active|completed|paused)$')


class Metadata(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(default='', max_length=2200)
    keywords: list[str] = Field(default_factory=list, max_length=20)


def install_routes(core):
    app = core.app

    @app.get('/api/connections')
    def connections():
        values = core.VAULT.read()
        result = []
        for ident, value in values.items():
            result.append(dict(id=ident, name=value['name'], provider=value['provider'],
                fields={key: '' if key in SECRET_FIELDS else item for key,item in value['fields'].items()},
                saved_secrets=[key for key,item in value['fields'].items() if key in SECRET_FIELDS and item]))
        return dict(connections=result, schemas=CONNECTION_FIELDS, secret_fields=sorted(SECRET_FIELDS))

    @app.put('/api/connections/{ident}')
    def save_connection(ident: str, body: Connection):
        if body.provider != 'custom' and ident != body.provider:
            raise HTTPException(422, 'Use the provider name as its connection ID')
        allowed = CONNECTION_FIELDS.get(body.provider, ['BASE_URL', 'API_KEY'])
        if set(body.fields)-set(allowed) or any(len(v)>10000 for v in body.fields.values()):
            raise HTTPException(422, 'Invalid connection fields')
        if body.fields.get('YT_PRIVACY') and body.fields['YT_PRIVACY'] not in ('private','public','unlisted'):
            raise HTTPException(422, 'Choose private, unlisted or public')
        if body.fields.get('YT_MADE_FOR_KIDS') and body.fields['YT_MADE_FOR_KIDS'] not in ('true','false'):
            raise HTTPException(422, 'Audience setting must be true or false')
        if body.fields.get('BASE_URL') and not body.fields['BASE_URL'].startswith('https://'):
            raise HTTPException(422, 'Custom API base URL must use HTTPS')
        with core.LOCK:
            values = core.VAULT.read()
            fields = values.get(ident, {}).get('fields', {})
            fields.update({k:v.strip() for k,v in body.fields.items() if v.strip() or k not in SECRET_FIELDS})
            values[ident] = body.model_dump() | {'fields':fields}
            core.VAULT.write(values)
            core.platforms.configure(values)
        return {'saved':True, 'status':'configured', 'verified':False}

    @app.delete('/api/connections/{ident}')
    def remove_connection(ident: str):
        with core.LOCK:
            values = core.VAULT.read()
            if ident not in values:
                raise HTTPException(404, 'Connection not found')
            del values[ident]
            core.VAULT.write(values)
            core.platforms.configure(values)
        return {'deleted':True}

    @app.post('/api/connections/facebook/check')
    def check_facebook_connection():
        try:return core.platforms.check_facebook()
        except core.platforms.PlatformError as exc:raise HTTPException(422,str(exc)) from None
        except Exception:raise HTTPException(503,'Facebook connection check failed. Check network access and retry.') from None

    @app.get('/api/automation')
    def automation():
        return {'base_url':'http://127.0.0.1:8765/api', 'token':core.TOKEN,
                'schema':'/openapi.json', 'transport':'REST', 'scope':'Local computer'}

    @app.post('/api/models/{name}/install', status_code=202)
    def install_model(name: str):
        try:
            core.ENGINE.install(name)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        return {'models':core.ENGINE.status()}

    @app.get('/api/health')
    def health():
        return {'status':'ok', 'version':'2.0.1', 'ui_build':core.UI_BUILD, 'ffmpeg':bool(shutil.which('ffmpeg')),
                'whisper':bool(shutil.which('whisper-cli')), 'llama':bool(shutil.which('llama-server'))}

    @app.post('/api/campaigns', status_code=201)
    def create_campaign(body: Campaign):
        item = body.model_dump() | {'id':core.uuid4().hex}
        core.put('campaign', item)
        return item

    @app.put('/api/campaigns/{ident}')
    def update_campaign(ident: str, body: Campaign):
        with core.LOCK:
            core.get('campaign',ident)
            item=body.model_dump() | {'id':ident}
            core.put('campaign', item)
        return item

    @app.put('/api/exports/{ident}')
    def metadata(ident: str, body: Metadata):
        with core.LOCK:
            item=core.get('export',ident)
            if item['state'] in ('processing','queued'):
                raise HTTPException(409, 'Wait for rendering to finish')
            item.update(body.model_dump())
            core.put('export',item)
        return item

    @app.get('/api/exports/{ident}')
    def export_status(ident: str):
        return core.get('export', ident)

    @app.post('/api/{kind}/{ident}/retry', status_code=202)
    def retry(kind: str, ident: str):
        if kind not in ('jobs','exports'):
            raise HTTPException(404, 'Unknown resource')
        with core.LOCK:
            item=core.get(kind[:-1],ident)
            if item['state'] != 'failed':
                raise HTTPException(409, 'Only failed tasks can be retried')
            item.update(state='queued',error='',stage='Queued')
            core.put(kind[:-1],item)
        return item

    @app.get('/api/jobs/{ident}/transcript')
    def get_transcript(ident: str):
        core.get('job',ident)
        path=core.DATA/ident/'transcript.srt'
        return {'srt':path.read_text(encoding='utf-8-sig') if path.exists() else ''}

    @app.put('/api/jobs/{ident}/transcript')
    def save_transcript(ident: str, body: dict[str,str]):
        content=body.get('srt','')
        if len(content)>5*1024**2:
            raise HTTPException(422,'Transcript exceeds 5 MB')
        with core.LOCK:
            job=core.get('job',ident)
            if job['state'] in ('queued','processing') or any(e['job']==ident and e['state'] in ('queued','processing') for e in core.all_items('export')):
                raise HTTPException(409,'Wait for processing and rendering to finish')
            folder=core.DATA/ident
            temporary=folder/'transcript.edit.srt'
            temporary.write_text(content,encoding='utf-8')
            try:
                rows=core.transcript(temporary)
                if not rows or any(not (core.math.isfinite(a) and core.math.isfinite(b) and 0<=a<b) for a,b,_ in rows):
                    raise ValueError('Use valid SRT timestamps with an end after each start')
                temporary.replace(folder/'transcript.srt')
            except (ValueError,IndexError) as exc:
                raise HTTPException(422,str(exc))
            finally:
                temporary.unlink(missing_ok=True)
            job['transcript']=True
            core.put('job',job)
        return {'saved':True}

    @app.delete('/api/jobs/{ident}')
    def delete_job(ident: str):
        with core.LOCK:
            job=core.get('job',ident)
            if job['state'] in ('processing','queued'):
                raise HTTPException(409,'Wait for analysis to finish')
            if any(e['job']==ident for e in core.all_items('export')):
                raise HTTPException(409,'Delete this project’s generated clips first')
            folder=core.DATA/ident
            trash=core.DATA/(ident+'.deleted')
            if folder.exists():
                folder.rename(trash)
            try:
                with core.closing(core.db()) as conn, conn:
                    conn.execute('DELETE FROM records WHERE kind=? AND id=?',('job',ident))
            except Exception:
                if trash.exists(): trash.rename(folder)
                raise
            shutil.rmtree(trash,ignore_errors=True)
        return {'deleted':ident}
