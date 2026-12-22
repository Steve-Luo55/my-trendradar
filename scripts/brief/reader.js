
'use strict';
const $=id=>document.getElementById(id);
const edition=JSON.parse($('dataset').textContent);
const {runs, items, stories, stats}=edition;
const endIndex=runs.length-1;
const esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ico=(name,cls='')=>'<svg aria-hidden="true" class="'+cls+'"><use href="#'+name+'"/></svg>';
const sep='<i class="sep" aria-hidden="true"></i>';
const link=(url,text)=>!/^https?:\/\//i.test(url)?esc(text):'<a href="'+esc(url)+'" rel="noopener noreferrer" target="_blank">'+esc(text)+' '+ico('open')+'</a>';
const tstr=i=>runs[i].date+' '+runs[i].time;
const timeline=x=>'<span class="track" role="img" aria-label="入选轮次 '+x.times.map(i=>i+1).join('、')+'">'+runs.map((r,i)=>'<i class="'+(x.times.includes(i)?'seen':'')+'"></i>').join('')+'</span>';
const safeKey='trendradar-saved-v1';let pins=new Set(),sessionOnly=false;
try{const saved=JSON.parse(localStorage.getItem(safeKey)||'[]');if(Array.isArray(saved))pins=new Set(saved.filter(n=>typeof n==='string'))}catch{sessionOnly=true}
const pin=x=>'<button class="pin" data-pin="'+x.id+'" aria-label="收藏或取消收藏 '+esc(x.title)+'" aria-pressed="'+pins.has(x.key)+'" title="收藏或取消收藏">'+ico('bookmark')+'</button>';
let mode='all',page=1,batch=null;const size=12;
const scopes=[['all','全部',stats.unique],['early','仅早前',stats.unique-stats.last],['last','最后一轮',stats.last],['saved','收藏',0]];
const nav=(s,clear=true)=>{mode=s;page=1;batch=null;if(clear){$('q').value='';$('category').value='';$('order').value='recent'}render();focusList()};
function focusList(){$('library-title').focus({preventScroll:true});$('library').scrollIntoView({block:'start'})}
function goBatch(i){mode='all';page=1;batch=i;$('q').value='';$('category').value='';$('order').value='recent';render();focusList()}
function modal(label,heading,body){$('dlabel').textContent=label;$('dbody').innerHTML='<h2 id="dtitle">'+esc(heading)+'</h2>'+body;$('modal').showModal();$('modal').scrollTop=0;$('close').focus({preventScroll:true})}
$('close').onclick=()=>$('modal').close();
$('modal').onclick=e=>{if(e.target===$('modal')){const r=e.target.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)$('modal').close()}};
function itemDetail(x){
 const original=['百度热搜','微博','bilibili 热搜'].includes(x.src)?' · 搜索入口':'';
 const rankText=x.ranks.some(r=>r)?'<div class="small">入选时的榜单排名　'+x.ranks.map((r,i)=>'<span style="white-space:nowrap;display:inline-block;margin-right:12px">'+runs[x.times[i]].time+' 第 '+r+' 名</span>').join('')+'</div>':'';
 return '<div class="ditem"><div class="row"><b>'+esc(x.src+original)+'</b>'+pin(x)+'</div>'+link(x.url,x.title)+'<div class="subline">'+timeline(x)+'<span>'+x.times.length+' 轮入选</span><span>'+tstr(x.times[0])+' 首次入选</span></div>'+rankText+(edition.readIds.includes(x.id)?'<div class="small">本期选读参考了来源的正文片段</div>':'')+'<div class="small">原始标签　'+esc(x.tags.join(' · '))+'</div>'+(x.titleChanges.length>1?'<div class="small">早前标题　'+esc(x.titleChanges[0])+'</div>':'')+'</div>'
}
function showStory(s){modal('选读 / '+s.category,s.title,'<p>'+esc(s.note)+'</p>'+s.ids.map(id=>itemDetail(items[id])).join('')+'<p>选读供快速了解，请对照原始来源。不同站点收录同一话题，可能引用了同一份报道。</p>')}
function showItem(x){const reason=x.last?'最后一轮仍然入选。':(x.lastRaw?'最后一轮仍有这一链接，但当轮未入选。':'最后一轮的原始清单中已找不到这一链接。');modal('条目记录 / '+x.group,'这条内容何时入选？',itemDetail(x)+'<p>'+reason+' 下表显示各轮的筛选结果，时间均为北京时间。</p><div class="tablewrap"><table><thead><tr><th>采集完成</th><th>是否入选</th><th>来源排名</th></tr></thead><tbody>'+runs.map((r,i)=>{const j=x.times.indexOf(i);return '<tr><td>'+tstr(i)+'</td><td>'+(j===-1?'未入选':'入选')+'</td><td>'+(x.ranks[j]?'第 '+x.ranks[j]+' 名':'—')+'</td></tr>'}).join('')+'</tbody></table></div>')}
function showMethod(){
 modal('数据说明 / 北京时间','这份简报如何汇总？','<p>按实际成功归档的批次汇总。调度可能延迟或缺轮，未入选也可能是来源当轮不可用。点击时间可查看对应的运行记录。</p><div class="tablewrap"><table><thead><tr><th>归档时间</th><th>信源成功</th><th>采集</th><th>入选</th><th>本期初见</th></tr></thead><tbody>'+runs.map((r,i)=>'<tr><td>'+link('https://github.com/Steve-Luo55/my-trendradar/actions/runs/'+r.id,tstr(i))+'</td><td>'+r.sources+'/'+r.configured+'</td><td>'+r.raw+'</td><td>'+r.n+'</td><td>'+r.first+'</td></tr>').join('')+'</tbody></table></div><h3>怎样去重</h3><p>沿用每轮的 AI 分类与相关度阈值，在来源有效期内按同一信源和链接合并，缺链接时按标题。不同来源的报道分别保留，条目数不代表独立事件数。主题取最后一次入选时的标签。对比期为紧邻的前 24 小时，缺轮会影响结果。</p><h3>选读与回放</h3><p>实时版覆盖最近一个采集时刻往前 24 小时。已留存的午报固定保留生成时的版本。其他回放按中午到中午汇总，采用历史分类和标题排序。模型选读最多参考 72 条标题和 6 段正文，未包含正文时仅依据标题。请核对出处。</p><h3>本地收藏</h3><p>收藏保存在当前浏览器。页首计数只统计本期，跨期检索可查看最近 90 天内仍收录的收藏。</p>')
}
$('method').onclick=$('about').onclick=showMethod;
$('saved').onclick=()=>nav('saved');
$('stories').innerHTML=stories.map((s,i)=>'<button class="story" data-story="'+i+'"><span class="num">0'+(i+1)+'</span><span><h3>'+esc(s.title)+'</h3>'+(i===0?'<p>'+esc(s.note)+'</p>':'')+'<span class="meta"><span class="cat">'+esc(s.category)+'</span>'+sep+esc([...new Set(s.ids.map(id=>items[id].src))].join('、'))+(s.ids.length>1?' · '+s.ids.length+' 条出处':'')+(s.ids.every(id=>!items[id].last)?sep+'<span class="old">仅早前入选</span>':'')+'</span></span>'+ico('arrow','angle')+'</button>').join('');
$('chart').innerHTML=runs.map((r,i)=>'<button data-batch="'+i+'" aria-label="查看 '+tstr(i)+' 入选的 '+r.n+' 条"><strong>'+r.n+'</strong><span class="shaft" style="height:'+Math.round(r.n/Math.max(1,...runs.map(b=>b.n))*52)+'px"></span><span class="mono">'+r.time+'</span></button>').join('');

