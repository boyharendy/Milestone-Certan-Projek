// Acuan interaksi. Placeholder aset diisi di Pusdalops.html.

const $=s=>document.querySelector(s),app=$('#app'),main=$('main'),modal=$('dialog'),orb='__ORB__',streets='__MAP__',routes=__ROUTES__,tools=__TOOLS__,prompts=__PROMPTS__
const paths={
 logo:'M2 8Q6 3 12 8T22 8M2 13Q6 8 12 13T22 13M2 18Q6 13 12 18T22 18',
 home:'M3 10 12 3l9 7v9q0 2-2 2h-5v-7h-4v7H5q-2 0-2-2Z',
 map:'m3 5 6-2 6 2 6-2v16l-6 2-6-2-6 2ZM9 3v16m6-14v16',
 book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
 ops:'M3 13h4l3-9 4 16 3-9 2 2h3',
 gear:'M4 6h7m4 0h5M4 12h2m4 0h10M4 18h10m4 0h2M11 4h4v4h-4zM6 10h4v4H6zM14 16h4v4h-4z',
 help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM9 9a3 3 0 1 1 4.5 2.6Q12 12.3 12 14M12 17h.01',
 star:'M10 3Q11 11 19 12 11 13 10 21 9 13 1 12 9 11 10 3ZM19 2v6m-3-3h6',
 panel:'M3 4h18v16H3zM14 4v16',
 arrow:'M12 20V4m-7 7 7-7 7 7',up:'M6 18 18 6M7 6h11v11',close:'M6 6l12 12M6 18 18 6',
 add:'M12 5v14M5 12h14',check:'m4 12 5 5L20 6',file:'M5 3h9l5 5v13H5ZM14 3v6h5M9 13h6m-6 4h4',
 truck:'M2 6h12v11H8m-4 0H2V6m12 4h4l4 4v3h-1m-4 0h-3M8 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0Zm13 0a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z',
 pin:'M20 10q0 5-8 12-8-7-8-12a8 8 0 1 1 16 0ZM15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z',
 route:'M7 6a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0ZM7 6h10a3 3 0 0 1 0 6H7a3 3 0 0 0 0 6h10M22 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0Z',
 find:'M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0Zm-2 6 6 6',stop:'M6 6h12v12H6z',
 shield:'M12 2 4 5v7q0 6 8 10 8-4 8-10V5ZM8 12l3 3 5-6',
 grid:'M4 4h6v6H4ZM14 4h6v6h-6ZM4 14h6v6H4ZM14 14h6v6h-6Z',
 trace:'M5 4v12q0 3 4 3h5M5 7q0 4 4 4h5M14 8h6v6h-6zM14 16h6v6h-6z',
 gps:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 1v5m0 12v5M1 12h5m12 0h5M12 12h.01'
}
const I=(k,n=19)=>`<svg class="i" aria-hidden="true" width="${n}" height="${n}" viewBox="0 0 24 24" stroke="currentColor" stroke-width="${k=='logo'?2.3:1.75}" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="${paths[k]}"/></svg>`
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const btn=(label,fn,cls='secondary',ico='')=>`<button class="${cls}" onclick="${fn}">${ico?I(ico,17):''}${label}</button>`
const icon=(k,name,fn,cls='')=>`<button class="circle ${cls}" aria-label="${name}" title="${name}" onclick="${fn}">${I(k,k=='logo'?32:21)}</button>`
const section=(title,sub,buttons='')=>`<div class="between head"><div><h1>${title}</h1>${sub?`<p>${sub}</p>`:''}</div><div class="row wrap">${buttons}</div></div>`
const field=(name,v,id='',type='text')=>`<label>${name}<input id="${id}" type="${type}" value="${esc(v)}"></label>`
const select=(title,arr,id='',v=0,fn='')=>`<label>${title}<select id="${id}" onchange="${fn}">${arr.map((a,i)=>`<option ${i==v?'selected':''}>${a}</option>`).join('')}</select></label>`
const range=(name,min,max,step,val,id='')=>`<label><span class="between">${name}<output class="accent">${val}</output></span><input type="range" min="${min}" max="${max}" step="${step}" value="${val}" id="${id}" oninput="this.previousElementSibling.lastElementChild.value=this.value"></label>`
const check=(label,id,on=false,fn='')=>`<label class="check"><input id="${id}" type="checkbox" ${on?'checked':''} onchange="${fn}">${label}</label>`
const table=(head,rows)=>`<div class="tablewrap"><table><thead><tr>${head.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(x=>`<td>${x}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
const tag=(text,color='good')=>`<span class="tag ${color}"><i class="dot"></i>${text}</span>`
const pages=['Pusat Komando','Peta & Rute','Basis Pengetahuan','Operasional & Log'],pics=['home','map','book','ops'],cases=['file','ops','route','truck','help'],desc=['Cari kriteria lokasi dan kapasitas TES.','Lihat status gempa dan kapasitas shelter.','Tinjau rute dengan blokade jalan.','Ajukan penugasan untuk 150 pengungsi.','Lihat respons di luar topik kebencanaan.']
let offline=false,page=0,sub=0,historyUI=[],inspect=false,cite=0,busy=false,job,draft='',conf=true,steps=8,tau=.5,toastJob
function toast(s){clearTimeout(toastJob);$('#toast').textContent=s;toastJob=setTimeout(()=>$('#toast').textContent='',3200)}
function dialog(title,content){modal.innerHTML=`<div class="between bar"><h2>${title}</h2>${icon('close','Tutup','modal.close()')}</div><div style="margin-top:18px">${content}</div>`;if(!modal.open)modal.showModal()}
modal.onclick=e=>{if(e.target===modal&&e.clientX<modal.getBoundingClientRect().left)modal.close()}
function settings(){dialog('Kendali agen',`<div class="stack">${check('Minta persetujuan sebelum mencatat penugasan','confirm',conf)}${range('Batas langkah penalaran',2,10,1,steps,'steps')+range('Ambang kemiripan domain',.35,.65,.05,tau,'tau')}<p class="tiny">Pengaturan ini hanya berlaku selama pratinjau. Seluruh transaksi memakai data simulasi.</p>${btn('Simpan pengaturan','saveSettings()','primary')}</div>`)}
function saveSettings(){conf=$('#confirm').checked;steps=$('#steps').value;tau=$('#tau').value;modal.close();toast('Pengaturan simulasi disimpan')}
function help(){dialog('Panduan prototipe',`<div class="stack"><p>Desain Milestone 5 · Kelompok 18. Semua respons, performa, dan transaksi di sini adalah simulasi lokal. Jangan gunakan untuk keputusan darurat.</p>${pages.map((n,i)=>btn(n,`modal.close();go(${i})`,'secondary',pics[i])).join('')}${btn('Lihat contoh koneksi gagal','modal.close();offlineDemo()','secondary','ops')+btn('Coba percakapan & sitasi','modal.close();quick(0)','primary','star')}</div>`)}
function go(p,t=0){page=p;sub=t;render();window.scrollTo(0,0)}
function tabs(list){return `<div class="tabs">${list.map((x,i)=>btn(x,`go(${page},${i})`,sub==i?'on':'')).join('')}</div>`}
function render(){
 app.className=page===0&&!historyUI.length?'idle':''
 $('nav').innerHTML=icon('logo','BPBD Banda Aceh','go(0)','logo')+pages.map((x,i)=>icon(pics[i],x,`go(${i})`,i===page?'on':'')).join('')+'<div class="grow"></div>'+icon('help','Panduan','help()')+icon('gear','Kendali agen','settings()')+'<div class="circle avatar" title="Operator">OP</div>'
 $('header').innerHTML=`<div class="row"><span class="brand">BPBD Banda Aceh</span><span class="sep">/</span><span class="crumb muted">${pages[page]}</span></div><div class="row"><span class="connection">${offline?tag('MCP terputus','warn'):tag('MCP terhubung')}</span><span class="pill">${I('shield',15)} Mode simulasi</span></div>`
 main.innerHTML=[command,routePage,knowledge,operations][page]()
 if($('.history'))$('.history').scrollTop=$('.history').scrollHeight
}
function composer(){
 const last=historyUI.at(-1),pending=last?.state==='pending'
 return `<div class="composer"><div class="strip"><span class="row" aria-live="polite">${I('star',17)} ${busy?'Menulis jawaban…':pending?'Menunggu persetujuan':last?.state==='stop'?'Dihentikan operator':last?.kind===0?'Sumber terverifikasi':'Asisten Pusdalops'}</span>${btn(inspect&&last?'Tutup inspektor':'Inspektor AI','toggleInspector()','','panel')}</div>
 <div class="ink"><textarea id="question" aria-label="Pesan untuk asisten" placeholder="${last?'Tulis pertanyaan lanjutan…':'Tanyakan seputar evakuasi tsunami di Banda Aceh…'}" oninput="draft=this.value" onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();send()}" ${busy||pending?'disabled':''}>${esc(draft)}</textarea>
 <div class="actions">${btn('Skenario','scenarios()','','grid')+btn('Kendali agen','settings()','','gear')}<div class="grow"></div>${busy?btn('Hentikan','stopStream()','send stop','stop'):icon('arrow','Kirim pesan','send()','send')}</div></div></div>`}
