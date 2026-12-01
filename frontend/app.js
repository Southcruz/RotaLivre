const el = id => document.getElementById(id);
let session;
try { session = JSON.parse(sessionStorage.getItem('session')); } catch { session = null; }
let mine = {};
let working = false;
let liveMap, previewMap, liveRouteLayer, previewRouteLayer;

let activeView = 'overview';
let editing = null;
const driver = () => session?.role === 'transportador';

function clearSession() {
  el('region').value='';el('localFilter').value='';el('selector').replaceChildren();
  el('geoInfo').textContent=geoText;
  if(typeof resetChat==="function")resetChat();
  resetCorridor();lastCity="";el("corridor").reset();
  currentFeed=null;feedSequence++;
  session = null; sessionStorage.removeItem('session');
  el('access').hidden = false; el('panel').hidden = true; el('exit').hidden = true;
  for (const id of ['feed','offers','map','vehicles','selector']) el(id).replaceChildren();
  el('editor').hidden = true; el('route').reset(); el('vehicleForm')?.reset();
  if (liveMap) { liveMap.remove(); liveMap = null; }
  if (previewMap) { previewMap.remove(); previewMap = null; }
}

async function api(path, body, method) {
  const headers = {};
  if(session) headers['X-Operation-Mode']=session.role;
  if (session) headers.Authorization = 'Bearer ' + session.token;
  if (body) headers['Content-Type'] = 'application/json';
  let response;
  try { response = await fetch(window.API_URL + path, {headers,method:method || (body?'POST':'GET'),...(body?{body:JSON.stringify(body)}:{})}); }
  catch { throw Error('Não foi possível alcançar a API. Confira o terminal do servidor.'); }
  const data = await response.json().catch(() => ({}));
  if (response.status === 401 && session) clearSession();
  if (!response.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map(x=>x.msg).join(' · ') : data.detail;
    throw Error(detail || 'Não foi possível concluir a operação.');
  }
  return data;
}

async function run(task) {
  if (working) return;
  working = true; el('mode').disabled=true; el('notice').textContent = 'Carregando…';
  try { el('notice').textContent = await task() || ''; }
  catch (error) { el('notice').textContent = error.message; }
  finally { working = false; el('mode').disabled=false; }
}

function card(parent,title,detail,photo) {
  const item=document.createElement('article');
  if(photo){const image=document.createElement('img');image.src=photo;image.alt=title;image.loading='lazy';image.className='freight-photo';item.append(image);}
  const heading=document.createElement('h3');heading.textContent=title;
  const p=document.createElement('p');p.textContent=detail;item.append(heading,p);el(parent).append(item);return item;
}
function action(parent,label,task){const button=document.createElement('button');button.type='button';button.className='btn btn-primary';button.textContent=label;button.onclick=()=>run(task);parent.append(button);}
async function readPhoto(file){if(!file?.size)return '';if(!['image/jpeg','image/png'].includes(file.type)||file.size>512000)throw Error('Escolha uma foto JPG ou PNG de até 500 KB.');return new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=()=>reject(Error('Não foi possível ler a foto.'));reader.readAsDataURL(file);});}
function options(select,entries,label){const previous=select.value;select.replaceChildren(...entries.map(item=>new Option(label(item),item.id)));if(entries.some(item=>String(item.id)===previous))select.value=previous;}
const routeName=row=>`${row.origin} → ${row.destination}`;
const capacity=row=>`${row.weight} kg · ${row.volume} L`;
const money=cents=>(cents/100).toLocaleString('pt-BR',{style:'currency',currency:'BRL'});

function setView(view){
  activeView=view;el('editor').hidden=true;
  for(const section of document.querySelectorAll('.view-section')) section.hidden=section.id!==(view==='overview'?'overviewView':view);
  document.querySelectorAll('.nav-item[data-view]').forEach(button=>button.classList.toggle('active',button.dataset.view===view));
  if(view==='garageView') el('garageView').hidden=false;
  if(view==='overview'&&liveMap) setTimeout(()=>liveMap.invalidateSize(),80);
}