function render(){
 $('savedN').textContent=items.filter(x=>pins.has(x.key)).length;
 const term=$('q').value.trim().normalize('NFKC').toLowerCase(),category=$('category').value,order=$('order').value;
 let rows=items.filter(x=>(category===''||category===x.group)&&(term===''||[x.src,x.group,...x.titleChanges,...x.tags].join(' ').normalize('NFKC').toLowerCase().includes(term))&&(batch===null||x.times.includes(batch)));
 const modes={delta:x=>!x.previous,all:x=>true,early:x=>!x.last,last:x=>x.last,saved:x=>pins.has(x.key)};
 $('tabs').innerHTML=scopes.map(([k,label])=>'<button data-tab="'+k+'" aria-pressed="'+(k===mode)+'">'+label+' <i>'+rows.filter(modes[k]).length+'</i></button>').join('');
 rows=rows.filter(modes[mode]);
 const first=x=>x.times[0],latest=x=>x.times[x.times.length-1];
 rows.sort((a,b)=>order==='repeat'?b.times.length-a.times.length||latest(b)-latest(a)||a.id-b.id:order==='old'?first(a)-first(b)||a.id-b.id:latest(b)-latest(a)||first(b)-first(a)||a.id-b.id);
 const totalPages=Math.max(1,Math.ceil(rows.length/size));page=Math.min(page,totalPages);
 $('nr').textContent=rows.length+' 条';
 const filterText=[batch!==null?tstr(batch)+' 这一轮':'',category,term?'含“'+term+'”':'',mode==='delta'?'前 24 小时未入选':'',mode==='saved'?(sessionOnly?'本次打开期间的收藏':'此浏览器的收藏'):'',mode==='early'?'早前曾入选，最后一轮未入选':'',mode==='last'?'仅看 '+tstr(endIndex)+' 入选的条目':''].filter(Boolean).join(' · ');
 $('status').hidden=!filterText;$('status').innerHTML='<span style="overflow-wrap:anywhere;min-width:0">'+esc(filterText)+'</span><button class="action" data-reset>清空筛选 '+ico('x')+'</button>';
 $('list').innerHTML=rows.slice((page-1)*size,page*size).map(x=>'<div class="news"><div class="news-src"><b>'+esc(x.src)+'</b><small>'+esc(x.group)+'</small></div><button class="headline" data-item="'+x.id+'"><span class="title">'+esc(x.title)+'</span><span class="meta">'+tstr(first(x))+' 首次入选'+sep+'<span class="'+(x.last?'cat':'old')+'">'+(x.last?(first(x)===endIndex?'末轮首次入选':'末轮仍入选'):'仅早前入选')+'</span></span></button><button class="rec" data-item="'+x.id+'" aria-label="查看 '+esc(x.title)+' 的入选记录">'+timeline(x)+x.times.length+' / '+runs.length+' 轮入选</button>'+pin(x)+'</div>').join('')||'<div class="blank"><p>'+(mode==='saved'&&!items.filter(x=>pins.has(x.key)).length?'点条目右侧的书签图标，就能把它留在这里。':'没有符合条件的条目。')+'</p><button class="action" data-reset>查看全部条目 '+ico('arrow')+'</button></div>';
 $('pages').innerHTML=totalPages<2?'':'<button data-page="'+(page-1)+'" '+(page===1?'disabled':'')+'>'+ico('back')+' 上一页</button><span>'+page+' / '+totalPages+'</span><button data-page="'+(page+1)+'" '+(page===totalPages?'disabled':'')+'>下一页 '+ico('arrow')+'</button>';
}
let toastTimer;
function setPin(id){
 const key=items[id].key,was=pins.has(key);
 if(was)pins.delete(key);else pins.add(key);
 try{localStorage.setItem(safeKey,JSON.stringify([...pins]))}catch{sessionOnly=true}
 document.querySelectorAll('[data-pin="'+id+'"]').forEach(b=>b.setAttribute('aria-pressed',String(!was)));
 $('savedN').textContent=items.filter(x=>pins.has(x.key)).length;
 const focusPin=!$('modal').open&&document.activeElement.dataset.pin!==undefined;
 render();
 if(focusPin)($('list').querySelector('[data-pin="'+id+'"]')||$('library-title')).focus({preventScroll:true});
 $('toast').textContent=was?'已取消收藏':(sessionOnly?'已暂存，关闭此页后将清除':'已保存到当前浏览器');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').textContent='',1800)
}
document.addEventListener('click',e=>{const button=e.target.closest('button');if(!button||button.disabled)return;const a=button.dataset;
 if(a.story!==undefined)showStory(stories[+a.story]);
 else if(a.mode)nav(a.mode);
 else if(a.tab){mode=a.tab;page=1;render();$('tabs').querySelector('[data-tab="'+mode+'"]').focus({preventScroll:true})}
 else if(a.batch!==undefined)goBatch(+a.batch);
 else if(a.group!==undefined){nav('all');$('category').value=a.group;render()}
 else if(a.item!==undefined)showItem(items[+a.item]);
 else if(a.pin!==undefined)setPin(+a.pin);
 else if(a.page){page=+a.page;render();focusList()}
 else if(a.reset!==undefined)nav('all');
});
$('q').oninput=$('category').onchange=$('order').onchange=()=>{page=1;render()};
render();