function scenarios(){dialog('Semua skenario',prompts.map(([name],i)=>btn(`<div>${name}<small>${desc[i]}</small></div>`,`quick(${i})`,'scenario',cases[i])).join(''))}
function quick(i){modal.close();offline=false;if(busy||historyUI.at(-1)?.state==='pending')return toast('Selesaikan respons sebelumnya terlebih dahulu.');draft=prompts[i][1];go(0);$('#question').focus()}
function toggleInspector(){if(!historyUI.length)return dialog('Inspektor AI',inspectorBody());inspect=!inspect;render();if(inspect&&innerWidth<901)$('.inspector').scrollIntoView({behavior:'smooth'})}
function offlineDemo(){if(busy||historyUI.at(-1)?.state==='pending')return toast('Selesaikan respons sebelumnya dahulu.');offline=true;page=0;inspect=true;draft=prompts[0][1];render()}
function reconnect(){offline=false;render();toast('Koneksi simulasi dipulihkan. Pertanyaan siap dikirim.')}
function command(){
 if(offline)return section('Percakapan','',btn('Sesi baru','clearChat()','secondary','add'))+`<div class="chatgrid"><div class="thread"><div class="msg">${esc(draft)}</div><div class="pending stack"><h2 class="warn">${I('ops',24)} Layanan agen tidak terhubung</h2><p>Jawaban belum tersedia. Pertanyaan Anda tetap tersimpan. Coba sambungkan kembali atau telusuri dokumen lokal.</p><div class="row wrap">${btn('Sambungkan kembali','reconnect()','primary')+btn('Buka dokumen','go(2)','secondary','book')}</div></div></div><aside class="panel inspector"><h2>Inspektor AI</h2>${inspectorBody()}</aside></div>`

 if(!historyUI.length)return `<div class="welcome"><img class="orb" src="${orb}" alt=""><h1><span>Halo, Operator.</span>Apa yang bisa saya bantu?</h1><p>Telusuri pedoman, cek rute evakuasi, atau atur penugasan armada di Banda Aceh.</p></div>${composer()}<div class="quick">${[0,2,3].map(i=>btn(`<b>${I(cases[i],20)}${prompts[i][0]}</b><span>${desc[i]}</span>`,`quick(${i})`,'')).join('')}</div>`
 return section('Percakapan','',btn('Sesi baru','clearChat()','secondary','add'))+`<div class="${inspect?'chatgrid':'thread'}"><div class="thread"><div class="history">${historyUI.map(m=>`<div class="msg">${esc(m.q)}</div><div class="reply"><div class="row"><img src="${orb}" class="mini" alt=""><b>Asisten Pusdalops</b></div>${m.state=='busy'?`<p>${esc(m.partial)} ▍</p>`:m.state=='stop'?`<p>${esc(m.partial)} · Dihentikan operator</p>`:m.state==='pending'?proposal():m.a}</div>`).join('')}</div>${composer()}</div>${inspect?`<aside class="panel inspector"><div class="between"><h2>Inspektor AI</h2>${icon('close','Tutup inspektor','toggleInspector()')}</div>${inspectorBody()}</aside>`:''}</div>`}
