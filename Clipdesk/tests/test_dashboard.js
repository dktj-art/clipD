'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const elements=new Map();
const element=id=>{if(!elements.has(id))elements.set(id,{innerHTML:'',textContent:'',addEventListener(){},close(){},showModal(){},classList:{}});return elements.get(id);};
const context=vm.createContext({console,URL,document:{currentScript:{src:'http://127.0.0.1/app.js?v=test'},getElementById:element,querySelectorAll:()=>[],addEventListener(){}},location:{hash:'#analytics',reload(){}},window:{addEventListener(){}},fetch:()=>new Promise(()=>{}),setInterval(){},setTimeout(){},clearTimeout(){},FormData:class{},crypto:{randomUUID:()=>''}});
vm.runInContext(fs.readFileSync(path.join(__dirname,'../static/app.js'),'utf8'),context);
vm.runInContext(`state={posts:[],jobs:[],exports:[],campaigns:[],templates:[],caption_styles:[],layouts:[],models:[],checks:{qwen:false,ffmpeg:true,llama:false,live:[]},settings:{paused:false}};connections={connections:[]};`,context);
for(const route of ['home','studio','library','ready','templates','campaigns','publishing','analytics','growth','discovery','settings','automation']){
 context.location.hash='#'+route;vm.runInContext('renderPage()',context);assert(element('content').innerHTML.includes('<'),route+' did not render');
}
vm.runInContext(`state.posts=[{mode:'live',platform:'YouTube',views:1000,likes:10,comments:2,shares:3,saves:5,payout:50,title:'Test',outcome_history:[{recorded_at:'2026-12-06T10:00:00Z',views:1000}]}];`,context);
const analytics=vm.runInContext('analytics()',context);assert(analytics.includes('1,000'));assert(analytics.includes('2.00%'));assert(analytics.includes('₹50'));
vm.runInContext(`state.exports=[{id:'clip',job:'source',state:'ready',title:'Test',start:0,end:10,keywords:[]}];`,context);
const cards=vm.runInContext('ready()',context);assert(cards.includes('/api/jobs/source/thumbnail'));assert(cards.includes('data-action="ready-review"'));
const projects=vm.runInContext(`projectRows([{id:'source',title:'Test',state:'ready'}])`,context);assert(projects.includes('<img'));assert(projects.includes('data-action="batch"'));
vm.runInContext(`state.growth={settings:{niche:'Gaming',language:'en',countries:['US'],daily_limit:1,discovery_enabled:false,bio:''},accounts:[{platform:'Instagram',configured:false}],sources:[],candidates:[],programmes:[],profiles:[],drafts:[],audience_reports:[],actions:['Start here'],bio_suggestion:'Gaming highlights'};`,context);
for(const route of ['growth','discovery']){context.location.hash='#'+route;vm.runInContext('renderPage()',context);assert(element('content').innerHTML.includes(route==='growth'?'Monetisation progress':'Discovery inbox'));}
vm.runInContext(`state.growth.candidates=[{id:'safe',kind:'news',title:'<script>alert(1)</script>',rights:'unknown',source_name:'Test',published_at:'2026-12-07T00:00:00Z',reason:'Recent',url:'https://news.google.com/rss/articles/test'}];`,context);
const inbox=vm.runInContext('discovery()',context);assert(!inbox.includes('<script>alert'));assert(inbox.includes('&lt;script&gt;'));assert(inbox.includes('Permission needed'));
console.log('PASS: all dashboard route renderers, empty/populated Analytics, thumbnails and review/batch entry points');
