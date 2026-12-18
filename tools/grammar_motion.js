/* CuriousLingua word motion. Tokens with the same id travel together.
   mount() takes a host element, lesson data, trusted inline artwork and a chapter adapter. */
window.CuriousMotion = (function(){
  "use strict";
  function parse(s){
    return s.split("|").map(function(x){const i=x.indexOf(":");return [x.slice(0,i),x.slice(i+1)]});
  }
  function plain(s){return parse(s).map(x=>x[1]).join(" ").replace(/ ([?.!])/g,"$1")}
  const icons={
    play:'<path fill="currentColor" stroke="none" d="M6 3v18l15-9z"/>',
    again:'<path d="M3 11a9 9 0 1 1 2 7M3 4v7h7"/>',
    listen:'<path d="M3 9h4l5-5v16l-5-5H3zM16 8q4 4 0 8m3-11q7 7 0 14"/>',
    next:'<path d="M3 12h17m-7-7 7 7-7 7"/>',
    try:'<path d="m3 21 5-1 13-13-4-4L4 16zM14 6l4 4"/>',
    stop:'<rect x="5" y="5" width="14" height="14" fill="currentColor"/>',
    check:'<path d="m4 12 5 5L20 6"/>'
  };
  function icon(k){return '<svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'+icons[k]+'</svg>'}
  function mount(host,data,art,api){
    const lang=api.lang, ui=data.ui[lang]||data.ui.en, items=data.items;
    const state=api.state||{}, solved=state.solved||(state.solved=[]);
    let i=state.index||0, item, mode, run=0, sound=0, busy=false, playing=false;
    const reduced=window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    if(state.motion==null)state.motion=!reduced;
    const el=(tag,cls,parent,txt)=>{
      const e=document.createElement(tag);e.className=cls;if(txt!=null)e.textContent=txt;
      parent.appendChild(e);return e;
    };
    const root=el("div","wm",host);
    root.lang=lang;root.id="word_motion";root.setAttribute("role","region");
    root.setAttribute("aria-label",ui.title);root.tabIndex=-1;
    function button(parent,cls,fn){
      const b=el("button",cls,parent);b.type="button";b.onclick=fn;return b;
    }
    function label(b,k,ic){
      b.innerHTML=ic?icon(ic):"";b.append(document.createTextNode(ui[k]));
    }
    const hero=el("div","wm_hero",root), left=el("div","wm_left",hero);
    const meta=el("div","wm_meta",left), num=el("span","",meta);
    el("h3","",left,ui.title);
    const pic=el("div","wm_pic",hero);
    const nav=el("div","wm_nav",root);
    const steps=items.map((it,j)=>{
      const b=button(nav,"",()=>select(j));b.title=plain(it.from);
      b.setAttribute("aria-label",(j+1)+". "+plain(it.from));b.lang="en";return b;
    });
    const panel=el("div","wm_panel",root);
    const original=el("div","wm_original",panel);original.lang="en";
    const track=el("div","wm_track",panel);track.lang="en";track.setAttribute("aria-hidden","true");
    const status=el("div","wm_status",panel);
    status.setAttribute("role","status");status.setAttribute("aria-atomic","true");
    const choices=el("div","wm_choices",panel);choices.lang="en";
    const controls=el("div","wm_controls",root);
    const play=button(controls,"wm_main",animate);
    const listen=button(controls,"",()=>playing?stopAudio():speak());
    const test=button(controls,"wm_try",challenge);
    const next=button(controls,"wm_main",advance);
    const settings=el("div","wm_settings",root);
    function toggle(k,checked){
      const l=el("label","",settings),c=el("input","",l);c.type="checkbox";c.checked=checked;
      l.append(document.createTextNode(ui[k]));c.onchange=()=>{state[k]=c.checked};return c;
    }
    const slow=toggle("slow",!!state.slow), motion=toggle("motion",state.motion);
    motion.onchange=()=>{state.motion=motion.checked;slow.disabled=!motion.checked;if(!motion.checked)pic.classList.remove('wm_active');if(busy)finish()};
    slow.disabled=!motion.checked;
    const count=el("span","wm_count",settings);
    function progress(){
      steps.forEach((b,j)=>{
        b.textContent=String(j+1);if(solved[j])b.insertAdjacentHTML("beforeend",icon("check"));
        b.setAttribute("aria-current",j===i?"step":"false");
      });
      count.innerHTML=icon("check");count.append(document.createTextNode(solved.filter(Boolean).length+" / "+items.length));
    }
    function stopAudio(){
      sound++;if(playing)api.stop();playing=false;label(listen,"listen","listen");
    }
    async function speak(){
      stopAudio();const id=sound;playing=true;label(listen,"stop","stop");
      try{
        const complete=await api.say(item.clip);
        if(complete!==false && id===sound && root.isConnected && item.reply)await api.say(item.reply);
      }finally{if(id===sound){playing=false;label(listen,"listen","listen")}}
    }
    function tiles(spec){
      track.setAttribute("aria-hidden","true");track.textContent="";const map={};
      let last;
      for(const [id,word] of parse(spec)){
        if(id==="p" && last){
          const group=el("span","wm_tail",track);
          group.appendChild(last);
          map[id]=el("span","wm_tile wm_p",group,word);
        }else last=map[id]=el("span","wm_tile wm_"+id,track,word);
      }
      return map;
    }
    function setMode(m){
      mode=m;root.dataset.mode=m;
      const puzzle=m==="test"||m==="won";
      play.hidden=m==="won";listen.hidden=puzzle;test.hidden=puzzle;next.hidden=m!=="won";
      label(play,m==="test"?"show":m==="after"?"again":"play",m==="after"?"again":"play");
      label(test,"try","try");
      label(next,solved.filter(Boolean).length===items.length?"reset":"next","next");
      play.setAttribute("aria-disabled",String(busy));test.disabled=busy;
      choices.hidden=!puzzle;
    }
    function hint(){return item.hint[lang]||item.hint.en}
    function select(j){
      run++;busy=false;stopAudio();i=state.index=j;item=items[i];
      pic.innerHTML=art[item.art]||"";pic.classList.remove("wm_active");
      num.textContent=(item.reply?ui.short:ui.question)+"   "+(i+1)+" / "+items.length;
      original.textContent=item.reply?ui.answerPrompt:ui.prompt;original.lang=lang;
      el("span","wm_sr",original," "+plain(item.from)).lang="en";
      tiles(item.from);choices.textContent="";
      status.textContent="";progress();setMode("before");
    }
    function finish(){
      run++;busy=false;tiles(item.to);status.textContent=hint();
      el("span","wm_sr",status," "+plain(item.to)).lang="en";setMode("after");
    }
    async function animate(){
      if(busy)return;
      stopAudio();const id=++run;
      busy=true;choices.textContent="";original.lang="en";original.textContent=plain(item.from);
      status.textContent="";setMode("moving");pic.classList.remove("wm_active");
      const start=tiles(item.from);
      if(!motion.checked||!track.animate){finish();return}
      const pace=slow.checked?1.9:1;
      const alive=()=>run===id&&root.isConnected;
      const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms*pace));
      const move=(e,frames,ms)=>e.animate(frames,{duration:ms*pace,easing:"cubic-bezier(.3,.05,.2,1)"});
      await pause(350);if(!alive())return;
      const focus=start[item.focus];let tag;
      if(focus)focus.classList.add("wm_focus");
      if(item.badge){
        if(item.badge==="-s"&&focus.textContent.endsWith("s")){
          focus.textContent=focus.textContent.slice(0,-1);
          el("span","wm_suffix",focus,"s");
        }
        tag=el("b","wm_badge",focus,item.badge==="past"?ui.past:item.badge);
        tag.lang=lang;move(tag,[{opacity:0,translate:"0 8px"},{opacity:1,translate:"0 0"}],250);
      }
      pic.classList.add("wm_active");
      await pause(item.badge?900:500);if(!alive())return;
      const rect=e=>e.getBoundingClientRect(), before={};
      Object.keys(start).forEach(k=>before[k]=rect(start[k]));
      const badgeRect=tag&&rect(tag);
      const end=tiles(item.to);
      for(const key of Object.keys(end)){
        const e=end[key], to=rect(e), old=before[key];
        if(old){
          const x=old.left-to.left,y=old.top-to.top;
          const lift=key===item.focus&&!item.badge?-36:0;
          if(lift)e.style.zIndex=2;
          move(e,[{transform:"translate("+x+"px,"+y+"px)"},
            {transform:"translate("+x*.53+"px,"+(y*.53+lift)+"px)",offset:.48},
            {transform:"none"}],980);
          if(start[key].textContent!==e.textContent){
            move(e,[{opacity:.4},{opacity:1}],650);
          }
        }else{
          if(key==="h"&&tag){
            e.appendChild(tag);tag.style.opacity='0';
            const landing=rect(tag),dx=badgeRect.left-landing.left,dy=badgeRect.top-landing.top;
            const safe=Math.max(0,rect(root).left+5-landing.left);
            if(safe)tag.style.marginLeft=safe+"px";
            move(tag,[{opacity:1,transform:"translate(calc(-50% + "+(dx-safe)+"px),"+dy+"px)"},
              {opacity:1,transform:"translate(-50%,0)",offset:.72},{transform:"translate(-50%,18px)",opacity:0}],940);
          }
          move(e,[{backgroundColor:"transparent",color:"transparent",boxShadow:"none"},
            {backgroundColor:"transparent",color:"transparent",boxShadow:"none",offset:tag ? .6 : .1},
            {backgroundColor:"#ffd385",color:"#6c3411"}],950);
        }
      }
      await pause(1000);if(alive())finish();
    }
    function challenge(){
      if(busy)return;
      stopAudio();run++;setMode("test");
      const [given,question,words,answer]=item.quiz;
      original.lang="en";original.textContent=given;track.textContent=question;track.removeAttribute("aria-hidden");
      status.textContent=ui.choose;choices.textContent="";
      words.forEach(word=>{
        const b=button(choices,"",()=>{
          if(mode!=="test")return;
          if(word!==answer){
            status.textContent=ui.retry+" "+hint();b.classList.add("wm_no");
            if(motion.checked&&b.animate)b.animate([{transform:"translateX(-4px)"},{transform:"translateX(4px)"},{transform:"none"}],{duration:170,iterations:2});
            return;
          }
          solved[i]=true;progress();track.textContent=question.replace("___",answer);
          b.classList.add("wm_yes");
          for(const c of choices.children)c.disabled=true;
          status.textContent=solved.filter(Boolean).length===items.length?ui.done:ui.good;
          el("span","wm_sr",status," "+track.textContent).lang="en";
          setMode("won");next.focus({preventScroll:true});
        });
        b.textContent=word;
      });
      choices.firstChild.focus({preventScroll:true});
    }
    function advance(){
      if(items.every((_,j)=>solved[j])){solved.length=0;select(0)}
      else{let j=(i+1)%items.length;while(solved[j])j=(j+1)%items.length;select(j)}
      play.focus({preventScroll:true});
    }
    select(i);
    root.addEventListener("wmcancel",stopAudio);
    return root;
  }
  return {mount};
})();

