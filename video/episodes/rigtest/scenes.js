(function(){ const {el,g}=Rig; window.EPISODE={ lineup:(layer,cue,tl)=>{
  el("rect",{x:0,y:0,width:1080,height:1920,fill:TOKENS.ivory},layer);
  const who=["amir","hana","daniel","mr_lim","kak_ros"]; const rs=[];
  who.forEach((w,i)=>{ rs.push(Rig.make(layer,w,{x:120+i*210,y:900,s:0.62,view:"front"})); rs.push(Rig.make(layer,w,{x:120+i*210,y:1750,s:0.62,view:"34"})); });
  rs.forEach(r=>Rig.prep(tl,r));
  Rig.armTo(tl,rs[1].armF,-70,-40,-10,0); Rig.mood(tl,rs[1],"smile",0); Rig.armTo(tl,rs[7].armF,-40,-70,0,0); Rig.mood(tl,rs[7],"firm",0);
  // big head close-up
}}})();