function initMap(target,kind){
  if(!window.L)return null;
  const map=L.map(target,{zoomControl:true,scrollWheelZoom:false}).setView([-9.65,-35.74],6);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© OpenStreetMap'}).addTo(map);
  if(kind==='live') liveRouteLayer=L.layerGroup().addTo(map); else previewRouteLayer=L.layerGroup().addTo(map);
  return map;
}
const knownCities=new Map(),pendingCities=new Map();
let lookupQueue=Promise.resolve(),lastLookup=0;
function geocode(place){
  const key=plain(place);
  if(knownCities.has(key))return Promise.resolve(knownCities.get(key));
  if(pendingCities.has(key))return pendingCities.get(key);
  const result=lookupQueue.then(async()=>{
    await new Promise(done=>setTimeout(done,Math.max(0,1050-(Date.now()-lastLookup))));
    lastLookup=Date.now();
    const point=await lookupCity(place);knownCities.set(key,point);return point;
  }).finally(()=>pendingCities.delete(key));
  lookupQueue=result.catch(()=>{});pendingCities.set(key,result);return result;
}
async function lookupCity(place){
  const query=place.toLowerCase().includes('brasil')?place:place+', Brasil';
  const response=await fetch('https://nominatim.openstreetmap.org/search?format=json&limit=1&q='+encodeURIComponent(query),{signal:AbortSignal.timeout(10000),headers:{'Accept':'application/json'}});
  if(!response.ok) throw Error('O serviço de mapas está indisponível no momento.');
  const results=await response.json();
  if(!results.length) throw Error(`Não encontrei “${place}”. Informe cidade e estado, por exemplo: Arapiraca - AL.`);
  return [Number(results[0].lat),Number(results[0].lon)];
}
async function drawRoute(map,layer,origin,destination,fit=true){
  if(!map)return;
  layer.clearLayers();
  const [start,end]=await Promise.all([geocode(origin),geocode(destination)]);
  const coords=`${start[1]},${start[0]};${end[1]},${end[0]}`;
  const response=await fetch(`https://router.project-osrm.org/route/v1/driving/${coords}?overview=full&geometries=geojson`);
  if(!response.ok) throw Error('Não foi possível calcular o trajeto agora.');
  const result=await response.json();
  if(!result.routes?.length) throw Error('Não foi possível encontrar uma rota entre essas cidades.');
  const route=result.routes[0];
  const line=L.geoJSON(route.geometry,{style:{color:'#695cf0',weight:5,opacity:.88,lineCap:'round'}}).addTo(layer);
  const marker=(point,type,label)=>L.marker(point,{icon:L.divIcon({className:'',html:`<span class="route-marker ${type}"></span>`,iconSize:[16,16],iconAnchor:[8,8]})}).bindPopup(document.createTextNode(label)).addTo(layer);
  marker(start,'origin',`Origem: ${origin}`); marker(end,'destination',`Destino: ${destination}`);
  if(fit)map.fitBounds(line.getBounds().pad(.18));
  return {distance:(route.distance/1000).toLocaleString('pt-BR',{maximumFractionDigits:1})+' km',duration:Math.round(route.duration/60)+' min'};
}
function ensureLiveMap(){if(!liveMap){liveMap=initMap('liveMap','live');if(!liveMap)el('mapCaption').textContent='Mapa indisponível: verifique sua conexão.';}}
async function updateLiveMap(){
  ensureLiveMap(); if(!liveMap)return;
  liveRouteLayer.clearLayers();
  const key=el('selector').value;
  const source=(driver()?mine.trips:mine.loads||[]).find(row=>String(row.id)===String(key));
  if(!source){el('mapCaption').textContent='Selecione uma publicação para visualizar sua rota.';return;}
  el('mapCaption').textContent=`${routeName(source)} · carregando trajeto…`;
  try{const info=await drawRoute(liveMap,liveRouteLayer,source.origin,source.destination);el('mapCaption').textContent=`${routeName(source)} · ${info.distance} · ${info.duration} estimados`;}
  catch(error){el('mapCaption').textContent=error.message;}
}

