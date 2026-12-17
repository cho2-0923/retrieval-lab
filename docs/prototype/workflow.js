const allQ=Object.keys(data.questions), book=Object.keys(data.docs);
let scope=['1192','947'],draft;
const marked={},held={};
for(const q of allQ){marked[q]=new Set();held[q]=new Set()}
const pending=()=>scope.filter(q=>!state.done.has(q));
const completed=()=>scope.filter(q=>state.done.has(q));
const status=q=>state.done.has(q)?'완료':held[q].size?'보류':'대기';
const title=q=>'Q'+q+' · '+data.questions[q];
function change(q){
 state.q=q;state.id=null;state.tab=0;state.unrated=false;state.stage='';state.message='';
 render();
}
function openQ(q){
 if(state.page===2)state.reviewContext=null;
 if(!scope.includes(q))scope.push(q);
 state.page=1;change(q);window.scrollTo(0,0);
}
function nextReview(){pending().length?openQ(pending()[0]):go(0)}
function complete(){
 if(held[state.q].size)return;
 state.done.add(state.q);nextReview();
}
function queuePanel(){
 const row=q=>`<div class="row item"><div><small>Q${q}　·　${status(q)}　·　관련 ${Object.values(state.edits[q]).filter(Boolean).length}개</small><h3>${escapeText(data.questions[q])}</h3></div><div class="group">${btn(state.done.has(q)?'판정 보기':'검수하기',`openQ('${q}')`)}${runs[q]?btn('검색 실험 →',`change('${q}');go(2)`,'active'):''}</div></div>`;
 return `<section class="card spaced"><div class="row"><h2>선택한 질문 · ${scope.length}개</h2>${btn('검수 대상 설정','pick()')}</div>
 <p>선택 범위 완료 ${completed().length} / ${scope.length}　·　전체 완료 ${state.done.size} / ${allQ.length}</p>
 <progress value="${completed().length}" max="${scope.length}"></progress>
 <h3>검수 대기 · ${pending().length}개</h3>
 ${pending().length?pending().map(row).join(''):'<p>선택한 질문을 모두 검수했습니다. 검수 대상 설정에서 범위를 변경할 수 있습니다.</p>'}
 ${completed().length?'<details class="spaced"><summary>검수 완료 · '+completed().length+'개</summary>'+completed().map(row).join('')+'</details>':''}</section>`
}
function pick(){
 draft=new Set(scope);
 const el=document.createElement('dialog');
 document.body.append(el);
 el.innerHTML=`<div class="row"><h2>검수 대상 설정</h2>${btn('닫기','this.closest(\'dialog\').close()')}</div>
 <p>질문을 선택하세요. 범위를 바꿔도 기존 판정은 유지됩니다.</p>
 <div class="group spaced"><input type="search" id="findQ" placeholder="질문 ID 또는 내용" oninput="listQ()"><select id="filterQ" aria-label="검수 상태" onchange="listQ()"><option value="">전체 상태</option><option>대기</option><option>보류</option><option>완료</option></select></div>
 <div class="group spaced">${btn('전체 50개','draft=new Set(allQ);listQ()') }${btn('미완료 전체','draft=new Set(allQ.filter(q=>!state.done.has(q)));listQ()')}${btn('선택 해제','draft.clear();listQ()')}</div>
 <div id="choices"></div><div class="row"><b id="selected"></b><button class="primary" id="start" onclick="startReview()">선택한 질문 검수 시작</button></div>`;
 el.onclose=()=>el.remove();listQ();el.showModal()
}
function listQ(){
 const term=$('#findQ').value.trim().toLowerCase(),s=$('#filterQ').value;
 $('#choices').innerHTML=allQ.filter(q=>(!s||status(q)===s)&&title(q).toLowerCase().includes(term)).map(q=>`<label class="check"><input type="checkbox" value="${q}" ${draft.has(q)?'checked':''} onchange="this.checked?draft.add(this.value):draft.delete(this.value);countQ()"><span>${escapeText(title(q))}</span>${badge(status(q))}</label>`).join('')||'<p>검색된 질문이 없습니다.</p>';
 countQ()
}
function countQ(){$('#selected').textContent=draft.size+'개 선택';$('#start').disabled=!draft.size}
function startReview(){
 scope=[...draft];$('dialog').close();openQ(pending()[0]||scope[0])
}
function question(){
 const q=state.q,g=state.edits[q],reviewing=state.page!==2;
 const options=reviewing?scope:Object.keys(runs);
 return `<div class="row"><h1>${titles[state.page]}</h1><div class="group">
 ${reviewing?btn('검수 대상 설정','pick()'):btn(scope.includes(q)?'정답지 검수 →':'검수 범위에 추가 →',`openQ('${q}')`)}
 ${reviewing&&runs[q]?btn('검색 실험실 →','go(2)'):''}</div></div>
 <section class="card spaced"><div class="row"><small>${reviewing?'현재 검수 질문 · 선택 범위 '+completed().length+' / '+scope.length+' 완료':'저장된 검색 결과 · 예시 질문 2개'}</small>
 <div class="group">${badge('관련 '+Object.values(g).filter(Boolean).length+'개')}${badge('판정 '+Object.keys(g).length+'건')}${badge('검수 '+status(q))}</div></div>
 <div class="question">${select(options.map(k=>[k,title(k)]),q,'change(this.value)')}</div></section>`
}
function choose(id){state.id=id;state.message='';render()}
function tab(n){state.tab=n;state.message='';render()}
function save(action){
 const {q,id}=state,g=state.edits[q],before=g[id];
 if(action==='hold'){
  if(held[q].has(id))held[q].delete(id);
  else {held[q].add(id);state.done.delete(q)}
 }else{
  if(action==='restore'){
   if(id in data.labels[q])g[id]=data.labels[q][id];else delete g[id];
  }else{
   if(!$('#grade').value)return;
   g[id]=Number($('#grade').value)
  }
  held[q].delete(id);
  if(before!==g[id])state.done.delete(q);
 }
 state.message=id+' · '+(held[q].has(id)?'판정을 보류했습니다. 기존 점수는 유지됩니다.':action==='hold'?'보류를 해제했습니다.':action==='restore'?'원본으로 복원했습니다.':'관련도 '+g[id]+'점을 적용했습니다.');
 render()
}
function review(){
 const {q,edits}=state,g=edits[q],t=state.tab||0;
 const stages=runs[q]?.[state.syn[q]||0];
 let ids=Object.keys(g).sort((a,b)=>g[b]-g[a]);
 let tools='';
 if(t===1){
  if(stages){
   ids=[...new Set(state.stage?stages[state.stage]:Object.values(stages).flat())];
   if(state.unrated)ids=ids.filter(k=>!(k in g));
   tools=`<div class="spaced">${select([['','전체 방식 · 중복 제거'],...Object.keys(stages).map(k=>[k,k+' · 상위 10개'])],state.stage||'','state.stage=this.value;render()')}<label><input type="checkbox" ${state.unrated?'checked':''} onchange="state.unrated=this.checked;render()"> 미판정만</label></div>`
  }else{ids=[];tools='<p class="spaced">이 질문의 저장된 검색 결과가 없습니다. 전체 문서에서 직접 찾아보세요.</p>'}
 }
 if(t===2)ids=[...marked[q]];
 if(t===3)ids=[...held[q]];
 const id=state.id=ids.includes(state.id)?state.id:ids[0],doc=data.docs[id];
 const score=n=>n==null?'미판정':n+'점';
 const pos=scope.indexOf(q);
 const actions=state.done.has(q)?btn('다시 검수하기','state.done.delete(state.q);render()'):held[q].size?btn('보류 '+held[q].size+'건 검토','tab(3)','active'):btn(pending().length>1?'검수 완료 후 다음 질문 →':'마지막 질문 검수 완료','complete()','primary');
 return question()+`${state.message?'<div class="note spaced" role="status">'+escapeText(state.message)+'</div>':''}
 <div class="grid review"><section class="card"><div class="tabs">${['정답지','검색 후보','직접 추가 '+marked[q].size,'보류 '+held[q].size].map((v,i)=>btn(v,'tab('+i+')',i===t?'active':'')).join('')}</div>
 <div class="spaced">${btn('＋ 전체 문서에서 찾기','findDocs()','active')}</div>${tools}
 <div class="row spaced"><small>청크 ID · ${ids.length}개</small><small>관련도 점수</small></div>
 <div class="list">${ids.map(k=>btn(`<span>${k}${held[q].has(k)?' · 보류':''}</span><b>${score(g[k])}</b>`,`choose('${k}')`,k===id?'active':'')).join('')||'<p>표시할 청크가 없습니다.</p>'}</div></section>
 <section class="card">${doc?`<div class="row"><small>${id}</small>${badge(doc.topic+' · '+doc.article_type)}</div><div class="row spaced"><h2>${escapeText(doc.title)}</h2>${btn('문서 탐색에서 보기','inspectDoc()')}</div>
 <article>${highlight(doc.text,q==='1192'?'나리마스 산원':q==='947'?'앙카라':'')}</article>
 <hr><div class="row"><h3>관련도 직접 판정</h3><small>원본 ${score(data.labels[q][id])}　/　현재 ${score(g[id])}</small></div>
 <div class="group spaced"><select id="grade" aria-label="관련도">${id in g?'':'<option value="" disabled selected>점수 선택</option>'}${[0,1,2,3].map(n=>`<option value="${n}" ${n===g[id]?'selected':''}>${n}점</option>`).join('')}</select>${btn('판정 적용',"save('grade')",'primary')}${btn(held[q].has(id)?'보류 해제':'판정 보류',"save('hold')")}${btn('원본 복원',"save('restore')")}</div>
 <p class="spaced">0점은 관련 없음, 1~3점은 관련 있음입니다. 보류하면 기존 점수를 유지합니다.</p>`:'<h2>검토할 문단을 선택하세요</h2><p>정답지 또는 검색 후보에서 선택하거나 문서 탐색에서 추가할 수 있습니다.</p>'}</section></div>
 <div class="row spaced"><div class="group">${pos>0?btn('← 이전 질문',`change('${scope[pos-1]}')`):''}${pos<scope.length-1?btn('다음 질문 →',`change('${scope[pos+1]}')`):''}</div><div class="group">${btn('대시보드','go(0)')}${actions}</div></div>`
}
const blank=()=>({term:'',post:'',chunk:'',topic:'',article_type:'',page:0,id:null});
let browse=blank();
function findDocs(){go(3)}
function inspectDoc(){browse={...blank(),post:state.id.split('#')[0],id:state.id};go(3)}
function highlight(text,term){
 const safe=escapeText(text);
 return (term?safe.split(escapeText(term)).join('<mark>'+escapeText(term)+'</mark>'):safe).replaceAll('. ','.\n')
}
function addDoc(){
 const {q}=state,k=browse.id;
 if(!marked[q].has(k)){marked[q].add(k);state.done.delete(q)}
 state.id=k;state.tab=2;state.message=k+' · Q'+q+'의 직접 추가 목록에 있습니다. 기존 점수는 유지됩니다.';go(1)
}
function explorer(){
 const attr=v=>escapeText(v).replaceAll('"','&quot;');
 const input=(k,label)=>`<input type="search" id="${k}" aria-label="${label}" placeholder="${label}" value="${attr(browse[k])}" oninput="updateFilter('${k}',this.value)">`;
 const facet=(k,label,i)=>select([['',label],...data.charts[i].map(([v])=>[v,v])],browse[k],`updateFilter('${k}',this.value)`);
 return question()+`<section class="card spaced"><div class="filters">${input('term','제목·본문 검색')}${input('post','게시글 ID')}${input('chunk','청크 ID')}${facet('topic','전체 주제',0)}${facet('article_type','전체 유형',1)}${btn('초기화','browse=blank();render()')}</div></section>
 <div id="docs">${results()}</div>`
}
function updateFilter(k,v){
 browse[k]=v;browse.page=0;browse.id=null;$('#docs').innerHTML=results()
}
function showDoc(id){browse.id=id;refreshList()}
function refreshList(){
 const y=$('.doclist')?.scrollTop||0;
 $('#docs').innerHTML=results();if($('.doclist'))$('.doclist').scrollTop=y
}
function pageBy(n){browse.page+=n;browse.id=null;$('#docs').innerHTML=results()}
function results(){
 const b=browse,term=b.term.trim(),g=state.edits[state.q];
 const ids=book.filter(k=>{
  const d=data.docs[k];
  return (!b.post.trim()||k.split('#')[0]===b.post.trim())&&(!b.chunk.trim()||k===b.chunk.trim())&&
   (!b.topic||d.topic===b.topic)&&(!b.article_type||d.article_type===b.article_type)&&
   (d.title+' '+d.text).toLowerCase().includes(term.toLowerCase())
 });
 if(!ids.length)return '<div class="card spaced"><h2>조건에 맞는 청크가 없습니다.</h2><p>검색어나 ID를 확인하거나 필터를 초기화하세요.</p></div>';
 if(b.id&&ids.includes(b.id))b.page=Math.floor(ids.indexOf(b.id)/25);
 const subset=ids.slice(b.page*25,b.page*25+25);
 const k=b.id=subset.includes(b.id)?b.id:subset[0],d=data.docs[k];
 const related=allQ.filter(q=>k in state.edits[q]);
 return `<div class="grid review"><section class="card"><div class="row"><h2>검색 결과 ${ids.length.toLocaleString()}개</h2><small>25개씩</small></div>
 <div class="doclist list">${subset.map(id=>btn(`<span>${escapeText(data.docs[id].title)}<br><small>${id} · ${id in g?g[id]+'점':'미판정'}</small></span>`,`showDoc('${id}')`,id===k?'active':'')).join('')}</div>
 <div class="row spaced">${b.page?btn('이전','pageBy(-1)'):'<span></span>'}<small>${b.page+1} / ${Math.ceil(ids.length/25)}</small>${ids.length>(b.page+1)*25?btn('다음','pageBy(1)'):''}</div></section>
 <section class="card"><div class="row"><small>${k}</small>${badge(d.topic+' · '+d.article_type)}</div><h2 class="spaced">${highlight(d.title,term)}</h2>
 <article>${highlight(d.text,term)}</article><div class="group">${btn('같은 문서 모아보기',`browse={...blank(),post:'${k.split('#')[0]}',id:'${k}'};render()`)}${btn('검수로 돌아가기','go(1)')}</div>
 <hr><small>연결된 판정 질문 · ${related.length}개</small>
 ${related.map(q=>`<p>${escapeText(title(q))} · ${state.edits[q][k]}점</p>`).join('')}
 <div class="note spaced">Q${state.q} · ${k in g?'현재 관련도 '+g[k]+'점':'미판정'}<br>추가해도 자동으로 점수가 매겨지지 않습니다.</div>
 <div class="spaced">${btn(marked[state.q].has(k)?'검수에서 열기 →':'이 질문에 추가하고 검수 →','addDoc()','primary')}</div></section></div>`
}
go(0);
