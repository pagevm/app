import {Wllama} from "./engine.js";
import {binary} from "./runtime.js";
import {inspect} from "./gguf.js";

import {parseScope,parseServiceRef,assertSecretFree} from "./scope.js";

const LOCAL="scope://pagevm.com/pagevm/local";
let active=LOCAL;
function service(alias) {
  const scope=parseScope(active);
  return parseServiceRef("service://"+scope.path+"/"+alias).uri;
}
function reference(){
  try {el("reference").value=service(el("alias").value);}
  catch{el("reference").value="";}
}
const el=id=>document.getElementById(id);
const show=(id,msg)=>{el(id).textContent=msg;};
const error=msg=>{el("error").hidden=!msg;show("error",msg);};
let engine,digest="",decisionModel=false,busy=false,connection=null,abort;
const validName=/^pagevm-[a-z0-9][a-z0-9-]{0,36}$/;
const DECISION_EXAMPLE=JSON.stringify({
  state:"Klient zgłasza podwójne obciążenie karty w tym miesiącu i prosi o zwrot jednej płatności.",
  questions:{
    zwrot:{type:"noul",instructions:"Czy klient prosi o zwrot środków?"},
    zespol:{type:"choice",instructions:"Który zespół powinien obsłużyć zgłoszenie?",criteria:{platnosci:"Rozliczenia i zwroty",wsparcie:"Błędy aplikacji",bezpieczenstwo:"Podejrzenie nadużycia"}},
    pilnosc:{type:"score",instructions:"Jak pilna jest sprawa?",criteria:["Może poczekać","Na dziś","Blokuje klienta teraz"]}
  }
},null,2);
function buildDecisionPayload(prompt,system){
  try{
    const parsed=JSON.parse(prompt);
    if(parsed&&typeof parsed==="object"&&!Array.isArray(parsed)&&parsed.questions&&typeof parsed.questions==="object"&&!Array.isArray(parsed.questions)){
      const state=typeof parsed.state==="string"?parsed.state:(parsed.state==null?"":JSON.stringify(parsed.state));
      return {state,questions:parsed.questions};
    }
  }catch{/* Fallback: wrap plain text prompt + system context into a System One payload. */}
  const state=(system.trim()?system.trim()+"\n\n":"")+prompt;
  return {
    state,
    questions:{
      wymagana_akcja:{type:"noul",instructions:"Czy tekst wymaga pilnej reakcji lub decyzji?"},
      wydzwiek:{type:"choice",instructions:"Jaki jest wydźwięk wypowiedzi?",criteria:{pozytywny:"Pozytywny",neutralny:"Neutralny",negatywny:"Negatywny lub problemowy"}},
      priorytet:{type:"score",instructions:"Jaki jest priorytet?",criteria:["Niski","Średni","Wysoki"]}
    }
  };
}
function controls(){
  for(const id of ["scope","apply","alias","system","temp","pick","save","load","prompt","code"]) el(id).disabled=busy||!!connection;
  reference();
  const changed=el("scope").value!==active;
  el("apply").disabled=busy||!!connection||!changed;
  el("pick").disabled=el("load").disabled=busy||!!connection||changed;
  el("save").disabled=changed||busy||!!connection||!engine;
  el("run").disabled=changed||busy||!!connection||!engine;
  el("pair").disabled=!connection && (busy||!engine||changed||active===LOCAL);
  el("stop").disabled=!abort||!!connection;
  show("pair",connection?"Rozłącz":"Połącz kartę");
  show("mode",connection?"Karta aktywna":"Wyłączone");
}
el("alias").oninput=reference;
el("scope").oninput=controls;
el("apply").onclick=async()=>{
  if(busy||connection)return;
  let next;
  try {
    next=parseScope(el("scope").value);
    if(next.uri!==el("scope").value)throw new Error();
    assertSecretFree(next.segments);
  }catch{return error("Użyj scope://domena/organizacja/projekt[/przestrzen[/uzytkownik]].");}
  if(next.uri===active||!confirm("Zamknąć model i wyczyścić niezapisany profil?"))return;
  busy=true;controls();
  if(engine)await engine.exit().catch(()=>{});
  engine=null;digest="";decisionModel=false;el("meta").title="";active=next.uri;
  for(const id of ["alias","system","temp","prompt"])el(id).value=el(id).defaultValue;
  el("code").value="";el("temp").oninput();
  show("activeScope",active);show("model","Wybierz model bazowy");show("meta","GGUF v3 · do 768 MiB");show("result","");
  error("");busy=false;controls();ready();
};
function profile(){
  if(!validName.test(el("alias").value)||el("alias").value.endsWith("-")) throw new Error("Użyj prefiksu pagevm- i 1–37 małych liter, cyfr lub łączników. Zacznij od litery lub cyfry.");
  return {format:"pagevm.profile/2",scope:active,service_ref:service(el("alias").value),model:el("alias").value,system:el("system").value,
    temperature:Number(el("temp").value),sha256:digest};
}
function ready(){show("state",engine?"Gotowy":"Otwórz plik GGUF");}
el("temp").oninput=()=>show("temperature",Number(el("temp").value).toFixed(1).replace(".",","));
el("pick").onclick=()=>el("file").click();
el("file").onchange=async e=>{
  const file=e.target.files[0];e.target.value="";
  if(!file || busy || connection)return;
  busy=true;controls();error("");show("state","Sprawdzam GGUF…");
  let next;
  try {
    const meta=await inspect(file);
    const hash=await crypto.subtle.digest("SHA-256",await file.arrayBuffer());
    const checksum=Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,"0")).join("");
    if(engine) await engine.exit().catch(()=>{});
    engine=null;digest="";decisionModel=false;
    show("state","Ładuję WASM…");show("model","Ładowanie…");show("meta","");
    const bytes=Uint8Array.from(atob(binary),c=>c.charCodeAt(0));
    const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    const url=URL.createObjectURL(new Blob([await new Response(stream).arrayBuffer()],{type:"application/wasm"}));
    try{
      const noop=()=>{};
      next=new Wllama({default:url},{suppressNativeLog:true,logger:{log:noop,debug:noop,warn:noop,error:noop}});
      next.setCompat(null);
      const loadOpts=meta.decision
        ? {n_ctx:2048,n_batch:2048,n_ubatch:2048,n_threads:1,n_parallel:1,n_gpu_layers:0,seed:42}
        : {n_ctx:512,n_batch:64,n_threads:1,n_parallel:1,n_gpu_layers:0,seed:42};
      await next.loadModel([file],loadOpts);
    }finally{URL.revokeObjectURL(url);}
    engine=next;digest=checksum;decisionModel=Boolean(meta.decision);
    el("meta").title=checksum;show("model",file.name);
    show("meta",[meta.architecture,meta.decisionType,(file.size/1048576).toFixed(1)+" MiB",digest.slice(0,12)].filter(Boolean).join(" · "));
    if(decisionModel&&el("prompt").value===el("prompt").defaultValue)el("prompt").value=DECISION_EXAMPLE;
    else if(!decisionModel&&el("prompt").value===DECISION_EXAMPLE)el("prompt").value=el("prompt").defaultValue;
    show("result",decisionModel?"Model decyzyjny gotowy. Naciśnij „Generuj”, aby ocenić pytania System One.":"Możesz wygenerować pierwszą odpowiedź.");
  }catch{
    if(next)await next.exit().catch(()=>{});
    if(!engine){show("model","Wybierz model bazowy");show("meta","GGUF v3 · do 768 MiB");}
    error("Nie można otworzyć modelu. Użyj zgodnego GGUF v3 do 768 MiB i przeglądarki z WebAssembly SIMD.");
  }finally{busy=false;controls();ready();}
};
el("save").onclick=()=>{
  try{
    const p=profile();
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(p,null,2)],{type:"application/json"}));
    a.download=p.model+".json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
    error("");
  }catch(e){error(e.message);}
};
el("load").onclick=()=>el("profile").click();
el("profile").onchange=async e=>{
  const file=e.target.files[0];e.target.value="";
  if(!file||busy||connection)return;
  if(!engine)return error("Najpierw otwórz bazowy plik GGUF.");
  busy=true;controls();
  try{
    if(file.size>16384)throw new Error();
    const p=JSON.parse(await file.text());
    if(typeof p.model!=="string"||!validName.test(p.model)||p.model.endsWith("-")||
       typeof p.system!=="string"||p.system.length>1200||!Number.isFinite(p.temperature)||
       p.temperature<0||p.temperature>1.5)throw new Error();
    const old=p.format==="pagevm.profile/1";
    if(old?active!==LOCAL: p.format!=="pagevm.profile/2"||p.scope!==active||p.service_ref!==service(p.model))
      return error("Niezgodny zakres lub usługa profilu. Starsze profile otwieraj w zakresie lokalnym.");
    const keys=["format","model","system","temperature","sha256",...(old?[]:["scope","service_ref"])];
    if(Object.keys(p).some(k=>!keys.includes(k)))throw new Error();
    if(p.sha256!==digest)return error("Profil wymaga innego pliku GGUF. Sprawdź SHA-256.");
    el("alias").value=p.model;el("system").value=p.system;el("temp").value=p.temperature;
    el("temp").oninput();error("");
  }catch{error("Niepoprawny profil PageVM.");}finally{busy=false;controls();}
};
async function generate(prompt,limit,remote){
  const p=profile();
  if(!prompt.trim())throw new Error("Wpisz wiadomość.");
  if(decisionModel){
    const payload=buildDecisionPayload(prompt,p.system);
    const controller=abort=new AbortController();
    busy=true;controls();show("state",remote?"Zapytanie z agenta":"Ocena decyzji…");
    try{
      if(controller.signal.aborted)return "";
      const res=await engine.createSystemOne(payload);
      const answer=JSON.stringify(res,null,2);
      if(!controller.signal.aborted&&!remote)show("result",answer);
      return controller.signal.aborted?"":answer;
    }finally{abort=null;busy=false;controls();ready();}
  }
  const parts=p.system.trim()?[{role:"system",content:p.system}]:[];
  parts.push({role:"user",content:prompt});
  const template=engine.getChatTemplate();
  const raw=template?.includes("<|im_start|>")?
    parts.map(m=>"<|im_start|>"+m.role+"\n"+m.content+"<|im_end|>\n").join("")+"<|im_start|>assistant\n":
    (p.system.trim()?p.system+"\n\n":"")+prompt;
  const controller=abort=new AbortController();
  busy=true;controls();show("state",remote?"Zapytanie z agenta":"Generowanie…");
  let answer="";
  try{
    const tokens=await engine.tokenize(raw,{addSpecial:true});
    if(tokens.length+limit>512)throw new Error("Za długie wejście. Skróć instrukcję lub wiadomość. Kontekst ma 512 tokenów.");
    if(controller.signal.aborted)return "";
    await engine.createCompletion({prompt:raw,temperature:p.temperature,max_tokens:limit,seed:42,stream:true,
      abortSignal:controller.signal,onData:chunk=>{
        const choice=chunk.choices?.[0];
        if(choice?.finish_reason===null&&!controller.signal.aborted){
          answer+=choice.text;
          if(!remote)show("result",answer);
        }
      }});
    return controller.signal.aborted?"":answer;
  }finally{abort=null;busy=false;controls();ready();}
}
el("run").onclick=async()=>{
  if(!engine||connection||busy)return;
  error("");show("result","");
  try{const answer=await generate(el("prompt").value,96,false);if(!answer)show("result","Koniec generowania.");}
  catch(e){error(e.message==="Wpisz wiadomość."||e.message.startsWith("Użyj prefiksu")||e.message.startsWith("Za długie")?e.message:(decisionModel&&e?.message?e.message:"Generacja przerwana."));}
};
el("stop").onclick=()=>abort?.abort();