function clearChat(){offline=false;clearInterval(job);historyUI=[];busy=false;draft='';inspect=false;cite=0;render()}
const refs=[
 ['Kriteria pemilihan lokasi TES',34,19,'3.1.1','Di dalam waktu yang diperlukan untuk evakuasi (ETE), kapasitas infrastruktur evakuasi, berbagai bahaya yang mungkin timbul akibat hantaman gelombang tsunami, dan faktor keamanan serta keselamatan penduduk harus menjadi pertimbangan utama untuk menentukan lokasi TES.','Pedoman Perencanaan Tempat Evakuasi Sementara Tsunami','Pedoman Teknis',.92],
 ['Kriteria kapasitas TES',37,22,'3.1.2','Kapasitas TES adalah besaran luas bangunan TES, yang luasnya tergantung pada rencana jumlah orang yang akan ditampung untuk evakuasi di dalam TES.','Pedoman Perencanaan Tempat Evakuasi Sementara Tsunami','Pedoman Teknis',.86],
 ['Peran Pusdalops PB',10,3,'D.5','Pusdalops PB adalah unsur pelaksana di BNPB/ BPBD yang bertugas menyelenggarakan sistem informasi dan komunikasi penanggulangan bencana.','Perka BNPB No. 15 Tahun 2012','Regulasi Hukum',.9],
 ['Pengertian risiko bencana',8,3,'5','Risiko bencana adalah potensi kerugian yang ditimbulkan akibat bencana pada suatu kawasan dan kurun waktu tertentu yang dapat berupa kematian, luka, sakit, jiwa terancam, hilangnya rasa aman, mengungsi, kerusakan atau kehilangan harta, dan gangguan kegiatan masyarakat.','Perka BNPB No. 2 Tahun 2012','Regulasi Hukum',.87]]
