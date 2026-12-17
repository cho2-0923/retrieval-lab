// Offline records point at immutable rankings in ranks.js. Never call the live services.
const records=[];
const compare={q:'1192',pair:[],term:'',snapshot:false,focus:null};
const setting=s=>s?'동의어 적용':'기본 설정';
function record(q,syn,name,note,example=false){
 const id='R'+String(records.length+1).padStart(3,'0');
 records.push({id,q,syn,name,note,grades:structuredClone(example?data.labels[q]:state.edits[q]),
   date:example?'12.17 · 예시':new Date().toLocaleString('ko-KR',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false})});
 return id
}
for(const q of ['1192','947']){
 record(q,0,'기본 설정','비교 기준 · 가중치 1 : 1',true);
 record(q,1,'동의어 확장','병원과 산원을 함께 검색',true);
}
function compareQuestion(q){
 compare.q=q;compare.term='';compare.focus=null;
 compare.pair=records.filter(r=>r.q===q).slice(-2).map(r=>r.id)
}
compareQuestion('1192');
function showRecords(q){compareQuestion(q);go(4)}
function saveDialog(){
 const q=state.q,syn=state.syn[q]||0;
 if(Number($('#syn').checked)!==syn){$('#pending').textContent='변경한 설정을 먼저 적용하세요.';return}
 const dialog=document.createElement('dialog');
 dialog.innerHTML=`<form><h2>실험 기록 저장</h2><p>Q${q} · ${setting(syn)} · 새로고침 전까지 유지됩니다.</p>
 <label>실험명<input required maxlength="50" name="runName" value="${setting(syn)} · Q${q}"></label>
 <label>검토 메모<textarea name="memo" rows="3" maxlength="240" placeholder="확인할 내용이나 관찰 결과를 적어 보세요."></textarea></label>
 <div class="group">${btn('취소','event.preventDefault();this.closest(\'dialog\').close()')}<button class="primary">저장 후 비교</button></div></form>`;
 document.body.append(dialog);
 dialog.onclose=()=>dialog.remove();
 dialog.querySelector('form').onsubmit=e=>{
  e.preventDefault();const fields=new FormData(e.target),name=fields.get('runName').trim();
  if(!name)return;
  record(q,syn,name,fields.get('memo').trim());dialog.close();showRecords(q)
 };
 dialog.showModal()
}
function toggleRecord(id){
 const pair=compare.pair;
 if(pair.includes(id))pair.splice(pair.indexOf(id),1);
 else if(pair.length<2)pair.push(id);
 compare.focus=null;updateComparison()
}
function updateComparison(){
 $('#recordList').innerHTML=recordList();
 $('#comparison').innerHTML=comparison()
}
function recordList(){
 const {q,pair,term}=compare;
 const filtered=records.filter(r=>r.q===q&&[title(q),r.name,r.id,r.note].join(' ').toLowerCase().includes(term.trim().toLowerCase()));
 return filtered.map(r=>{
  const i=pair.indexOf(r.id);
  return `<label class="runRow ${i<0?'':'picked'}"><input type="checkbox" aria-label="${r.id}" ${i>=0?'checked':pair.length===2?'disabled':''} onchange="toggleRecord('${r.id}')">
  <span><b>${i<0?'':i?'B · ':'A · '}${escapeText(r.name)}</b><small>${r.id}　${r.date}</small></span><span>${setting(r.syn)}</span><small>${escapeText(r.note)||'메모 없음'}</small></label>`
 }).join('')||'<p class="spaced">일치하는 기록이 없습니다. 검색어를 변경하세요.</p>'
}
const signed=n=>Math.abs(n)<.00005?'—':(n>0?'+':'')+n.toFixed(4);
function comparison(){
 const {pair,q,snapshot}=compare;
 const header=`<div class="row"><h2>실험 비교 · ${pair.length} / 2</h2><div class="group">
 ${pair.length===2?btn('A ↔ B 전환','compare.pair.reverse();updateComparison()'):''}
 ${btn('선택 해제','compare.pair=[];updateComparison()')}</div></div>`;
 if(pair.length!==2)return header+'<p class="spaced">같은 질문의 기록 두 개를 선택하세요. 먼저 선택한 기록이 기준 A입니다.</p>';
 const [a,b]=pair.map(id=>records.find(r=>r.id===id));
 const grades=r=>snapshot?r.grades:state.edits[q];
 const keys=[...new Set([a,b].flatMap(r=>Object.keys(grades(r)).filter(k=>grades(r)[k])))];
 const focus=keys.includes(compare.focus)?compare.focus:keys[0];
 const rank=(r,n)=>runs[q][r.syn][n].indexOf(focus)+1;
 const rows=Object.keys(runs[q][0]).map((stage,i)=>{
  const [x,y]=[a,b].map(r=>metrics(runs[q][r.syn][stage],grades(r)));
  const ra=rank(a,stage),rb=rank(b,stage);
  return `<tr><td style="color:${colors[i]}"><b>${stage}</b></td><td>${focus?(ra||'밖')+' → '+(rb||'밖'):'—'}</td>
  ${[1,2,3].map(k=>`<td>${x[k].toFixed(4)} → ${y[k].toFixed(4)}<small class="${y[k]>x[k]?'up':y[k]<x[k]?'down':''}">${signed(y[k]-x[k])}</small></td>`).join('')}</tr>`
 }).join('');
 return header+`<div class="grid pair">${[a,b].map((r,i)=>`<div class="runLabel"><b>${i?'B':'A'} · ${r.id}　${escapeText(r.name)}</b><p>${setting(r.syn)} · 후보 50 · 가중치 1 : 1</p></div>`).join('')}</div>
 <div class="row spaced"><div class="group">${btn('최신 판정으로 비교','compare.snapshot=false;updateComparison()',snapshot?'':'active')}${btn('저장 당시 판정','compare.snapshot=true;updateComparison()',snapshot?'active':'')}</div>
 ${focus?select(keys.map(k=>[k,'근거 '+k]),focus,'compare.focus=this.value;updateComparison()'):'관련 청크 없음'}</div>
 <p class="spaced">${snapshot?'각 실험의 저장 시점 판정을 사용합니다. 판정 차이도 지표에 반영됩니다.':'A와 B에 같은 최신 판정을 적용합니다.'}　변화량은 B − A입니다.</p>
 <div class="scroll"><table class="spaced"><thead><tr><th>단계</th><th>근거 순위</th><th>Recall@10</th><th>RR@10</th><th>nDCG@10</th></tr></thead><tbody>${rows}</tbody></table></div>`
}
function experiments(){
 return `<div class="row"><div><h1>실험 기록 및 비교</h1><p>질문별로 두 실험을 선택해 설정과 순위 변화를 확인하세요.</p></div>
 ${btn('검색 실험실 →','go(2);change(compare.q)','primary')}</div>
 <section class="card spaced"><div class="row">${select(Object.keys(runs).map(q=>[q,title(q)]),compare.q,'compareQuestion(this.value);render()')}
 <input type="search" id="recordSearch" aria-label="기록 검색" placeholder="실험명 · ID · 메모 검색" oninput="compare.term=this.value;updateComparison()"></div>
 <div id="recordList">${recordList()}</div><p>예시 4건은 저장된 검색 순위를 사용합니다. 새 기록은 새로고침하면 사라집니다.</p></section>
 <section id="comparison" class="card spaced">${comparison()}</section>`
}
const auditDemo={mode:'ok',time:''};
function switchAudit(mode){
 auditDemo.mode=mode;
 auditDemo.time=new Date().toLocaleTimeString('ko-KR',{hour12:false});
 render()
}
function indexPanel(){
 const {mode,time}=auditDemo,offline=mode==='off',issue=mode==='issue';
 const total=book.length;
 const summary=offline?'연결 실패':issue?'불일치 3건':'정상';
 const cards=['BM25','벡터'].map((name,i)=>{
  const n=total-(issue&&i?1:0);
  return `<section class="card"><div class="row"><h2>${name} 인덱스</h2>${badge(offline?'확인 불가':issue?'확인 필요':'일치')}</div>
  <p class="indexName">rag-miracl-ko-${i?'bge-m3-title-body':'bm25'}</p>
  <h2 class="spaced">${offline?'—':n.toLocaleString()} <small>/ ${total.toLocaleString()}개 청크</small></h2>
  ${offline?'':`<progress max="${total}" value="${n}"></progress>`}
  <div class="row"><small>${i?'임베딩 모델':'한국어 분석기'}</small><b>${offline?'—':i?'BGE-M3':'Nori'}</b></div>
  <div class="row"><small>${i?'벡터 매핑':'텍스트 매핑'}</small><b>${offline?'—':i?'1,024차원 · cosine':'title, text · korean_text'}</b></div>
  <div class="row"><small>분류 매핑</small><b>${offline?'—':'topic, article_type · keyword'}</b></div></section>`
 }).join('');
 const items=[['청크 ID 누락',[],['64649#3']],['추가 청크',[],[]],['제목·본문 차이',['64649#0'],[]],['주제·유형 차이',[],['64649#2']]];
 const table=items.map(([name,a,b])=>`<tr><td>${name}</td>${[a,b].map(ids=>`<td>${issue&&ids.length?btn(ids[0]+' · 1건 →',`browse={...blank(),chunk:'${ids[0]}'};go(3)`,'active'):'0건'}</td>`).join('')}</tr>`).join('');
 return `<div class="row"><div><h1>색인 관리</h1><p>원본 청크와 두 검색 인덱스의 저장 필드를 대조합니다.</p></div>
 ${select([['ok','시안 · 정상'],['issue','시안 · 데이터 불일치'],['off','시안 · 연결 실패']],mode,'switchAudit(this.value)')}</div>
 <div class="card spaced row"><div><div class="group"><h2>Elasticsearch</h2><b class="${mode==='ok'?'up':'down'}">${summary}</b></div>
 <p>모의 점검 · 실제 서버에 연결하지 않습니다.${time?'　시안 확인 시각 '+time:''}</p></div>${btn('모의 점검 다시 실행','switchAudit(auditDemo.mode)')}</div>
 ${offline?'<div class="note spaced">로컬 서버 실행 상태와 ES_PASSWORD를 확인하세요. 연결 전에도 원본 문서를 탐색할 수 있습니다.</div>':''}
 <div class="grid pair">${cards}</div>
 <section class="card spaced"><div class="row"><h2>데이터 정합성</h2>${btn('원본 문서 탐색 →','browse=blank();go(3)')}</div>
 ${offline?'<p>연결되지 않아 점검 결과를 표시할 수 없습니다.</p>':`<p>${issue?'가상의 오류 사례입니다. 청크 ID를 누르면 원본 문단이 열립니다.':'벡터 값 자체나 외부 모델 API 연결 상태는 검사 대상에서 제외됩니다.'}</p><table class="spaced"><thead><tr><th>점검 항목</th><th>BM25</th><th>벡터</th></tr></thead><tbody>${table}</tbody></table>`}</section>
 <details class="card spaced"><summary>터미널에서 색인 점검 및 누락 문서 추가</summary>
 <p class="spaced">저장소 루트에서 첫 명령으로 확인하고 필요한 인덱스만 선택합니다. 기존 문서의 내용 차이는 별도 확인이 필요합니다. 벡터 색인은 모델 API를 사용합니다.</p>
 <pre>uv run python cli.py check
uv run python cli.py index --index bm25
uv run python cli.py index --index vector</pre></details>`
}
function shortcuts(){
 const last=records.at(-1);
 return `<div class="grid pair"><section class="card"><div class="row"><h2>최근 실험</h2>${btn('기록 비교 →',`showRecords('${last.q}')`)}</div><p>Q${last.q} · ${escapeText(last.name)} · ${last.date}</p></section>
 <section class="card"><div class="row"><h2>색인 관리</h2>${btn('점검 화면 →','go(5)')}</div><p>정상 · 데이터 불일치 · 연결 실패 시나리오</p></section></div>`
}