async function feed(){
  const key=el('selector').value;el('feed').replaceChildren();el('statMatches').textContent='0';
  const path=key?'/market/feed/'+key:(driver()?'/market/loads/available':'/market/trips/available');
  const sequence=++feedSequence;
  const all=await api(path);
  if(sequence!==feedSequence||!session)return;
  currentFeed={all,key};
  renderFeed();
}
function renderFeed(){
  if(!currentFeed)return;
  el('feed').replaceChildren();el('statMatches').textContent='0';
  const {all,key}=currentFeed;
  const entries=distances ? all.filter(r=>distances.has(r.id)).sort((a,b)=>distances.get(a.id)-distances.get(b.id)) : all.filter(inRegion);
  el('feedTitle').textContent=driver()?'Cargas disponíveis':'Viagens disponíveis';
  if(!entries.length){el('feed').textContent=key?'Nenhum resultado compatível com sua publicação e os filtros de origem.':'Nenhum anúncio disponível para estes filtros.';return;}
  el('statMatches').textContent=entries.length;
  for(const row of entries){
    const item=card('feed',row.title||'Oportunidade',`${routeName(row)} · ${row.day||'Data a combinar'} · ${capacity(row)}`,row.photo);
    action(item,'Conversar sobre este anúncio',()=>startChat(row));
    if(distances){const d=document.createElement('p');d.textContent='Até '+Math.ceil(distances.get(row.id))+' km da rota nos pontos de coleta e entrega.';item.append(d);}
    if(!key){
      action(item,driver()?'Publicar viagem nesta rota':'Publicar carga nesta rota',()=>{
        openEditor();
        if(el('editor').hidden)return 'Cadastre um veículo na garagem para publicar sua viagem.';
        const fields=el('route').elements;
        fields.origin.value=row.origin;fields.destination.value=row.destination;
        if(row.day)fields.day.value=row.day;
        return 'Confira a rota, a data e a capacidade antes de publicar.';
      });
    }
    if(driver() && key){
      const label=document.createElement('label');label.textContent='Preço do frete (R$)';
      const input=document.createElement('input');Object.assign(input,{type:'number',min:'0.01',step:'0.01',required:true,placeholder:'Ex.: 350,00'});label.append(input);item.append(label);
      action(item,'Enviar proposta →',async()=>{if(!input.reportValidity())return;await api('/offers',{trip:key,cargo:row.id,price:Math.round(input.valueAsNumber*100)});await refresh();return 'Proposta enviada ao solicitante.';});
    }
  }
}

async function refresh(){
  mine=await api('/market/mine');
  const entries=driver()?mine.trips:mine.loads.filter(c=>c.open);
  options(el('selector'),[{id:'',all:true},...entries],r=>r.all?'Todas as disponíveis':`${r.description||r.vehicle||'Publicação'} · ${routeName(r)} · ${capacity(r)}`);
  options(el('route').elements.vehicle_id,mine.vehicles,v=>`${v.model} · ${v.plate}`);
  el('vehicles').replaceChildren();
  for(const v of mine.vehicles)card('vehicles',v.model,`${v.plate} · ${v.max_weight} kg · ${v.max_volume} L`,v.photo);
  el('offers').replaceChildren();
  if(!mine.offers.length)el('offers').textContent='Nenhuma proposta recebida ou enviada até agora.';
  for(const o of mine.offers){
    const item=card('offers',`${o.description||'Frete'} · ${o.direction}`,`${routeName(o)} · ${o.vehicle} · ${money(o.price)} · ${o.status} · ${o.direction==='Recebida'?'Transportador':'Solicitante'}: ${o.counterpart}`+(o.pickup?` · Coleta ${o.pickup}`:'')+(o.departure?` · Viagem ${o.departure}`:'')+(o.plate?` · Placa ${o.plate}`:''));
    if(!driver()&&o.direction==='Recebida'&&o.status==='Pendente')action(item,'Aceitar proposta →',async()=>{await api('/offers/'+o.id+'/accept',{});await refresh();return 'Frete contratado. As demais propostas deste pedido foram encerradas.';});
    if(driver()&&o.direction==='Enviada'&&o.status==='Pendente'){
      const hint=document.createElement('small');hint.textContent='Aguardando resposta do solicitante.';item.append(hint);
    }
  }
  el('myPosts').replaceChildren();
  const publications=driver()?mine.trips:mine.loads;
  if(!publications.length)el('myPosts').textContent='Você ainda não publicou nada. Use “Nova publicação” para começar.';
  for(const post of publications){
    const title=driver()?(post.vehicle||'Viagem'):(post.description||'Pedido de frete');
    const state=driver()?(post.weight>0&&post.volume>0?'Disponível':'Sem capacidade livre'):(post.open?'Aberto para propostas':'Contratado/encerrado');
    const item=card('myPosts',title,`${routeName(post)} · ${post.departure||post.pickup||'Data não informada'} · ${capacity(post)} · ${state}`,post.photo);
    if((driver()||post.open)&&(!driver()||(post.weight>0&&post.volume>0)))action(item,'Editar publicação',async()=>{openEdit(post);return '';});
  }
  const pending=mine.offers.filter(o=>o.status==='Pendente').length;
  el('offerCount').textContent=pending;el('offerCount').hidden=!pending;
  el('statPrimary').textContent=driver()?mine.trips.length:mine.loads.filter(x=>x.open).length;
  el('statPrimaryLabel').textContent=driver()?'Viagens publicadas':'Cargas ativas';
  el('statOffers').textContent=mine.offers.length;
  el('statMatches').textContent='—';
  el('profileSummary').textContent=driver()?`${mine.vehicles.length} veículo(s) cadastrado(s) · Transportador`:'Solicitante de fretes · Conta conectada';
  await feed();
  await updateLiveMap();
}

