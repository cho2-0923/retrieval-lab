const titles=['대시보드','정답지 검수','검색 실험실'];
const colors=['#215acb','#7840c1','#b64b09','#08766a'];
const paths=[
'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
'M8 5H4v16h16V5h-4M8 3h8v4H8zM8 14l3 3 5-6',
'M9 3h6M10 3v7l-6 9q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8',
'M5 3h10l4 4v14H5zM9 11h6M9 15h5',
'M12 3L2 8l10 5 10-5zM2 12l10 5 10-5M2 16l10 5 10-5',
'M4 4h16v13H9l-5 4zM10 9a2 2 0 1 1 3 2l-1 1M12 14v1'];
const icon=i=>'<svg viewBox="0 0 24 24"><path d="'+paths[i]+'"/></svg>';
const state={q:'1192',page:0,done:new Set(),edits:structuredClone(data.labels),syn:{},seen:new Set()};
const $=s=>document.querySelector(s);
const escapeText=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const btn=(label,action,cls='')=>`<button class="${cls}" onclick="${action}">${label}</button>`;
const badge=s=>`<span class="tag">${s}</span>`;
const select=(items,chosen,fn)=>`<select aria-label="선택" onchange="${fn}">${items.map(([v,t])=>`<option value="${v}" ${v===chosen?'selected':''}>${escapeText(t)}</option>`).join('')}</select>`;
function go(page){state.page=page;render();window.scrollTo(0,0)}
function change(q){state.q=q;state.id=null;state.filter=false;render()}
function choose(id){state.id=id;render()}
const samples=['1192','947'];
const pending=()=>samples.filter(q=>!state.done.has(q));
function nextReview(){
 const next=pending()[0];
 if(!next){go(0);return}
 change(next);go(1);
}
function complete(){state.done.add(state.q);nextReview()}
function reopen(){state.done.delete(state.q);render()}
function reviewAction(){
 if(state.done.has(state.q))return btn('다시 검수하기','reopen()')+btn('대시보드로','go(0)');
 return btn(pending().length>1?'이 질문 검수 완료 후 다음 질문 →':'마지막 질문 검수 완료','complete()','primary');
}
function dashboard(){
 const counts=['원본 문서','검색 청크','평가 질문','관련도 판정'];
 return `<div class="row"><div><h1>대시보드</h1><p>MIRACL Korean · 위키백과 한국어 검색 평가 데이터셋</p></div>${pending().length?btn(state.done.size?'검수 이어가기 →':'정답지 검수 시작  →','nextReview()','primary'):btn('검색 실험실 →','go(2)','primary')}</div>
 <div class="grid stats">${counts.map((t,i)=>`<div class="card stat"><div class="row"><p>${t}</p>${icon([3,4,5,1][i])}</div><strong>${data.totals[i].toLocaleString()}</strong> <small>${i===3?'건':'개'}</small></div>`).join('')}</div>
 <div class="grid pair">${data.charts.map((chart,i)=>`<section class="card"><div class="row"><h2>${i?'문서 유형':'주제'}별 분포</h2><small>청크 수</small></div><div class="chart ${i?'violet':''}">${chart.map(([t,n])=>`<div class="bar"><span>${t}</span><div class="track"><i style="width:${100*n/chart[0][1]}%"></i></div><b>${n}</b></div>`).join('')}</div></section>`).join('')}</div>
 <div class="row spaced"><h2>검수 대기 · ${pending().length}개</h2><small>시안용 질문 2개 중 ${state.done.size}개 검수 완료</small></div>
 <p>시안용 질문 중 검수 완료로 표시하지 않은 질문입니다. 관련도 점수와 무관합니다.</p>
 ${pending().length?pending().map(reviewRow).join(''):'<div class="card spaced"><h2>검수할 질문이 없습니다.</h2><p>시안용 질문 2개를 모두 검수했습니다. 완료 목록에서 다시 열 수 있습니다.</p></div>'}
 ${state.done.size?'<h2 class="spaced">검수 완료 · '+state.done.size+'개</h2>'+[...state.done].map(reviewRow).join(''):''}`;
}
function reviewRow(q){
 return `<div class="card spaced row"><div><small>Q${q}　·　관련 청크 ${Object.values(state.edits[q]).filter(Boolean).length}개</small><h3>${data.questions[q]}</h3></div><div class="group">${btn(state.done.has(q)?'판정 보기':'검수하기',`change('${q}');go(1)`)}${btn('검색 실험 →',`change('${q}');go(2)`,'active')}</div></div>`
}
function question(){
 const q=state.q,g=state.edits[q];
 return `<div class="row"><h1>${titles[state.page]}</h1>${btn(state.page===1?'검색 실험실 →':'정답지 검수 →',state.page===1?'go(2)':'go(1)')}</div>
 <div class="card row spaced"><div>${select(['1192','947'].map(k=>[k,'Q'+k+'　'+data.questions[k]]),q,'change(this.value)')}</div><div class="group"><span class="muted">판정 ${Object.keys(g).length}건</span>${badge('관련 '+Object.values(g).filter(Boolean).length+'개')}${state.done.has(q)?badge('검수 완료'):''}</div></div>`
}
function save(restore){
 const {q,id,edits}=state;
 if(!restore && !$('#grade').value)return;
 const previous=edits[q][id];
 if(restore && !(id in data.labels[q]))delete edits[q][id];
 else edits[q][id]=restore?data.labels[q][id]:Number($('#grade').value);
 if(previous!==edits[q][id])state.done.delete(q);render();$('#feedback').textContent=restore?'원본으로 복원했습니다.':'이 시안에만 적용했습니다.';
}
function review(){
 const {q,edits}=state,g=edits[q];
 const ids=state.filter?[...new Set(Object.values(runs[q][state.syn[q]||0]).flat())]:Object.keys(g).sort((a,b)=>g[b]-g[a]);
 const id=state.id=ids.includes(state.id)?state.id:ids[0],doc=data.docs[id];
 const original=data.labels[q][id];
 return question()+`<div class="grid review"><section class="card"><div class="group">${['등록 청크','검색 후보'].map((t,i)=>btn(t,'state.filter='+i+';render()',Number(!!state.filter)===i?'active':'')).join('')}</div>
 <div class="row spaced" style="padding:0 10px"><small>청크 ID</small><small>관련도 점수</small></div><div class="list">${ids.map(k=>btn(`<span>${k}</span><b>${k in g?g[k]+'점':'미판정'}</b>`,`choose('${k}')`,id===k?'active':'')).join('')}</div></section>
 <section class="card"><div class="row"><small>${id}</small>${badge(doc.topic+' · '+doc.article_type)}</div><h2 class="spaced">${escapeText(doc.title)}</h2>
 <article>${escapeText(doc.text).replaceAll('나리마스 산원','<mark>나리마스 산원</mark>').replaceAll('앙카라','<mark>앙카라</mark>').replaceAll('. ','.\n')}</article>
 <hr><div class="row"><h3>관련도 직접 판정</h3><small>원본 ${original==null?'미판정':original+'점'}　/　현재 ${g[id]==null?'미판정':g[id]+'점'}</small></div>
 <div class="group spaced"><select id="grade" aria-label="관련도">${id in g?'':'<option value="" disabled selected>점수 선택</option>'}${[0,1,2,3].map(n=>`<option value="${n}" ${n===g[id]?'selected':''}>${n}점</option>`).join('')}</select>${btn('판정 적용','save(false)','primary')}${btn('원본 복원','save(true)')}</div>
 <p class="spaced" id="feedback" role="status">본문이 질문에 답할 근거인지 읽고 판단하세요. 0점은 관련 없음, 1~3점은 관련 있음입니다. 미판정은 아직 점수가 없는 상태입니다.</p></section></div>
 <div class="row spaced"><small>검수 완료는 질문 전체에 적용됩니다. 점수를 바꾸지 않아도 됩니다.</small><div class="group">${reviewAction()}</div></div>`
}
function metrics(ids,g){
 const grades=ids.map(id=>g[id]||0),positive=Object.values(g).filter(Boolean).sort((a,b)=>b-a);
 const dcg=arr=>arr.slice(0,10).reduce((s,n,i)=>s+n/Math.log2(i+2),0);
 const first=grades.findIndex(Boolean)+1,count=grades.filter(Boolean).length;
 return [count+'/'+positive.length,count/(positive.length||1),first?1/first:0,dcg(grades)/(dcg(positive)||1)];
}
function applyRun(){state.syn[state.q]=Number($('#syn').checked);state.seen.add(state.q);render()}
function lab(){
 const {q,edits}=state,g=edits[q],syn=state.syn[q]||0;
 const stages=Object.entries(runs[q][syn]),keys=Object.keys(g).filter(k=>g[k]).sort((a,b)=>g[b]-g[a]);
 const id=keys.includes(state.id)?state.id:keys[0];
 const ranks=stages.map(([,ids])=>ids.indexOf(id)+1);
 const node=i=>`<div class="node" style="color:${colors[i]}">${stages[i][0]}<strong>${ranks[i]?ranks[i]+'위':'순위 밖'}</strong></div>`;
 const delta=ranks[2]-ranks[3];
 const msg=!ranks[0]&&!ranks[1]?'두 후보 목록에서 모두 빠졌습니다.':!ranks[2]?'RRF 상위 10개에서 제외됐습니다.':delta===0?'리랭킹 후에도 순위가 같습니다.':`리랭킹 후 ${ranks[2]}위에서 ${ranks[3]}위로 ${Math.abs(delta)}계단 ${delta>0?'올랐습니다':'내려갔습니다'}.`;
 const initial=runs[q][0].BM25.indexOf(id)+1;
 return question()+`<div class="grid lab"><section class="card"><h2>검색 설정</h2><hr><h3>BM25</h3>
 <label><input type="checkbox" id="syn" ${syn?'checked':''} onchange="$('#pending').textContent=this.checked!==Boolean(${syn})?'변경 사항 미적용':''"> 동의어 확장</label>
 <p>병원 → 병원, 산원</p><hr>
 ${[['kNN 후보 수','50'],['유사도 제한','없음'],['분류 필터','전체'],['RRF 가중치','1 : 1']].map(([a,b])=>`<div class="row spaced"><small>${a}</small><b>${b}</b></div>`).join('')}
 <hr>${btn('설정 적용 · 결과 보기','applyRun()','primary')}<p id="pending" role="status"></p><p class="spaced">시안에서는 동의어만 바꿀 수 있습니다. 실제 검색에서 저장한 순위를 사용합니다.</p></section>
 <div><section class="card"><div class="row"><h2>근거 청크 순위</h2>${id?select(keys.map(k=>[k,k+' · '+data.docs[k].title]),id,'choose(this.value)'):''}</div>
 ${id?`<div class="flow"><div>${node(0)}${node(1)}</div><svg viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M0 24H25Q50 24 50 50H100M0 76H25Q50 76 50 50"/></svg>${node(2)}<svg viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M0 50H100"/></svg>${node(3)}</div><div class="note">${syn?'동의어 적용 시 BM25 '+(initial||'순위 밖')+' → '+(ranks[0]||'순위 밖')+' · ':''}${msg}</div>`:'<p>관련 청크가 없습니다. 정답지를 확인하세요.</p>'}</section>
 <section class="card spaced"><div class="row"><h2>검색 성능</h2>${badge(syn?'동의어 적용':'기본 설정')}</div><table class="spaced"><thead><tr><th>단계</th><th>발견</th><th>Recall@10</th><th>RR@10</th><th>nDCG@10</th></tr></thead><tbody>
 ${stages.map(([name,ids],i)=>`<tr><td style="color:${colors[i]}"><b>${name}</b></td>${metrics(ids,g).map(x=>'<td>'+(typeof x==='number'?x.toFixed(4):x)+'</td>').join('')}</tr>`).join('')}</tbody></table>
 <p class="spaced">${keys.length>10?'관련 청크가 '+keys.length+'개이므로 Recall@10 상한은 '+(10/keys.length).toFixed(4)+'입니다.':'발견 수는 상위 10개에 포함된 관련 청크 수입니다.'}</p></section></div></div>`
}
function render(){
 $('nav').innerHTML=titles.map((t,i)=>'<small>'+['OVERVIEW','DATA','EVALUATION'][i]+'</small>'+btn(icon(i)+t,'go('+i+')',state.page===i?'active':'')).join('');
 $('#crumb').textContent='Retrieval Lab　/　'+titles[state.page];
 $('#screen').innerHTML=[dashboard,review,lab][state.page]();
 const active=$('.list .active');if(active)active.parentElement.scrollTop=active.offsetTop-active.parentElement.offsetTop;
}
go(0);