function showRef(i){cite=i;inspect=true;render();if(innerWidth<901)$('.inspector').scrollIntoView({behavior:'smooth'})}
function inspectorBody(){
 const m=offline?null:historyUI.at(-1),doc=m?.kind===0&&m.state==='done',r=refs[cite],used=m?[[0],[8,1,2,5],[4],[2,6],[],[0]][m.kind]:[]
 return `<details ${doc?'open':''}><summary>${I('book')} Referensi dokumen ${doc?'· 2':''}</summary>${doc?`<div class="line">${[0,1].map(i=>btn(`[${i+1}] PDF hlm. ${refs[i][1]}`,`showRef(${i})`,'chip '+(i==cite?'active':''))).join('')}</div><div class="snippet"><b>${r[5]}</b><p>“${r[4]}”</p><div class="line"><small style="margin:0">`.concat(r[3], ' · Hlm. cetak ',r[2],'</small><small class="good">',r[7].toFixed(2),'</small></div></div>'): '<p class="tiny line">Belum ada kutipan untuk ditampilkan.</p>'}</details>
 <details ${m?'open':''}><summary>${I('trace')} Jejak ReAct</summary>${!m?'<p class="line muted">Belum ada aktivitas agen.</p>':`<div class="line"><span class="num">1</span>${['Telusuri pedoman TES','Periksa data operasional','Periksa jaringan jalan','Periksa armada siap tugas','Periksa topik','Cari dokumen rujukan'][m.kind]}<small>184 ms</small></div><div class="line"><span class="num">2</span>${m.state==='stop'?'Proses dihentikan':m.state==='pending'?'Tunggu persetujuan':doc?'Cocokkan 2 kutipan':m.state==='busy'?'Susun jawaban':m.kind===4?'Tolak kueri':'Tampilkan hasil'}<small>${m.state==='pending'?'Tertunda':'38 ms'}</small></div><details><summary class="tiny">Detail pemanggilan alat</summary>${m.kind===0?`<div class="snippet"><b>Pencarian Dokumen &amp; SOP</b><p>Masukan · Kriteria lokasi dan kapasitas TES</p><p>Observasi · Dua bagian relevan, 3.1.1 dan 3.1.2.</p><p>Latensi · 184 ms</p></div>`:''}<p class="tiny line" style="overflow-wrap:anywhere">${esc(m.q)}</p><p class="tiny line">${used.map(i=>tools[i]).join(' · ')||'Tanpa alat'}</p></details>`}</details>
 <details ${!doc?'open':''}><summary>${I('ops')} Status alat MCP · 9</summary>${tools.map((t,i)=>`<div class="between line"><span>${t}</span>${offline?tag('Offline','warn'):!used.includes(i)?tag('Siaga','muted'):i==6&&m.state==='pending'?tag('Menunggu','warn'):m.state==='stop'||(i===6&&m.rejected)?tag('Batal','warn'):busy?tag('Aktif','accent'):tag('Selesai')}</div>`).join('')}</details>`}

