const fs=require('fs');
module.exports=function(v){
 const d=JSON.parse(fs.readFileSync(`a/${v}.json`));const tempo=1;
 const W=d.words.map(w=>({w:w.word,s:w.start/tempo,e:w.end/tempo,p:w.paragraph}));
 const T=i=>W[i].s,E=i=>W[i].e,dur=d.duration_s/tempo+0.9;const L=W.length;if(L!==142)throw Error('words '+L);
 // scene starts (transition midpoints sit in the gaps between paragraphs)
 const S={a:0,b:T(29)-.25,c:T(68)-.25,d:T(85)-.3,e:T(99)-.3,f:T(125)-.3};
 const c=[];const add=(t,f,g)=>c.push({t,f,g});
 add(T(0)+.05,'thump_soft_softest',.7);add(T(5),'ding_C5_marimba',.5);
 add(T(7)+.12,'whoosh_short_light',.35);
 add(T(16)+.2,'whoosh_medium_cloth',.6);add(T(18)+.1,'thump_soft_low',1);add(T(22)+.05,'ding_G5_marimba',.45);
 for(const k of ['b','c','d','e','f'])add(S[k],k==='d'?'whoosh_long_soft':'whoosh_medium_carpet',.45);
 [0,1,2,3].forEach(i=>add(T(36)+i*.13,'tick_wood',.7));
 add(T(40)+.1,'whoosh_short_ruler',.4);
 add(T(53),'ding_C5_marimba',.5);add(T(55),'ding_E5_marimba',.5);add(T(57),'ding_G5_marimba',.5);add(T(59),'ding_C6_glock',.45);
 add(T(66),'tick_finger_desk',.6);
 const q1=E(74)+.1,q1e=T(75)-.05;for(let t=q1+.15;t<q1e-.15;t+=.4)add(t,'tick_wood',.55);
 ['ding_C5_harp','ding_E5_harp','ding_G5_marimba','ding_C6_glock'].forEach((f,i)=>add(T(76)+i*.15,f,.45));
 add(T(84)+.05,'payoff_G6_glock',.5);add(T(84)+.05,'thump_soft_low',.8);
 add(T(107)+.25,'whoosh_medium_cloth',.5);add(T(107)+.5,'thump_soft_softest',.9);
 add(T(117)+.15,'tick_finger_desk',.8);add(T(119),'ding_G5_glock',.4);
 add(T(124)+.1,'ding_C6_glock',.4);
 const q2=E(131)+.1,q2e=T(132)-.05;for(let t=q2+.15;t<q2e-.15;t+=.5)add(t,'tick_wood',.55);
 add(T(135),'ding_E5_marimba',.45);add(T(137),'ding_G5_marimba',.45);
 add(T(138)+.35,'payoff_run_up_glock',.6);add(T(141),'thump_soft_low',.8);
 return{W,T,E,S,dur,cues:c,q1,q1e,q2,q2e,tempo};
};
if(require.main===module){const r=module.exports(process.argv[2]);console.log(JSON.stringify({cues:r.cues,dur:r.dur,tempo:r.tempo}))}
