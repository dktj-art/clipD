const form=document.getElementById('request');
const result=document.getElementById('output');
const hint=document.getElementById('hint');
const endpoints=[];
fetch('/openapi.json').then(r=>r.json()).then(schema=>{
  for(const [path,methods] of Object.entries(schema.paths)) {
    for(const [method,operation] of Object.entries(methods)) {
      endpoints.push({path,method:method.toUpperCase(),operation});
      form.operation.add(new Option(method.toUpperCase()+' '+path,endpoints.length-1));
    }
  }
  form.operation.onchange=()=>{
    const {path,operation}=endpoints[form.operation.value];
    form.path.value=path;
    form.body.value='';
    hint.textContent=operation.requestBody?.content['multipart/form-data']?
      'Use the dashboard or a multipart HTTP client for file uploads.':'Choose a path and provide JSON when the endpoint accepts a body.';
  };
  form.operation.onchange();
}).catch(error=>result.textContent=error.message);
form.onsubmit=async event=>{
  event.preventDefault();
  const {method,operation}=endpoints[form.operation.value];
  if(operation.requestBody?.content['multipart/form-data'])return;
  try {
    const path=form.path.value;
    if(!path.startsWith('/api/')||path.includes('{'))throw Error('Use a local API path and replace any path parameters.');
    const body=form.body.value.trim();
    const response=await fetch(path,{method,headers:body?{'Content-Type':'application/json'}:{},body:body||undefined});
    const type=response.headers.get('content-type')||'';
    const value=type.includes('json')?JSON.stringify(await response.json(),null,2):
      type.startsWith('text/')?await response.text():'Binary response';
    result.textContent=response.status+' '+response.statusText+'\n\n'+value;
  } catch(error){result.textContent=error.message;}
};
