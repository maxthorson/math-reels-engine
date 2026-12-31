const {createCanvas,GlobalFonts}=require('@napi-rs/canvas');
const F='../node_modules/@fontsource/nunito-sans/files/nunito-sans-latin-',K='../node_modules/katex/dist/fonts/KaTeX_';
GlobalFonts.registerFromPath(F+'600-normal.woff2','B6');GlobalFonts.registerFromPath(F+'600-normal.woff2','B8');GlobalFonts.registerFromPath(K+'Main-Regular.ttf','CM');GlobalFonts.registerFromPath(K+'Math-Italic.ttf','CMI');
// equations use the LaTeX face of the earlier reels, words use the sans
const face=(s,f)=>s==='x'?'CMI':/^[-+=×?.\d\s]+$/.test(s)?'CM':f;
const NAVY='#0c1c24',CREAM='#f8f2e4',GOLD='#ffc04d',BLUE='#74c7f5',CORAL='#ff7d5c',DIM='#8fa7b2',PANEL='#17303b';
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),lerp=(a,b,k)=>a+(b-a)*k;
const P=(t,a,d)=>cl((t-a)/d),io=k=>k<.5?4*k*k*k:1-Math.pow(-2*k+2,3)/2,out=k=>1-Math.pow(1-k,3);
const back=k=>k<=0?0:k>=1?1:1+2.7*Math.pow(k-1,3)+1.7*Math.pow(k-1,2);
const pop=(t,a,d=.35)=>back(P(t,a,d)),bump=(t,a,d=.4)=>t<a||t>a+d?0:Math.sin(Math.PI*(t-a)/d);
module.exports=function(v){
 const Q=require('./cues.js')(v),{W,T,E,S,dur}=Q;const cv=createCanvas(1080,1920),g=cv.getContext('2d');
 const tx=(s,x,y,z,c=CREAM,{a=1,sc=1,al='center',f='B8'}={})=>{if(a<=0||sc<=0)return;g.save();g.globalAlpha*=a;g.translate(x,y);g.scale(sc,sc);g.font=`${z}px ${face(s,f)}`;g.textAlign=al;g.textBaseline='middle';g.fillStyle=c;g.fillText(s,0,0);g.restore()};
 const wd=(s,z,f='B8')=>{g.font=`${z}px ${face(s,f)}`;return g.measureText(s).width};
 const rr=(x,y,w,h,r,c,a=1)=>{if(a<=0||w<=0||h<=0)return;g.save();g.globalAlpha*=a;g.fillStyle=c;g.beginPath();g.roundRect(x,y,w,h,Math.min(r,w/2,h/2));g.fill();g.restore()};
 // one row of coloured pieces, centred; piece: {s,z,c,dy,sc,a}
 const row=(ps,x,y)=>{let w=ps.map(p=>wd(p.s,p.z)+(p.gap||0)),X=x-w.reduce((a,b)=>a+b,0)/2;ps.forEach((p,i)=>{tx(p.s,X+(w[i]-(p.gap||0))/2,y+(p.dy||0),p.z,p.c||CREAM,{a:p.a??1,sc:p.sc??1});X+=w[i]})};
 const tile=(x,y,s,c,{sc=1,a=1,sub,fg=NAVY,z=.52,ch='2'}={})=>{if(sc<=0||a<=0)return;g.save();g.globalAlpha*=a;g.translate(x,y);g.scale(sc,sc);rr(-s/2,-s/2+10,s,s,s*.24,'rgba(0,0,0,.28)');rr(-s/2,-s/2,s,s,s*.24,c);tx(ch,0,sub?-s*.1:4,s*z,fg);if(sub)tx(sub,0,s*.29,s*.25,fg);g.restore()};
 const dots=(t,a,b,y,n)=>{if(t<a-.1||t>b+.15)return;const al=out(P(t,a-.1,.15))*(1-P(t,b,.15));for(let i=0;i<n;i++){const on=(t-a)/(b-a)*n>i;g.save();g.globalAlpha*=al;g.fillStyle=on?GOLD:PANEL;g.beginPath();g.arc(540+(i-(n-1)/2)*70,y,on?17+6*bump(t,a+(b-a)*i/n,.3):17,0,7);g.fill();g.restore()}};
 const X4=[210,430,650,870];
 const sc={
 a(t){
  const nud=io(P(t,T(8),.55)),jump=io(P(t,T(16),.75)),q=P(t,T(23)-.15,.3);
  g.save();g.translate(0,-30*q);
  const y=470;
  const base=nud<.5?'2':'2.01';
  const w=wd(base,200);
  tx(base,330-30*nud,y,200,nud>0?CORAL:CREAM,{sc:(nud>0&&nud<1?1+.12*Math.sin(Math.PI*nud):1)});
  tx('4',330-30*nud+w/2*(1+.12*Math.sin(Math.PI*nud))+42,y-75-14*Math.sin(Math.PI*nud),100,GOLD,{sc:pop(t,T(3)-.1)});
  const val=16+.32*jump;
  if(t>T(5)-.05){tx('=',625,y,110,DIM,{a:P(t,T(5)-.05,.15)});tx(jump>0?val.toFixed(2):'16',825,y,jump>0?125:170,jump>0?GOLD:CREAM,{sc:pop(t,T(5))+.12*bump(t,T(16)+.7,.4)})}
  // bars, drawn to true scale: 32 to 1
  const bA=out(P(t,T(9),.35));if(bA>0){const L=150,full=780,unit=full/32;
   tx('your nudge',L,740,46,CORAL,{al:'left',a:bA,f:'B6'});tx('+0.01',930,740,46,CORAL,{al:'right',a:bA});rr(L,785,unit*bA,64,12,CORAL)}
  const jA=P(t,T(14),.3);if(jA>0){tx('the answer moves',150,925,46,GOLD,{al:'left',a:jA,f:'B6'});tx('+0.32',930,925,46,GOLD,{al:'right',a:P(t,T(16)+.5,.25)});rr(150,970,780*jump,64,12,GOLD)}
  const k=pop(t,T(18));if(k>0)tx('32×',540,1180,230*(1),CREAM,{sc:k+.16*bump(t,T(22),.45)});
  g.restore();
  if(q>0)tx('where from?',540,1300,64,BLUE,{a:q,f:'B6'});
 },
 b(t){
  row([{s:'2',z:130},{s:'4',z:70,c:GOLD,dy:-45,gap:30},{s:'=',z:90,c:DIM,gap:30},{s:'2 × 2 × 2 × 2',z:104,a:P(t,T(36),.3)}],540,400);
  const n=pop(t,T(40)+.05,.4),oth=P(t,T(46)-.1,.3),mul=io(P(t,T(59)-.3,.5));
  X4.forEach((x,i)=>{const k=pop(t,T(36)+i*.13-.05,.4);const hit=i?bump(t,T([0,53,55,57][i]),.42):0;const lift=i===0?-70*n:0;
   tile(x,720+lift-46*hit,190,i===0?(n>0?CORAL:CREAM):(oth>0?BLUE:CREAM),{sc:k*(1+.12*hit),sub:i===0&&n>.4?'+0.01':null});
   if(i>0&&i<3)tx('×',(X4[i]+X4[i+1])/2,720,54,DIM,{a:P(t,T(53),.2)});});
  // bracket under the three that stay
  if(oth>0){g.save();g.globalAlpha*=oth;g.strokeStyle=BLUE;g.lineWidth=7;g.lineCap='round';g.beginPath();g.moveTo(340,850);g.lineTo(340,880);g.lineTo(960,880);g.lineTo(960,850);g.stroke();g.restore();tx('still here',650,930,50,BLUE,{a:oth*(1-mul),f:'B6'})}
  if(mul>0)tx('8',650,1000,220,BLUE,{sc:back(mul)*(1+.1*bump(t,T(63),.4))});
  const c=P(t,T(64)-.1,.35);if(c>0){row([{s:'one nudge',z:76,c:CORAL,gap:26},{s:'× 8',z:112,c:BLUE,sc:1+.2*bump(t,T(66),.45)}],540,1215+30*(1-out(c)));}
 },
 c(t){
  const ask=1-P(t,T(75)-.1,.25);
  tx('How many 2s',540,390,104,CREAM,{sc:.9+.1*pop(t,S.c+.2),a:1});tx('got nudged?',540,500,104,CORAL);
  X4.forEach((x,i)=>{const a=T(76)+i*.15,k=P(t,a,.12),b=bump(t,a,.4);tile(x,760-50*b,190,k>0?CORAL:CREAM,{sc:1+.12*b,sub:k>0?'+0.01':null});
   const e=pop(t,T(79)+i*.12,.3);tx('8',x,960,130,BLUE,{sc:e});if(i<3)tx('+',(x+X4[i+1])/2,960,64,DIM,{a:cl(e)})});
  dots(t,Q.q1,Q.q1e,960,3);
  const r=pop(t,T(84),.45);if(r>0)tx('= 32',540,1180,240,GOLD,{sc:r+.05*Math.sin(Math.max(0,t-T(84))*9)*Math.exp(-3*Math.max(0,t-T(84)))});
  if(r>0)burst(t,T(84),540,1180,26);
 },
 d(t){
  const fade=P(t,T(94)-.1,1.6);
  row([{s:'4 × 8 = ',z:120,gap:20},{s:'32',z:150,c:GOLD}],540,460);
  const k=P(t,T(88)-.1,.4);tx('+ tiny leftovers',540,600,70,DIM,{a:k*(1-fade),f:'B6'});
  for(let i=0;i<60;i++){const h=n=>{const s=Math.sin(i*127.1+n*311.7)*43758.5;return s-Math.floor(s)};const ap=P(t,T(90)-.2+h(4)*.5,.3),go=cl(fade*1.5-h(1)*.5);
   const x=200+680*h(2)+30*Math.sin(t*1.4+i),y=760+340*h(3)-160*io(go);const r=(7+13*h(5))*ap*(1-io(go));if(r<=0)continue;g.save();g.globalAlpha*=.9*(1-go);g.fillStyle=[CORAL,BLUE,GOLD][i%3];g.translate(x,y);g.rotate(i+t);g.fillRect(-r,-r*.7,r*2,r*1.4);g.restore()}
  // the nudge itself shrinking
  const n=.01*Math.pow(.001/.01,io(P(t,T(95),1)));if(t>T(95)-.1)row([{s:'nudge',z:66,c:CORAL,gap:24,a:P(t,T(95)-.1,.25)},{s:n.toFixed(3),z:88,c:CORAL,a:P(t,T(95)-.1,.25)}],540,1200);
 },
 e(t){
  const dn=io(P(t,T(107),.5)),sw=t>=T(117)+.15;
  tx('the power rule',540,285,62,DIM,{a:P(t,T(103)-.3,.4),f:'B6'});
  const y=580;tx('x',560,y,330,CREAM,{sc:pop(t,S.e+.15,.4)});
  const ex=690,ey=y-120;
  if(dn<1||!sw){const X=lerp(ex,375,dn),Y=lerp(ey,y+5,dn)-60*Math.sin(Math.PI*dn);tx('4',X,Y,lerp(150,300,dn),GOLD,{sc:pop(t,S.e+.25,.4)*(1+.12*bump(t,T(108)+.1,.35))})}
  else tx('4',375,y+5,300,GOLD);
  if(dn>.2&&!sw)tx('4',ex,ey,150,CREAM,{a:.35*P(dn,.2,.4)});
  if(sw)tx('3',ex,ey,150,BLUE,{sc:pop(t,T(117)+.15,.35)*(1+.25*bump(t,T(119),.4))});
  const inn=P(t,T(109)-.1,.3),left=io(P(t,T(120),.45));
  X4.forEach((x,i)=>{const a=T(111)+i*.12;const k=pop(t,a,.35),h=bump(t,T(112)+i*.08,.35);
   const three=i>0&&left>0;tile(x,960-(i===0?60*left:0)-20*h,180,i===0&&left>0?CORAL:three?BLUE:GOLD,{sc:k*inn*(1+.08*(three?bump(t,T(121)+(i-1)*.1,.35):0)),ch:'x',z:.6})});
  if(left<1)tx('4 copies',540,1120,66,GOLD,{a:P(t,T(112),.25)*(1-P(t,T(120)-.1,.2)),f:'B6'});
  tx('nudged',210,1075,48,CORAL,{a:left,f:'B6'});tx('3 left alone',650,1120,66,BLUE,{a:P(t,T(121),.25),f:'B6'});
 },
 f(t){
  tx('Your turn',540,360,130,GOLD,{sc:pop(t,T(126)-.1)});
  row([{s:'x',z:110},{s:'4',z:62,c:GOLD,dy:-42,gap:26},{s:'at',z:78,gap:26},{s:'x',z:110,gap:20},{s:'= 3',z:100}],540,530);
  const w=P(t,T(128),.3);
  row([{s:'4',z:200,c:GOLD,gap:10},{s:'×',z:110,c:DIM,gap:18},{s:'3',z:200,c:BLUE},{s:'3',z:96,c:BLUE,dy:-75}],540,760+20*(1-w));
  if(t<Q.q2e+.2){tx('?',540,1010,240,CREAM,{a:w*(1-P(t,Q.q2e,.15)),sc:1+.05*Math.sin(t*6)});dots(t,Q.q2,Q.q2e,1210,4)}
  const s=pop(t,T(135)-.05),m=pop(t,T(136));const fin=pop(t,T(139)-.1,.45);
  if(s>0){g.save();const f=io(P(t,T(138)-.1,.35));g.globalAlpha*=1-.45*f;g.translate(0,-20*f);row([{s:'27',z:150,c:BLUE,sc:s,gap:30},{s:'× 4',z:150,c:GOLD,sc:m}],540,975);g.restore()}
  if(fin>0){tx('108',540,1190,330,CREAM,{sc:fin});burst(t,T(139),540,1190,46)}
 }};
 const COL=[GOLD,CORAL,BLUE,CREAM];
 function burst(t,a,x,y,n){const u=t-a;if(u<0||u>1.5)return;for(let i=0;i<n;i++){const an=i/n*6.283+Math.sin(i*9)*.3,sp=420+380*Math.abs(Math.sin(i*5.3)),k=1-Math.exp(-3*u);const X=x+Math.cos(an)*sp*k,Y=y+Math.sin(an)*sp*.75*k+260*u*u;g.save();g.globalAlpha*=cl(1.4-u);g.fillStyle=COL[i%4];g.translate(X,Y);g.rotate(an+u*7);g.fillRect(-10,-6,20,12);g.restore()}}
 // caption groups: break at punctuation, 2-4 words, no lone leftovers
 const G=[];let cur=[];W.forEach((w,i)=>{cur.push(i);const txt=cur.map(j=>W[j].w).join(' ');const end=/[.,!?]$/.test(w.w),nx=W[i+1];
  if(!nx||end||nx.p!==w.p||(txt.length>=17&&!/[.,!?]$/.test(nx.w))||cur.length>=5){G.push(cur);cur=[]}});
 for(let i=G.length-1;i>0;i--){const a=G[i-1],b=G[i];const same=W[a[0]].p===W[b[0]].p;const L=[...a,...b].map(j=>W[j].w).join(' ').length;if(same&&(a.length===1||b.length===1)&&L<=24&&W[b[0]].s-W[a.at(-1)].e<.35){G[i-1]=[...a,...b];G.splice(i,1)}}
 const ks=['a','b','c','d','e','f'];
 const draw=t=>{
  g.globalAlpha=1;g.fillStyle=NAVY;g.fillRect(0,0,1080,1920);
  const gr=g.createRadialGradient(540+120*Math.sin(t*.3),760,50,540,800,1000);gr.addColorStop(0,'#17394a');gr.addColorStop(1,'rgba(12,28,36,0)');g.fillStyle=gr;g.fillRect(0,0,1080,1920);
  ks.forEach((k,i)=>{const a=S[k],b=i<5?S[ks[i+1]]:1e9,D=.17;if(t<a||t>=b)return;const inn=i?1-out(P(t,a,D*1.6)):0,o=i<5?Math.pow(P(t,b-D,D),2):0;
   g.save();g.globalAlpha=(1-inn)*(1-o);g.translate(1080*.55*inn-1080*.55*o,0);sc[k](t);g.restore()});
  const gi=G.findIndex((q,i)=>t>=W[q[0]].s-.06&&(i===G.length-1||t<W[G[i+1][0]].s-.06));
  if(gi>=0&&t<W[G[gi].at(-1)].e+.45){const q=G[gi],z=66;const sp=wd(' ',z)||16;let ws=q.map(j=>wd(W[j].w+'\u200b',z)),tot=ws.reduce((a,b)=>a+b,0)+sp*(q.length-1),s=Math.min(1,900/tot);
   g.save();g.translate(540,1440);const pk=.92+.08*pop(t,W[q[0]].s-.06,.18);g.scale(s*pk,s*pk);rr(-tot/2-36,-58,tot+72,116,30,'rgba(4,12,16,.72)');let X=-tot/2;q.forEach((j,i)=>{const on=t>=W[j].s-.04;tx(W[j].w+'\u200b',X+ws[i]/2,2,z,on&&(i===q.length-1||t<W[q[i+1]].s-.04)?GOLD:CREAM);X+=ws[i]+sp});g.restore()}
  return cv};
 return{draw,dur,S,T,G,W};
};