function proposal(){return `<p>Saya menemukan satu unit yang siap bertugas. Periksa rincian sebelum menyetujui penugasan.</p><div class="pending" style="margin-top:14px"><h3 class="warn">${I('shield')} Persetujuan operator</h3>${[['Asal','Pasar Peunayong'],['Tujuan','Museum Tsunami Aceh'],['Armada','TRK-01 · Hino 500 A'],['Pengungsi','150 jiwa']].map(([a,b])=>`<div class="between"><small>${a}</small><b>${b}</b></div>`).join('')}<div class="row wrap">${btn('Setujui penugasan','decide(true)','primary','check')+btn('Tolak','decide(false)','danger','close')}</div></div>`}
function decide(yes){const m=historyUI.at(-1);if(m?.state!='pending')return;m.state='done';m.rejected=!yes;m.a=yes?'<p>Penugasan simulasi TRK-01 disetujui dan masuk ke log.</p>':'<p>Operator menolak usulan. Tidak ada penugasan yang dicatat.</p>';if(yes)log('Penugasan','TRK-01 · Peunayong → Museum Tsunami · 150 jiwa');render()}
function send(){
 const q=draft.trim();if(busy||historyUI.at(-1)?.state==='pending')return;if(!q)return toast('Tulis pertanyaan atau pilih skenario.')
 if(/pusdalops|risiko bencana/i.test(q)){let idx=/pusdalops/i.test(q)?2:3;historyUI.push({q,kind:5,state:'done',a:'<p>'+refs[idx][4]+'</p><div class="line">'+btn(refs[idx][5]+' · PDF hlm. '+refs[idx][1],'go(2);findTopic('+(idx-1)+')','chip','file')+'</div>'});draft='';inspect=true;render();return}
 let kind=prompts.findIndex(x=>x[1]===q)
 const follow=/ringkas|tadi|lanjut|sebelumnya/i.test(q)&&historyUI.at(-1)?.kind===0
 if(kind<0)kind=follow||/\btes\b|kriteria|pedoman/i.test(q)?0:/tugaskan|penugasan/i.test(q)?3:/rute|blokade/i.test(q)?2:/gempa|shelter|bmkg|armada/i.test(q)?1:4
 const answers=[
 `<p>${follow?'Berikut dua poin dari jawaban sebelumnya.':'Pedoman perencanaan Tempat Evakuasi Sementara (TES) membedakan dua kriteria utama.'}</p><p><b>1. Lokasi.</b> Pertimbangkan waktu evakuasi, kapasitas infrastruktur, potensi bahaya gelombang, dan keselamatan penduduk. ${btn('[1]','showRef(0)','source')}</p><p><b>2. Kapasitas.</b> Luas bangunan ditentukan berdasarkan jumlah orang yang direncanakan untuk ditampung. ${btn('[2]','showRef(1)','source')}</p><div class="line">${tag(follow?'Sumber giliran sebelumnya':'2 kutipan terverifikasi')+btn('Lihat sumber','showRef(0)','textbtn','book')}</div>`,
 `<p>Dalam simulasi, 6 shelter terbuka dengan sisa kapasitas 25.120 jiwa. Enam dari delapan armada siap bertugas. Data gempa langsung tidak tersedia di prototipe.</p><div class="line">${btn('Cek kesiapan','go(3,4)','chip')+btn('Optimasi armada','go(1,2)','chip')}</div>`,
 `<p>Contoh jalur Ulee Lheue menuju TES Lambung tersedia di peta. Periksa blokade melalui tab GPS. Simulasi ini tidak menilai keamanan rute.</p><div class="line">${btn('Buka peta','go(1,1)','chip','map')}</div>`,
 '<p>Contoh penugasan TRK-01 dicatat di log simulasi.</p>',
 '<p>Pertanyaan ini di luar cakupan contoh. Pilih salah satu skenario tentang pedoman TES, rute, atau armada.</p>']
 const m={q,kind,a:answers[kind],state:'busy',partial:''};historyUI.push(m);busy=true;draft='';inspect=true;cite=0;render()
 const reply=kind===3?'Memeriksa ketersediaan armada dan kapasitas shelter tujuan…':m.a.split('<div')[0].replaceAll(/<[^>]*>/g,' ').replace(/\s+/g,' ').trim()
 let n=0;job=setInterval(()=>{n+=3;m.partial=reply.slice(0,n);if(n>=reply.length){clearInterval(job);busy=false;m.state=kind===3&&conf?'pending':'done';if(kind===3&&!conf)log('Penugasan','TRK-01 · Peunayong → Museum Tsunami · 150 jiwa');if(!page)render()}else if(!page){$('.history .reply:last-child p').textContent=m.partial+' ▍';$('.history').scrollTop=$('.history').scrollHeight}},48)
}
function stopStream(){clearInterval(job);historyUI.at(-1).state='stop';busy=false;render()}
const origin=['Pelabuhan Ulee Lheue','Pasar Peunayong','Gampong Pande','Lampulo','Jalan Cut Mutia'],shelter=['TES Lambung','Museum Tsunami Aceh','TES Alue Deah','TES Deah Glumpang','Gedung TDMRC','Dataran Tinggi Mata Ie']
let routeIndex=0,zoom=1,factor=1.2,block=false,gaCount=5,gaCap=600
function mapView(mode=0){
 const colors=['#29dfff','#ffca70','#bb9cff']
 const label=(x,y,t,c='')=>`<text class="${c}" x="${x}" y="${y}">${t}</text>`
 const pins=routes.map(({d,start:[x,y],end:[u,v]},i)=>{
 const on=mode===2||mode<2&&routeIndex===i,col=colors[mode===2?i:0]
 return `${on?`<path d="${d}" stroke="#03111d" fill="none" stroke-width="13"/><path d="${d}" stroke="${col}" fill="none" stroke-linejoin="round" stroke-width="7"/>`:''}
 <circle cx="${x}" cy="${y}" r="18" fill="#43cafc25"/><circle cx="${x}" cy="${y}" r="8" fill="#28c7ff" stroke="#f0feff" stroke-width="3"/>
 <circle cx="${u}" cy="${v}" r="16" fill="#0f514c" stroke="#6efbd5" stroke-width="2"/><path d="M${u-8} ${v}l8-7 8 7v7h-16z" fill="#8ffae2"/>${label(x-55,y-25,['Ulee Lheue','Peunayong','Gampong Pande'][i])}${label(u-60,v+40,['TES Lambung','Museum Tsunami','TES Alue Deah'][i])}`}).join('')
 return `<div class="map"><svg class="atlas" viewBox="0 0 1000 600" role="img" aria-label="Jaringan jalan Banda Aceh untuk simulasi"><image href="${streets}" width="1000" height="600"/>${label(80,140,'SELAT MALAKA','area')+label(420,375,'BANDA ACEH','area')+label(790,200,'LAMPULO','area')+pins}
 ${block||mode===1&&testBlock?'<circle cx="192" cy="397" r="48" stroke="#ff846b" stroke-width="3" stroke-dasharray="6 4" fill="#fa644433"/><path d="M184 389l16 16m0-16-16 16" stroke="#ff9178" stroke-width="5"/>':''}</svg>
 <div class="legend">${tag('Asal','accent')+tag('Shelter')+(mode===2?tag('Koridor','warn'):'')}</div><div class="zoom">${btn('+','resizeMap(.2)','')+btn('−','resizeMap(-.2)','')}</div><a class="attribution" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a></div>`}
