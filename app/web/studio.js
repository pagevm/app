import {Wllama} from "./engine.js";
import {binary} from "./runtime.js";
import {inspect} from "./gguf.js";

const el=id=>document.getElementById(id);
const show=(id,msg)=>{el(id).textContent=msg;};
const error=msg=>{el("error").hidden=!msg;show("error",msg);};
let engine,digest="",busy=false,connection=null,abort;
const validName=/^onitok-[a-z0-9][a-z0-9-]{0,36}$/;
function controls(){
  for(const id of ["alias","system","temp","pick","save","load","prompt","code"]) el(id).disabled=busy||!!connection;
  el("save").disabled=busy||!!connection||!engine;
  el("run").disabled=busy||!!connection||!engine;
  el("pair").disabled=!connection && (busy||!engine);
  el("stop").disabled=!abort||!!connection;
  show("pair",connection?"Rozłącz":"Połącz kartę");
  show("mode",connection?"Karta aktywna":"Wyłączone");
}
function profile(){
  if(!validName.test(el("alias").value)) throw new Error("Użyj prefiksu onitok- i 1–37 małych liter, cyfr lub łączników. Zacznij od litery lub cyfry.");
  return {format:"onitok.profile/1",model:el("alias").value,system:el("system").value,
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
    engine=null;digest="";
    show("state","Ładuję WASM…");show("model","Ładowanie…");show("meta","");
    const bytes=Uint8Array.from(atob(binary),c=>c.charCodeAt(0));
    const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    const url=URL.createObjectURL(new Blob([await new Response(stream).arrayBuffer()],{type:"application/wasm"}));
    try{
      const noop=()=>{};
      next=new Wllama({default:url},{suppressNativeLog:true,logger:{log:noop,debug:noop,warn:noop,error:noop}});
      next.setCompat(null);
      await next.loadModel([file],{n_ctx:512,n_batch:64,n_threads:1,n_parallel:1,n_gpu_layers:0,seed:42});
    }finally{URL.revokeObjectURL(url);}
    engine=next;digest=checksum;
    show("model",file.name);show("meta",meta.architecture+" · "+(file.size/1048576).toFixed(1)+" MiB · "+digest.slice(0,12));
    show("result","Możesz wygenerować pierwszą odpowiedź.");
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
    if(p.format!=="onitok.profile/1"||typeof p.model!=="string"||!validName.test(p.model)||
       typeof p.system!=="string"||p.system.length>1200||!Number.isFinite(p.temperature)||
       p.temperature<0||p.temperature>1.5)throw new Error();
    if(p.sha256!==digest)return error("Profil wymaga innego pliku GGUF. Sprawdź SHA-256.");
    el("alias").value=p.model;el("system").value=p.system;el("temp").value=p.temperature;
    el("temp").oninput();error("");
  }catch{error("Niepoprawny profil Onitok.");}finally{busy=false;controls();}
};
async function generate(prompt,limit,remote){
  const p=profile();
  if(!prompt.trim())throw new Error("Wpisz wiadomość.");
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
  catch(e){error(e.message==="Wpisz wiadomość."||e.message.startsWith("Użyj prefiksu")||e.message.startsWith("Za długie")?e.message:"Generacja przerwana.");}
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
    const reply=await call("pair",code,{model:profile().model});
    connection=reply.session;
    serve(connection);
  }catch{error("Nie udało się połączyć. Sprawdź kod, nazwę modelu, uruchomiony Desktop i uprawnienie przeglądarki do sieci lokalnej.");}
  finally{busy=false;controls();}
};
window.addEventListener("pagehide",disconnect);
controls();