/* ---------- word motion in a chapter page ----------
   Written into the page by tools/grammar_chapter.py when the lesson file has "chapter": {"motion": {"items": [...]}}
   (README, "Grammar chapters"). The widget sits at the end of Notice; a link under the page's buttons jumps to it.
   It plays the chapter's own scene clips, so it needs no recording of its own. */
const wmUI={
 en:{"title":"Watch the words move","play":"Play","again":"Again","listen":"Listen","slow":"Slow","try":"Your turn","next":"Next","retry":"Try again.","good":"Well done!","done":"All done!","reset":"Start again","question":"Question","short":"Short answer","past":"Past","choose":"Choose the missing word.","show":"Show me","stop":"Stop","motion":"Motion","prompt":"How do you ask this?","answerPrompt":"How does Emma answer?"},
 my:{"title":"စကားလုံးတွေ ရွေ့တာကို ကြည့်မယ်","play":"ဖွင့်မယ်","again":"ပြန်ကြည့်မယ်","listen":"နားထောင်မယ်","slow":"ဖြည်းဖြည်း","try":"ကိုယ်တိုင်စမ်းမယ်","next":"ရှေ့သို့","retry":"ထပ်စမ်းကြည့်ပါ။","good":"တော်လိုက်တာ။","done":"အားလုံး ပြီးပြီ။","reset":"အစက ပြန်စမယ်","question":"မေးခွန်း","short":"အဖြေတို","past":"အတိတ်","choose":"လိုနေတဲ့ စကားလုံးကို ရွေးပါ။","show":"ပြပါ","stop":"ရပ်မယ်","motion":"လှုပ်ရှားမှု","prompt":"ဘယ်လို မေးမလဲ။","answerPrompt":"Emma ဘယ်လို ဖြေမလဲ။"},
 es:{"title":"Mira cómo se mueven las palabras","play":"Ver","again":"Repetir","listen":"Escuchar","slow":"Lento","try":"Tu turno","next":"Siguiente","retry":"Inténtalo de nuevo.","good":"¡Muy bien!","done":"¡Completaste todos!","reset":"Reiniciar","question":"Pregunta","short":"Respuesta corta","past":"Pasado","choose":"Elige la palabra que falta.","show":"Ver ejemplo","stop":"Parar","motion":"Movimiento","prompt":"¿Cómo se hace la pregunta?","answerPrompt":"¿Cómo responde Emma?"},
 hi:{"title":"देखें, शब्द कैसे जगह बदलते हैं","play":"देखें","again":"फिर देखें","listen":"सुनें","slow":"धीरे","try":"अब आप","next":"आगे","retry":"फिर कोशिश करें।","good":"शाबाश!","done":"सभी पूरे हुए!","reset":"फिर से शुरू करें","question":"सवाल","short":"छोटा जवाब","past":"भूतकाल","choose":"खाली जगह के लिए सही शब्द चुनें।","show":"दिखाएँ","stop":"रोकें","motion":"गति","prompt":"इसे सवाल कैसे बनाएँगे?","answerPrompt":"Emma क्या जवाब देती है?"},
 vi:{"title":"Xem các từ đổi chỗ","play":"Xem","again":"Xem lại","listen":"Nghe","slow":"Chậm","try":"Đến lượt bạn","next":"Tiếp","retry":"Thử lại nhé.","good":"Giỏi lắm!","done":"Đã xong tất cả!","reset":"Làm lại","question":"Câu hỏi","short":"Câu trả lời ngắn","past":"Quá khứ","choose":"Chọn từ còn thiếu.","show":"Xem mẫu","stop":"Dừng","motion":"Chuyển động","prompt":"Bạn sẽ hỏi thế nào?","answerPrompt":"Emma trả lời thế nào?"}
};
const wmArt=/*__ART__*/{};   // the drawings: img/grammar/<course>/<slug>/motion/<name>.svg, by name
const wmState={};            // the card, the ticks and the Slow / Motion choices, kept when the explanation language changes
// a tap anywhere else on the page must not start the second half of a question-and-answer pair
document.addEventListener("click",e=>{const w=document.getElementById("word_motion");if(w&&!w.contains(e.target))w.dispatchEvent(new Event("wmcancel"))},true);
function wmMount(parent){let request=0;
  const stop=()=>{request++;if(wmState.halt)wmState.halt();stopSound()};
  const speak=async key=>{const id=++request,m=/^s(\d+)_(\d+)$/.exec(key),line=L.scenes[m[1]-1].lines[m[2]-1];
    if(wmState.halt)wmState.halt();await say(key,heard(line),line.who);return id===request};
  return CuriousMotion.mount(parent,{items:L.motion.items,ui:wmUI},wmArt,{lang:LANG,state:wmState,say:speak,stop})}
{const drawScenes=scenes,drawNotice=notice;
  scenes=function(root){const a=el("a","wm_jump");a.lang=LANG;a.href="#word_motion";a.textContent="\u25B6  "+(wmUI[LANG]||wmUI.en).title;root.append(a);
    drawScenes(root);const b=root.lastElementChild.querySelector(".row button.pri");   // the scenes' Play / Pause button
    wmState.halt=()=>{if(b&&b.textContent.includes("\u275A"))b.onclick()}};           // a scene still playing is paused before the widget speaks
  notice=function(root){drawNotice(root);wmMount(root.lastElementChild)}}