function resizeMap(v){zoom=Math.min(2.4,Math.max(1,zoom+v));$('.atlas').style.transform='scale('+zoom+')'}
let testBlock=false,gaPop=50,gaGen=50,gaMut=.1
function routePage(){
 zoom=1
 const gps=sub===1,ga=sub===2,km=routes[routeIndex].km,amt=Math.min(2000,gaCount*gaCap)
 let form=ga?`${check('Sinkronkan data operasional','sync',true)}${btn('Muat 6 armada siap tugas',`document.getElementById('fleet').value=6;document.getElementById('fleet').dispatchEvent(new Event('input'))`,'secondary','truck')}
 ${range('Jumlah armada',1,15,1,gaCount,'fleet')+range('Kapasitas per unit (jiwa)',200,1000,50,gaCap,'cap')+range('Ukuran populasi',20,100,10,gaPop,'pop')+range('Jumlah generasi',20,150,10,gaGen,'gen')+range('Laju mutasi',.05,.3,.05,gaMut,'mut')}`:
 `${field(gps?'Alamat atau koordinat':'Titik asal',origin[routeIndex],'location')}<div class="row wrap">${['Ulee Lheue','Peunayong','Gampong Pande'].map((x,i)=>btn(x,`routeIndex=${i};render()`,'chip '+(routeIndex===i?'active':''))).join('')}</div>
 ${btn('Gunakan lokasi saat ini','gpsDemo()','secondary','gps')}
 ${gps?`<div class="two">${field('Latitude',[5.56080,5.5582,5.5723][routeIndex],'lat')+field('Longitude',[95.28650,95.3212,95.314][routeIndex],'lon')}</div>${select('Shelter tujuan',['Otomatis terdekat',...shelter],'target')}`:''}
 ${range('Faktor kepadatan arus',1,2.5,.1,factor,'factor')}
 ${gps?check('Tambah blokade uji sementara','testBlock',testBlock,`document.getElementById('testFields').hidden=!this.checked`)+`<div id="testFields" ${testBlock?'':'hidden'}><div class="two">${field('Lat blokade',5.5542,'blat')+field('Lon blokade',95.286,'blon')}</div>${range('Radius (m)',100,600,50,300,'rad')}</div>`:''}`
 const detail=ga?`<div class="between"><h3>Konvergensi GA</h3><small>${gaGen} generasi</small></div><svg viewBox="0 0 530 82" style="display:block;width:100%;margin-top:12px"><path d="M0 10h530M0 40h530M0 70h530" stroke="#283647"/><path d="M0 8 21 15 39 16 61 34 92 36 123 49 172 50 214 57 263 58 299 65 381 65 410 70H530" stroke="#46d9ff" stroke-width="3" fill="none"/></svg>`:gps?table(['Shelter','Jarak jalan','Berkendara','Jalan kaki'],[[shelter[routeIndex],km+' km',Math.ceil(km*3*factor)+' mnt',Math.ceil(km*15)+' mnt']]):table(['Algoritma','Total biaya','Simpul diekspansi','Waktu'],[['UCS',Math.round(km*1000*factor),386,'8,42 ms'],['<b class="accent">A*</b>',Math.round(km*1000*factor),119,'2,61 ms']])
 return section('Peta & Rute','Bandingkan jalur evakuasi dan periksa alokasi armada di Banda Aceh.')+tabs(['UCS vs A*','Alamat & GPS','Optimasi armada'])+`<div class="grid"><div class="panel stack"><div class="between"><h2>${ga?'Parameter genetik':'Parameter rute'}</h2>${I(ga?'gear':'route',22)}</div>${form}${btn(ga?'Optimalkan alokasi':gps?'Petakan rute':'Bandingkan rute','runRoute()','primary',ga?'truck':'route')}<p class="tiny">Pratinjau dengan data contoh. Hasil tidak digunakan untuk navigasi darurat.</p></div>
 <div class="stack">${mapView(sub)}<div class="panel"><div class="between bar"><h3>${ga?'Contoh alokasi · '+amt.toLocaleString('id-ID')+' jiwa':origin[routeIndex]+' → '+shelter[routeIndex]}</h3><span class="accent">${ga?gaCount+' unit':km.toFixed(2).replace('.',',')+' km'}</span></div>${ga?table(['Unit','Zona','Tujuan','Jiwa','Waktu'],origin.slice(0,Math.min(gaCount,3)).map((x,i)=>['TRK-0'+(i+1),x,shelter[i],Math.min(gaCap,[450,500,300][i]),[7,8,12][i]+' mnt']))+'<p class="tiny">Cuplikan tiga koridor · data ilustratif</p>':''}${detail}</div></div></div>`
}
function gpsDemo(){routeIndex=0;render();toast('GPS simulasi · Pelabuhan Ulee Lheue. Lokasi perangkat tidak diakses.')}
function runRoute(){
 if(sub===2){gaCount=+$('#fleet').value;gaCap=+$('#cap').value;gaPop=$('#pop').value;gaGen=$('#gen').value;gaMut=$('#mut').value}
 else{factor=+$('#factor').value;const i=origin.slice(0,3).findIndex(x=>x.toLowerCase().includes($('#location').value.trim().toLowerCase()));if(i<0)return toast('Pilih satu dari tiga contoh lokasi.');routeIndex=i;testBlock=!!$('#testBlock')?.checked}
 render();toast('Pratinjau diperbarui dengan contoh koridor tetap.')
}