async function show(){
  if(!session){clearSession();return;}
  el('access').hidden=true;el('panel').hidden=false;el('exit').hidden=false;
  const role=driver()?'transportador':'solicitante';
  el('title').textContent=driver()?'Olá, transportador!':'Olá, solicitante!';
  el('welcomeText').textContent=driver()?'Encontre cargas no caminho das suas próximas viagens.':'Acompanhe suas cargas e as propostas recebidas.';
  el('publish').textContent=driver()?'＋ Publicar viagem':'＋ Publicar carga';
  el('quickPublishTitle').textContent=driver()?'Publicar uma viagem':'Publicar uma carga';
  el('formTitle').textContent=driver()?'Publicar viagem':'Publicar carga';
  el('feedTitle').textContent=driver()?'Cargas compatíveis':'Viagens disponíveis';
  el('weightLabel').textContent=driver()?'Peso livre na viagem (kg)':'Peso da carga (kg)';
  el('volumeLabel').textContent=driver()?'Volume livre na viagem (litros)':'Volume da carga (litros)';
  el('garageBtn').hidden=!driver();el('vehicleField').hidden=!driver();
  el('descField').hidden=driver();el('photoField').hidden=driver();
  el('route').elements.vehicle_id.required=driver();el('route').elements.description.required=!driver();
  el('dateField').querySelector('input').min=new Date().toISOString().slice(0,10);
  el('quickOffers').hidden=false;
  document.querySelector('[data-view="myPostsView"]').hidden=false;
  el('mode').value=session.role;setView('opportunities');ensureLiveMap();await refresh();
}

el('auth').onsubmit=e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.target));const create=e.submitter?.value==='new';run(async()=>{if(create)await api('/accounts',data);session=await api('/login',{email:data.email,password:data.password});sessionStorage.setItem('session',JSON.stringify(session));e.target.reset();await show();});};
el('vehicleForm').onsubmit=e=>{e.preventDefault();const form=e.target;run(async()=>{const data=Object.fromEntries(new FormData(form));data.photo=await readPhoto(data.photo);await api('/market/vehicles',data);form.reset();await refresh();return 'Veículo cadastrado na garagem.';});};
el('route').onsubmit=e=>{e.preventDefault();const form=e.target;run(async()=>{const data=Object.fromEntries(new FormData(form));if(driver()){delete data.photo;delete data.description;}else{delete data.vehicle_id;data.photo=await readPhoto(form.elements.photo.files?.[0]);}const path=driver()?'/market/trips':'/market/loads';const result=editing?await api(path+'/'+editing,data,'PUT'):await api(path,data);editing=null;form.reset();el('editor').hidden=true;el('map').hidden=true;await refresh();el('selector').value=result.id;await feed();await updateLiveMap();setView('opportunities');return driver()?'Viagem salva! As oportunidades foram atualizadas.':'Pedido salvo! As oportunidades foram atualizadas.';});};