async function call(action,key,payload={}){
  const r=await fetch("http://127.0.0.1:17433/tab/"+action,{method:"POST",cache:"no-store",
    credentials:"omit",referrerPolicy:"no-referrer",redirect:"error",signal:AbortSignal.timeout(15000),
    headers:{"Content-Type":"application/json",Authorization:"Bearer "+key},body:JSON.stringify(payload)});
  if(!r.ok)throw new Error();
  return r.json();
}
function disconnect(){
  const key=connection;
  if(!key)return;
  connection=null;abort?.abort();controls();
  call("stop",key).catch(()=>{});
}
async function serve(key){
  try{
    while(connection===key){
      const job=await call("next",key);
      if(connection!==key)break;
      if(job.closed)throw new Error();
      if(!job.id)continue;
      if(job.scope!==active||job.service_ref!==profile().service_ref)throw new Error();
      let answer="";
      try{answer=await generate(job.prompt,Math.min(128,job.limit),true);}catch{error("Model nie obsłużył zapytania. Sprawdź długość kontekstu.");}
      if(connection===key)await call("reply",key,{id:job.id,answer});
    }
  }catch{
    if(connection===key){disconnect();error("Sesja Desktop zakończona lub utracono połączenie. Aby wznowić, sparuj ponownie.");}
  }
}
el("pair").onclick=async()=>{
  if(connection)return disconnect();
  if(!engine||busy)return;
  const code=el("code").value.trim();
  if(!/^[a-zA-Z0-9_-]{32}$/.test(code))return error("Wklej jednorazowy kod z zakładki Udostępnianie w Desktop.");
  if(!confirm("Pozwolić lokalnemu adapterowi na generowanie przez tę kartę? Upewnij się, że instrukcja nie zawiera danych prywatnych."))return;
  busy=true;controls();el("code").value="";error("");
  try{
    const {scope,service_ref,model,sha256}=profile();
    const reply=await call("pair",code,{scope,service_ref,model,sha256});
    if(reply.scope!==scope||reply.service_ref!==service_ref||!reply.session)throw new Error();
    connection=reply.session;
    serve(connection);
  }catch{error("Nie udało się połączyć. Sprawdź kod, zakres, alias, skrót GGUF, aktualną wersję Desktop i uprawnienie do sieci lokalnej.");}
  finally{busy=false;controls();}
};
window.addEventListener("pagehide",disconnect);
controls();