let query='Apa kriteria lokasi dan kapasitas TES?',selected=0,category=0,topk=4,alpha=.7,threshold=.5
const topics=['Kriteria TES','Peran Pusdalops PB','Risiko bencana','Uji luar domain']
function findTopic(i){query=['Apa kriteria lokasi dan kapasitas TES?','Apa peran Pusdalops PB?','Apa itu risiko bencana?','Berapa harga emas hari ini?'][i];selected=0;category=0;topk=4;render()}
function searchDocs(){query=$('#search').value.trim();if(!query)return toast('Masukkan pertanyaan terlebih dahulu.');category=$('#category').selectedIndex;topk=+$('#k').value;threshold=$('#threshold').value;alpha=$('#alpha').value;selected=0;render()}
function knowledge(){
 const cats=['Semua kategori','Regulasi Hukum','SOP Operasional','Pedoman Teknis','Rencana Kerja','Kajian Akademik','Dokumen Umum']
 const ids=/pusdalops/i.test(query)?[2]:/risiko|resiko/i.test(query)?[3]:/tes|lokasi|kapasitas|tsunami/i.test(query)?[0,1]:[]
 const list=ids.map(i=>refs[i]).filter(r=>!category||r[6]===cats[category]).slice(0,topk),r=list[selected]
 return section('Basis Pengetahuan','Cari sumber di dokumen kebencanaan dan periksa kutipan aslinya.')+`<div class="stack"><div class="search">${I('find',21)}<input id="search" aria-label="Kueri dokumen" value="${esc(query)}" onkeydown="if(event.key==='Enter')searchDocs()">${btn('Telusuri','searchDocs()','primary')}</div>
 <div class="row wrap">${topics.map((x,i)=>btn(x,`findTopic(${i})`,'chip '+([0,2,3,undefined][i]===ids[0]?'active':''))).join('')}</div>
 <div class="panel filters" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(190px,100%),1fr));gap:24px">${select('Kategori dokumen',cats,'category',category)+range('Ambang luar domain',.35,.65,.05,threshold,'threshold')+range('Bobot semantik',0,1,.05,alpha,'alpha')+range('Jumlah hasil',1,8,1,topk,'k')}</div>
 ${r?`<div class="results"><div class="stack"><div class="between"><h3>${list.length} hasil ditemukan</h3><small>Skor kemiripan</small></div>${list.map((d,i)=>btn(`<div class="between"><span class="tag accent">${I('file',16)} ${d[6]} · PDF hlm. ${d[1]}</span><b class="good">${d[7].toFixed(2)}</b></div><h3>${d[0]}</h3><p>${d[4].slice(0,109).replace(/\s+\S*$/,'')}…</p>`,`selected=${i};render()`,'result '+(i===selected?'selected':''))).join('')}</div>
 <div class="panel paper"><div class="between bar"><b class="row">${I('book')} Kutipan sumber</b>${tag('Terverifikasi')}</div><h2>${r[5]}</h2><p>Bagian ${r[3]} · PDF hlm. ${r[1]} · Cetak hlm. ${r[2]}</p><div class="quote">“${r[4].replace(/(kapasitas infrastruktur evakuasi|luas bangunan TES|sistem informasi dan komunikasi|potensi kerugian)/,'<mark>$1</mark>')}”</div>${btn('Buka di percakapan','askDoc()','secondary','up')}</div></div>`:
 `<div class="panel stack" style="align-items:center;text-align:center;padding:50px 20px"><span class="warn">${I('shield',40)}</span><h2 style="margin:0">${ids.length?'Tidak ada hasil untuk filter ini':'Pertanyaan di luar cakupan'}</h2><p>${ids.length?'Coba pilih semua kategori.':'Tidak ada kutipan yang sesuai di korpus contoh. Asisten tidak membuat jawaban tanpa rujukan.'}</p>${btn('Coba kriteria TES','findTopic(0)','primary','book')}</div>`}</div>`}