const stamp=t=>t.slice(5,16).replace('-','/').replace('T',' ');
const label=edition.kind==='live'?'滚动 24 小时':edition.kind==='mail'?'午报存档':'历史回放';
$('date').textContent=edition.end.slice(0,10).replaceAll('-','.')+'  ·  '+label;
$('sub').textContent=runs.length+' 轮采集　末轮信源成功 '+runs[endIndex].sources+' / '+runs[endIndex].configured;
$('range').textContent=stamp(edition.start)+' — '+stamp(edition.end)+'　北京时间';
$('byline').textContent=edition.mode==='ai'?'AI 选读 · 点击核对来源':'标题选读 · 未作 AI 归纳';
if(!stories.length)$('stories').innerHTML='<p class="shareline">本期没有可供选读的链接，<a href="../all/">查看本轮采集和筛选状态</a>。</p>';
$('total').textContent=stats.unique;
$('last').textContent=stats.last;
$('early').textContent=stats.unique-stats.last;
$('hit').textContent=stats.hits+' 次入选，按信源和链接去重';
$('portion').style.width=(100*stats.last/Math.max(1,stats.unique))+'%';
$('changes').textContent=stats.unique===stats.last?'最后一轮涵盖了本期全部入选条目。':'有 '+stats.absent+' 条已从末轮原始清单消失，另有 '+(stats.unique-stats.last-stats.absent)+' 条还在清单中，但未再次入选。';
$('topics').innerHTML=Array.from($('category').options).slice(1).map(({value})=>{
 const n=items.filter(x=>x.group===value).length;
 return '<button data-group="'+esc(value)+'">'+esc(value)+'<span style="width:'+Math.round(100*n/Math.max(stats.unique,1))+'%"></span><b>'+n+'</b></button>'
}).join('');
$('delta').textContent=edition.hasPrior?'前 24 小时未入选 '+(stats.unique-stats.previous)+' 条 ↗':'上一窗口缺少记录，暂不比较';
$('delta').disabled=!edition.hasPrior;
$('delta').onclick=()=>nav('delta');
$('bounds').innerHTML=tstr(0)+'<span>'+tstr(endIndex)+'</span>';
$('chart').scrollLeft=$('chart').scrollWidth;
$('edition').onchange=e=>location.assign(e.target.value);
$('ask').onclick=()=>modal('历史问答 / 仓库管理者','对最近 30 天的新闻提问','<p>使用 GitHub 的 Run workflow，填写问题。完成后打开该次运行的 Summary，查看回答和可核对的出处。只检索入选标题，不查询实时网页。</p><p>问题、回答和运行记录可能公开，请勿填写个人信息或密钥。模型调用会使用已配置的额度。</p>'+link('https://github.com/Steve-Luo55/my-trendradar/actions/workflows/ask.yml','打开 GitHub 历史问答'));
let archive;
$('archive').onclick=async()=>{
 modal('跨期检索 / 最近 90 天','搜索已入选的报道','<div class="archive-control"><input id="aq" type="search" placeholder="按标题、来源、标签搜索" aria-label="跨期关键词"><label><input type="checkbox" id="liked"> 仅收藏</label> · <span id="amt" aria-live="polite">正在加载</span></div><div id="archiveList"></div>');
 $('aq').focus();
 try{
  if(!archive){const res=await fetch('archive.json');if(!res.ok)throw Error();archive=await res.json()}
  if(!$('aq'))return;
  let limit=30;
  function search(){
   const q=$('aq').value.trim().toLowerCase().normalize('NFKC');
   const results=archive.filter(x=>(!$('liked').checked||pins.has(x.key))&&[x.title,x.src,x.group,...x.tags].join(' ').normalize('NFKC').toLowerCase().includes(q));
   $('amt').textContent=results.length+' 条结果';
   $('archiveList').innerHTML=results.slice(0,limit).map(x=>'<div class="ditem"><small>'+esc(x.src)+' · '+esc(x.group)+' · '+esc(x.first)+' 至 '+esc(x.last)+' · '+x.count+' 轮</small>'+link(x.url,x.title)+'</div>').join('')+(results.length>limit?'<button class="action" id="more">再显示 30 条</button>':'');
   if($('more'))$('more').onclick=()=>{limit+=30;search()}
  }
  $('aq').oninput=$('liked').onchange=()=>{limit=30;search()};search()
 }catch{if($('amt'))$('amt').textContent='加载失败，请在联网时重试'}
};
