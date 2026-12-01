let chatId='',chatRequest=0;
function resetChat(){
  chatRequest++;chatId='';
  for(const id of ['chatList','chatLog','chatTitle'])el(id).replaceChildren();
  el('chatForm').hidden=true;el('chatBody').value='';
}
async function loadMessages(){
  if(!chatId)return;
  const id=chatId,seq=++chatRequest;
  const messages=await api('/chats/'+id+'/messages');
  if(seq!==chatRequest||chatId!==id)return;
  const nodes=messages.map(m=>{
    const p=document.createElement('p'),by=document.createElement('strong');
    by.textContent=(m.mine?'Você':'Outro participante')+' · '+new Date(m.sent).toLocaleString('pt-BR');
    p.append(by,document.createElement('br'),document.createTextNode(m.body));return p;
  });
  el('chatLog').replaceChildren(...nodes);
}
async function selectChat(chat){
  if(chatId!==chat.id)el('chatBody').value='';
  chatId=chat.id;el('chatTitle').textContent=chat.title;el('chatForm').hidden=false;
  await loadMessages();
}
async function inbox(){
  const chats=await api('/chats');el('chatList').replaceChildren();
  for(const c of chats)action(el('chatList'),c.title+' · '+c.id.slice(0,5),()=>selectChat(c));
  if(!chats.length)el('chatList').textContent='Abra uma conversa pelo anúncio que deseja negociar.';
}
async function startChat(row){
  const c=await api('/chats/start/'+(driver()?'cargo':'trip')+'/'+row.id,{});
  setView('chatView');await inbox();await selectChat(c);
}
el('chatNav').onclick=()=>run(inbox);
el('chatForm').onsubmit=e=>{e.preventDefault();run(async()=>{
  const body=el('chatBody').value.trim();if(!body)return;
  await api('/chats/'+chatId+'/messages',{body});el('chatBody').value='';await loadMessages();
});};
setInterval(()=>{if(session&&activeView==='chatView'&&!document.hidden&&!working)
  runQuietly();},5000);
let polling=false;
async function runQuietly(){
  if(polling)return;polling=true;
  try{await inbox();await loadMessages();}catch(e){if(session)el('notice').textContent=e.message;}
  finally{polling=false;}
}