function askDoc(){offline=false;draft=query;go(0);$('#question')?.focus()}
let logs=[['09.42','Penugasan','TRK-07 · Lampulo → TES Alue Deah'],['09.31','Lapangan','TRK-08 · Dalam perawatan'],['09.18','Sinkronisasi','Data shelter dan armada dimuat']],blockName='Simpang Ulee Lheue',ready=6,openSites=6,unitState=Array.from({length:8},(_,i)=>i<6?0:i===6?1:2),siteState=[0,0,0,0,0,0]
const units=unitState.map((_,i)=>'TRK-0'+(i+1)),statusUnits=['Siap tugas','Bertugas','Perawatan'],statusSites=['Tersedia','Penuh','Ditutup']
function log(type,txt){logs.unshift([new Date().toLocaleTimeString('id-ID',{hour:'2-digit',minute:'2-digit'}),type,esc(txt)])}
function operations(){
 const capacity=[750,2900,820,850,1000,18800].reduce((total,v,i)=>total+(siteState[i]?0:v),0);const stats=[['Shelter terbuka',openSites,'/ 6','home'],['Sisa kapasitas',capacity.toLocaleString('id-ID'),'jiwa','shield'],['Armada siap',ready,'/ 8','truck'],['Blokade aktif',+block,'ruas','route']]
 const logsTable=table(['Waktu','Aktivitas','Rincian'],logs)
 let left=''
 if(sub===0)left=`${field('Nama lokasi',blockName,'bname')}<div class="two">${field('Latitude','5.55420','blat')+field('Longitude','95.28600','blon')}</div>${range('Radius (meter)',50,1500,50,300,'brad')+field('Keterangan lapangan','Jalan terputus','note')+btn(block?'Buka kembali ruas jalan':'Aktifkan blokade','toggleBlock()',block?'secondary':'primary','route')}`
 if(sub===1)left=`${select('Titik bahaya',origin,'from',1)+select('Shelter tujuan',shelter,'dest',1)+select('Armada siap',units.filter((u,i)=>!unitState[i]),'truck')+field('Jumlah pengungsi (jiwa)',120,'amount','number')+field('Catatan operasi','','note')+btn('Tinjau penugasan','manualDispatch()','primary','truck')}`
 if(sub===2)left=`${select('Zona bahaya',origin,'from')+field('Estimasi pengungsi',450,'estimate','number')+select('Shelter',shelter,'dest',0,'syncFields()')+select('Status shelter',statusSites,'siteStatus',siteState[0])}<div class="two">${select('Armada',units,'truck',0,'syncFields()')+select('Status',statusUnits,'unitStatus',unitState[0])}</div>${btn('Perbarui data lapangan','updateField()','primary','check')}<details><summary>Reset simulasi</summary><div class="stack" style="margin-top:15px">${check('Kembalikan semua data contoh ke awal','reset')+btn('Reset data','resetDemo()','danger')}</div></details>`
 const header=section('Operasional & Log','Pantau sumber daya dan catat perubahan kondisi lapangan.',btn('Segarkan','render();toast(\'Data simulasi dimuat ulang\')','secondary','ops'))+`<div class="stats">${stats.map(([name,n,u,k])=>`<div class="panel"><div class="between"><small>${name}</small><span class="accent">${I(k,19)}</span></div><b>${n} <small>${u}</small></b></div>`).join('')}</div>`+tabs(['Blokade jalan','Penugasan','Lapangan','Log aktivitas','Shelter & armada'])
 if(sub===3)return header+`<div class="panel"><h2>Log aktivitas</h2>${logsTable}</div>`
 if(sub===4)return header+`<div class="stack"><div class="panel between wrap"><div class="row">${I('ops')}<b>Monitor gempa BMKG</b></div>${tag('Data langsung tidak tersedia','warn')}</div><div class="results"><div class="panel"><h2>Kapasitas shelter</h2>${shelter.map((n,i)=>`<div style="margin:18px 0"><div class="between"><b>${n}</b><small>${siteState[i]?statusSites[siteState[i]]:[750,2900,820,850,1000,18800][i].toLocaleString('id-ID')+' tersisa'}</small></div><div class="statbar"><i style="width:${[25,17,18,15,17,6][i]}%"></i></div></div>`).join('')}<small>Batang menunjukkan persentase terisi pada data awal.</small></div><div class="panel"><h2>Kesiapan armada</h2>${table(['Unit','Kapasitas','Status'],units.map((x,i)=>[x,i===7?400:600,tag(statusUnits[unitState[i]],['good','accent','warn'][unitState[i]])]))}</div></div></div>`
 return header+`<div class="grid"><div class="panel stack"><div class="between"><h2>${['Kelola blokade','Penugasan manual','Kondisi lapangan'][sub]}</h2>${I(['route','truck','gear'][sub])}</div>${left}<small>Perubahan hanya tersimpan di sesi simulasi ini.</small></div><div class="stack">${mapView(3)}${block?`<div class="panel between wrap"><b>${esc(blockName)}</b>${tag('Blokade aktif','warn')}</div>`:''}<div class="panel"><div class="between"><h3>Aktivitas terbaru</h3>${btn('Lihat semua','go(3,3)','textbtn','up')}</div>${table(['Waktu','Aktivitas','Rincian'],logs.slice(0,2))}</div></div></div>`
}
function toggleBlock(){if(!$('#bname').value.trim())return toast('Isi nama lokasi.');blockName=$('#bname').value;block=!block;log('Blokade',blockName+(block?' · Diaktifkan':' · Dibuka'));render();toast('Status jalan simulasi diperbarui')}
function manualDispatch(){const n=+$('#amount').value;if(n<=0||!Number.isInteger(n)||!$('#truck').value||n>600)return toast('Pilih armada dan isi 1–600 jiwa.');dialog('Konfirmasi penugasan',`<div class="stack"><h3>${$('#from').value} → ${$('#dest').value}</h3><p>${$('#truck').value} · ${n} jiwa · Simulasi lokal</p><div class="row">${btn('Setujui','approveManual()','primary')+btn('Batal','modal.close()')}</div></div>`)}
function approveManual(){log('Penugasan',$('#truck').value+' · '+$('#from').value+' → '+$('#dest').value+' · '+$('#amount').value+' jiwa');modal.close();go(3,3)}
function syncFields(){$('#siteStatus').selectedIndex=siteState[$('#dest').selectedIndex];$('#unitStatus').selectedIndex=unitState[$('#truck').selectedIndex]}
function updateField(){siteState[$('#dest').selectedIndex]=$('#siteStatus').selectedIndex;unitState[$('#truck').selectedIndex]=$('#unitStatus').selectedIndex;ready=unitState.filter(x=>!x).length;openSites=siteState.filter(x=>!x).length;log('Lapangan',$('#from').value+' · '+$('#estimate').value+' jiwa · '+$('#truck').value+' · '+$('#unitStatus').value);render();toast('Status simulasi diperbarui')}
function resetDemo(){if(!$('#reset').checked)return toast('Centang konfirmasi untuk mereset simulasi.');location.reload()}
render()