el('mapBtn').onclick=()=>run(async()=>{
  const form=el('route').elements,start=form.origin.value.trim(),end=form.destination.value.trim();
  if(!start||!end)throw Error('Preencha a origem e o destino para visualizar a rota.');
  if(!window.L)throw Error('Não foi possível carregar o mapa. Verifique sua conexão.');
  el('map').hidden=false;if(!previewMap){previewMap=initMap('map','preview');}setTimeout(()=>previewMap?.invalidateSize(),120);
  const info=await drawRoute(previewMap,previewRouteLayer,start,end);
  return `Rota calculada: ${info.distance} · ${info.duration} estimados.`;
});
for(const name of ['origin','destination'])el('route').elements[name].oninput=()=>{if(previewRouteLayer)previewRouteLayer.clearLayers();};

function openEditor(){
  if(driver()&&!mine.vehicles?.length){setView('garageView');el('notice').textContent='Cadastre seu primeiro veículo antes de publicar uma viagem.';return;}
  for(const section of document.querySelectorAll('.view-section'))section.hidden=true;
  el('editor').hidden=false;
  editing=null;el('formTitle').textContent=driver()?'Publicar viagem':'Publicar carga';
  el('editor').querySelector('.card-kicker').textContent='NOVA PUBLICAÇÃO';
  el('editor').querySelector('button[type="submit"]').textContent='Publicar agora →';
  el('route').reset();el('route').elements.origin.value=lastCity;el('map').hidden=true;el('editor').scrollIntoView({behavior:'smooth',block:'start'});
}
function openEdit(post){
  editing=post.id;
  const form=el('route');form.reset();
  for(const field of ['origin','destination','weight','volume'])form.elements[field].value=post[field]??'';
  form.elements.day.value=post.departure||post.pickup||'';
  if(driver())form.elements.vehicle_id.value=post.vehicle_id||mine.vehicles[0]?.id||'';
  else form.elements.description.value=post.description||'';
  el('formTitle').textContent=driver()?'Editar viagem':'Editar pedido';
  el('editor').querySelector('.card-kicker').textContent='EDITAR PUBLICAÇÃO';
  el('editor').querySelector('button[type="submit"]').textContent='Salvar alterações →';
  el('editor').hidden=false;
  for(const section of document.querySelectorAll('.view-section'))section.hidden=true;
  el('map').hidden=true;el('editor').scrollIntoView({behavior:'smooth',block:'start'});
}
el('publish').onclick=openEditor;el('quickPublish').onclick=openEditor;el('newPost').onclick=openEditor;
el('closeEditor').onclick=()=>{editing=null;el('editor').hidden=true;setView('overview');};

