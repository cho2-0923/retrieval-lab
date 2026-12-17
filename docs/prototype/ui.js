const titles=['대시보드','정답지 검수','검색 실험실','문서 탐색','실험 기록 및 비교','색인 관리'];
const colors=['#215acb','#7840c1','#b64b09','#08766a'];
const paths=[
'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
'M8 5H4v16h16V5h-4M8 3h8v4H8zM8 14l3 3 5-6',
'M9 3h6M10 3v7l-6 9q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8',
'M5 3h10l4 4v14H5zM9 11h6M9 15h5',
'M12 3L2 8l10 5 10-5zM2 12l10 5 10-5M2 16l10 5 10-5',
'M4 4h16v13H9l-5 4zM10 9a2 2 0 1 1 3 2l-1 1M12 14v1'];
paths[4]='M4 20V10h4v10zM11 20V4h4v16zM18 20v-7h3v7z';
paths[5]='M3 6a9 3 0 1 0 18 0a9 3 0 1 0-18 0v12a9 3 0 0 0 18 0V6M3 12a9 3 0 0 0 18 0';
const icon=i=>'<svg viewBox="0 0 24 24"><path d="'+paths[i]+'"/></svg>';
const state={q:'1192',page:0,done:new Set(),edits:structuredClone(data.labels),syn:{},seen:new Set()};
const $=s=>document.querySelector(s);
const escapeText=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const btn=(label,action,cls='')=>`<button class="${cls}" onclick="${action}">${label}</button>`;
const badge=s=>`<span class="tag">${s}</span>`;
const select=(items,chosen,fn)=>`<select aria-label="선택" onchange="${fn}">${items.map(([v,t])=>`<option value="${v}" ${v===chosen?'selected':''}>${escapeText(t)}</option>`).join('')}</select>`;
function go(page){
 if(page===2 && state.page!==2){
  state.reviewContext={q:state.q,id:state.id,tab:state.tab};
  if(!runs[state.q]){state.q='1192';state.id=null}
 }
 if(state.page===2 && page!==2 && state.reviewContext){
  Object.assign(state,state.reviewContext);state.reviewContext=null;
 }
 state.page=page;render();window.scrollTo(0,0)}
function dashboard(){
 const counts=['원본 문서','검색 청크','평가 질문','관련도 판정'];
 return `<div class="row"><div><h1>대시보드</h1><p>MIRACL Korean · 위키백과 한국어 검색 평가 데이터셋</p></div>${pending().length?btn(completed().length?'검수 이어가기 →':'정답지 검수 시작  →','nextReview()','primary'):btn('검색 실험실 →','go(2)','primary')}</div>
 <div class="grid stats">${counts.map((t,i)=>`<div class="card stat"><div class="row"><p>${t}</p>${icon([3,4,5,1][i])}</div><strong>${data.totals[i].toLocaleString()}</strong> <small>${i===3?'건':'개'}</small></div>`).join('')}</div>
 <div class="grid pair">${data.charts.map((chart,i)=>`<section class="card"><div class="row"><h2>${i?'문서 유형':'주제'}별 분포</h2><small>청크 수</small></div><div class="chart ${i?'violet':''}">${chart.map(([t,n])=>`<div class="bar"><span>${t}</span><div class="track"><i style="width:${100*n/chart[0][1]}%"></i></div><b>${n}</b></div>`).join('')}</div></section>`).join('')}</div>
 ${shortcuts()}${queuePanel()}`;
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
 <hr>${btn('설정 적용 · 결과 보기','applyRun()','primary')}<div class="group spaced">${btn('실험 저장','saveDialog()')}${btn('기록 비교','showRecords(state.q)')}</div><p id="pending" role="status"></p><p class="spaced">시안에서는 동의어만 바꿀 수 있습니다. 실제 검색에서 저장한 순위를 사용합니다.</p></section>
 <div><section class="card"><div class="row"><h2>근거 청크 순위</h2>${id?select(keys.map(k=>[k,k+' · '+data.docs[k].title]),id,'choose(this.value)'):''}</div>
 ${id?`<div class="flow"><div>${node(0)}${node(1)}</div><svg viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M0 24H25Q50 24 50 50H100M0 76H25Q50 76 50 50"/></svg>${node(2)}<svg viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M0 50H100"/></svg>${node(3)}</div><div class="note">${syn?'동의어 적용 시 BM25 '+(initial||'순위 밖')+' → '+(ranks[0]||'순위 밖')+' · ':''}${msg}</div>`:'<p>관련 청크가 없습니다. 정답지를 확인하세요.</p>'}</section>
 <section class="card spaced"><div class="row"><h2>검색 성능</h2>${badge(syn?'동의어 적용':'기본 설정')}</div><table class="spaced"><thead><tr><th>단계</th><th>발견</th><th>Recall@10</th><th>RR@10</th><th>nDCG@10</th></tr></thead><tbody>
 ${stages.map(([name,ids],i)=>`<tr><td style="color:${colors[i]}"><b>${name}</b></td>${metrics(ids,g).map(x=>'<td>'+(typeof x==='number'?x.toFixed(4):x)+'</td>').join('')}</tr>`).join('')}</tbody></table>
 <p class="spaced">${keys.length>10?'관련 청크가 '+keys.length+'개이므로 Recall@10 상한은 '+(10/keys.length).toFixed(4)+'입니다.':'발견 수는 상위 10개에 포함된 관련 청크 수입니다.'}</p></section></div></div>`
}
function render(){
 $('nav').innerHTML=[0,3,1,2,4,5].map(i=>(i===1||i===4?'':'<small>'+['OVERVIEW','','EVALUATION','DATA','','SYSTEM'][i]+'</small>')+btn(icon(i)+titles[i],'go('+i+')',state.page===i?'active':'')).join('');
 $('#crumb').textContent='Retrieval Lab　/　'+titles[state.page];
 $('#screen').innerHTML=[dashboard,review,lab,explorer,experiments,indexPanel][state.page]();
 const active=$('.list .active');if(active)active.parentElement.scrollTop=active.offsetTop-active.parentElement.offsetTop;
}