el('garageBtn').onclick=()=>setView('garageView');
el('quickOffers').onclick=()=>setView('offersView');
el('refresh').onclick=()=>run(refresh);
el('selector').onchange=()=>run(async()=>{resetCorridor();await feed();await updateLiveMap();});
document.querySelectorAll('.nav-item[data-view]').forEach(button=>button.addEventListener('click',()=>setView(button.dataset.view)));
el('exit').onclick=()=>run(async()=>{clearSession();return 'Você saiu da sua conta.';});
const areas={
  Norte:'AC AP AM PA RO RR TO',Nordeste:'AL BA CE MA PB PE PI RN SE',
  'Centro-Oeste':'DF GO MT MS',Sudeste:'ES MG RJ SP',Sul:'PR RS SC'
};
const geoText=el('geoInfo').textContent;
const plain=v=>v.normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase();
for(const name of Object.keys(areas))el('region').add(new Option(name,name));
function inRegion(row){
  const uf=row.origin.toUpperCase().match(/(?:^|[\s,/-])([A-Z]{2})\s*$/)?.[1];
  const area=areas[el('region').value],query=plain(el('localFilter').value);
  return (!area||area.split(' ').includes(uf)) && (!query||(query.length===2?uf===query.toUpperCase():plain(row.origin).includes(query)));
}
let feedSequence=0,currentFeed=null;
// A digitação reaplica a busca mais recente sem perder letras durante requisições.
el('region').onchange=()=>{resetCorridor();renderFeed();};
el('localFilter').oninput=()=>{resetCorridor();renderFeed();};
el('mode').onchange=()=>run(async()=>{
  resetCorridor();session.role=el('mode').value;sessionStorage.setItem('session',JSON.stringify(session));
  editing=null;el('editor').hidden=true;el('route').reset();el('selector').replaceChildren();await show();
});
async function locate(forForm){
  if(!navigator.geolocation)throw Error('Localização indisponível. Escolha sua região manualmente.');
  let position;
  try{position=await new Promise((yes,no)=>navigator.geolocation.getCurrentPosition(yes,no,{timeout:12000,enableHighAccuracy:false}));}
  catch{throw Error('Localização indisponível ou permissão recusada. Escolha sua região manualmente.');}
  const params=new URLSearchParams({format:'jsonv2',zoom:'10',lat:position.coords.latitude.toFixed(2),lon:position.coords.longitude.toFixed(2)});
  let uf,city;
  try{const r=await fetch('https://nominatim.openstreetmap.org/reverse?'+params,{signal:AbortSignal.timeout(10000),referrerPolicy:'no-referrer'});const data=await r.json();const addr=data.address||{};city=addr.city||addr.town||addr.municipality||addr.village;uf=data.address?.['ISO3166-2-lvl4']?.match(/^BR-([A-Z]{2})$/)?.[1];}catch{}
  if(!city||!uf)throw Error('Não foi possível identificar o município. Digite a cidade e a UF.');
  lastCity=city+' - '+uf;el('fromCity').value=lastCity;
  if(forForm||!editing)el('route').elements.origin.value=lastCity;
  el('geoInfo').textContent='Origem aproximada: '+lastCity+'. Confira o município antes de continuar.';
  resetCorridor();renderFeed();
  (forForm?el('route').elements.destination:el('toCity')).focus();
}
el('locate').onclick=()=>run(()=>locate(false));
el('locateForm').onclick=()=>run(()=>locate(true));
let lastCity='',distances=null;
function resetCorridor(){distances=null;el('routeStatus').textContent='';}
el('clearRoute').onclick=()=>run(async()=>{el('corridor').reset();el('fromCity').value=lastCity;resetCorridor();await feed();});
const routeCache=new Map();
async function cityPoint(name){
  const [lat,lon]=await geocode(name);return [lon,lat];
}
async function road(from,to){
  const key=[from,to].join('|');if(routeCache.has(key))return routeCache.get(key);
  const r=await fetch('https://router.project-osrm.org/route/v1/driving/'+from.join(',')+';'+to.join(',')+'?overview=full&geometries=geojson',{signal:AbortSignal.timeout(12000)});
  if(!r.ok)throw Error('Serviço de rotas indisponível. Tente novamente.');
  const line=(await r.json()).routes?.[0]?.geometry?.coordinates;
  if(!line?.length)throw Error('Não foi encontrada uma rota rodoviária.');
  routeCache.set(key,line);return line;
}
el('corridor').onsubmit=e=>{e.preventDefault();run(async()=>{
  resetCorridor();el('region').value='';el('localFilter').value='';el('selector').value='';
  await feed();
  const from=await cityPoint(el('fromCity').value),to=await cityPoint(el('toCity').value);
  const radius=Number(el('radius').value),found=new Map();
  const line=driver()?await road(from,to):null;
  let skipped=0;
  el('routeStatus').textContent='Verificando os anúncios ao longo do trajeto…';
  for(const row of currentFeed.all){
    try{
      const pickup=await cityPoint(row.origin),dropoff=await cityPoint(row.destination);
      const km=driver()?corridorDistance(pickup,dropoff,line,radius):
        corridorDistance(from,to,await road(pickup,dropoff),radius);
      if(km!==null)found.set(row.id,km);
    }catch{skipped++;}
  }
  distances=found;renderFeed();
  el('routeStatus').textContent=found.size+' anúncio(s) no sentido da viagem, até '+radius+' km da rota.'+
    (skipped?' Não foi possível localizar ou traçar '+skipped+' anúncio(s).':'');
});};
for(const id of ['fromCity','toCity','radius'])el(id).oninput=()=>{resetCorridor();renderFeed();};
run(show);
