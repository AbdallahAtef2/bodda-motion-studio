import React from 'react';
import {AbsoluteFill, Composition, registerRoot, useCurrentFrame, useVideoConfig, spring, Audio, staticFile} from 'remotion';

const mint='#54edc8', peach='#ffb871', light='#eff5ff', quiet='#a4b6ca';
const mono='"DejaVu Sans Mono",monospace';
const palette={background:'radial-gradient(ellipse at 22% 0%,#153957 0%,#0b192c 42%,#060d1b 90%)',color:light,fontFamily:'"Noto Sans Arabic", "DejaVu Sans", sans-serif',fontWeight:700};
const motion=(frame,delay=0)=>spring({frame:Math.max(0,frame-delay),fps:30,config:{damping:19,stiffness:159,mass:.85}});
const Box=({children,style})=><div style={{background:'#12243a',border:'2px solid #28405c',borderRadius:34,...style}}>{children}</div>;
const At=({y,children,style})=><div style={{position:'absolute',left:84,right:118,top:y,textAlign:'center',...style}}>{children}</div>;
function Base({brand,tag,children,voice}){
  const f=useCurrentFrame(), {durationInFrames:n}=useVideoConfig();
  return <AbsoluteFill style={palette}>
    {voice ? <Audio src={staticFile(voice)}/> : null}
    <AbsoluteFill style={{background:'radial-gradient(circle,#a5ddff18 1.5px,transparent 2px)',backgroundSize:'51px 51px'}}/>
    <At y={164} style={{display:'flex',alignItems:'center',justifyContent:'space-between',fontFamily:mono,fontSize:36}}>
      <span><span style={{color:mint}}>/// </span>{brand}</span><span style={{color:mint,fontSize:30}}>{tag}</span>
    </At>
    {children}
    <At y={1573} style={{height:9,background:'#1e334c',borderRadius:5,overflow:'hidden'}}>
      <div style={{height:9,width:((f+1)/n*100)+'%',background:mint}}/>
    </At>
  </AbsoluteFill>
}
function CountDemo({names,starts,voice}){
  const f=useCurrentFrame(), p=f<starts[1]?0:1, elapsed=f-starts[p], hue=p?peach:mint;
  const beat=22;
  if(names.length!==3 || names.some(x=>x!==null && (typeof x!=='string'||x.length>13)) || starts.length!==2 || starts[0]<0 || starts[1]<starts[0]+70 || starts[1]+70>300) throw Error('Provide 3 short strings/nulls and two separated start frames');
  const answer=names.filter(x=>x!==null).length;
  const done=elapsed>=3*beat && p===1;
  const caption=done?'العدّ التاني استبعد القيم المفقودة':elapsed<0?'ركّز في عمود الاسم':p?'بنعدّ القيم الموجودة بس':'بنعدّ كل الصفوف';
  return <Base brand="CLEAR STACK" tag="SQL / 01" voice={voice}>
    <At y={273} style={{fontSize:74,transform:'translateY('+(30*(1-motion(f)))+'px)'}}><span dir="rtl">كل واحدة هترجّع كام؟</span></At>
    <At y={475} style={{fontFamily:mono}}>
      <Box style={{padding:'32px 26px'}}>
        <div style={{display:'flex',justifyContent:'space-between',color:mint,fontSize:41,padding:'0 26px 30px'}}><span>users</span><span style={{fontSize:32,color:quiet}}>03 ROWS</span></div>
        <div style={{borderTop:'2px solid #2d445d',display:'flex',gap:120,color:quiet,fontSize:34,padding:'22px 42px'}}><span>id</span><span>name</span></div>
        {names.map((v,i)=>{
          const local=elapsed-i*beat, focus=local>=0 && local<beat;
          const hit=p===0||v!==null;
          return <div key={i} style={{height:104,display:'grid',alignItems:'center',gridTemplateColumns:'165px 1fr 100px',fontSize:45,textAlign:'left',paddingLeft:40,borderRadius:20,overflow:'hidden',position:'relative',border:'2px solid '+(focus?hue:'transparent')}}>
            <div style={{position:'absolute',inset:0,background:hue+'1a',transformOrigin:'left',transform:'scaleX('+(focus?motion(local):0)+')'}}/>
            <span>{i+1}</span><span style={{color:v===null?peach:light}}>{v===null?'NULL':v===''?"''":v}</span>
            <span style={{color:hit?hue:quiet,transform:'scale('+motion(local,5)+')'}}>{hit?'+1':'+0'}</span>
          </div>
        })}
      </Box>
    </At>
    <At y={1050} style={{display:'flex',gap:22,fontFamily:mono}}>
      {['COUNT(*)','COUNT(name)'].map((text,i)=>{
        const dt=f-starts[i], col=i?peach:mint;
        const ticks=names.map((v,k)=>i===0||v!==null?k*beat+6:Infinity).filter(t=>dt>=t);
        const pulse=ticks.length?Math.max(0,1-Math.abs(dt-ticks.at(-1)-4)/5):0;
        return <Box key={text} style={{flex:1,padding:'42px 0',borderColor:p===i&&elapsed>=0?col:'#2d425b'}}>
          <div style={{fontSize:47,color:col}}>{text}</div>
          <div style={{fontSize:124,transform:'scale('+(1+.13*pulse)+')',paddingTop:20}}>{dt<0?'?':ticks.length}</div>
        </Box>})}
    </At>
    <At y={1410} style={{fontSize:47,color:done?light:hue}}><span dir="rtl">{done && answer===3?'النتيجتين زي بعض':caption}</span></At>
  </Base>
}

function WordFocus({words,voice}){
  const f=useCurrentFrame();
  if(words.length!==3||words[0].frame!==0||words.some((x,i)=>x.en.length>15||x.ar.length>19||x.frame>220||(i&&x.frame-words[i-1].frame<35))) throw Error('Use 3 timed short word pairs starting at frame 0');
  const i=words.findLastIndex(w=>w.frame<=f), w=words[i];
  const progress=motion(f,w.frame);
  return <Base brand="MASTERY JOURNEY" tag="EN / 03" voice={voice}>
    <At y={300} style={{fontSize:57}}><span dir="rtl">٣ كلمات في المطار</span></At>
    <At y={526} style={{opacity:progress,transform:'translateY('+(65*(1-progress))+'px)'}}>
      <div style={{fontSize:34,letterSpacing:5,color:mint,fontFamily:mono}}>{'0'+(i+1)+'  /  03'}</div>
      <div style={{fontSize:Math.min(121,1260/w.en.length),lineHeight:1.7}}>{w.en}</div>
      <div dir="rtl" style={{fontSize:70,color:peach,opacity:motion(f,w.frame+9)}}>{w.ar}</div>
    </At>
    <At y={1060}>{words.map((word,k)=>{
       const enter=motion(f,word.frame+39);
       return <Box key={k} style={{opacity:enter,transform:'translateY('+(28*(1-enter))+'px)',marginBottom:17,padding:'12px 35px',display:'flex',justifyContent:'space-between',alignItems:'center',fontSize:43}}>
         <span style={{color:k===i?mint:light}}>{word.en}</span><span dir="rtl">{word.ar}</span>
       </Box>})}</At>
  </Base>
}
const Root=()=><>
  <Composition id="CountDemo" component={CountDemo} durationInFrames={300} fps={30} width={1080} height={1920} defaultProps={{names:['Salma',null,'Omar'],starts:[45,150],voice:null}}/>
  <Composition id="WordFocus" component={WordFocus} durationInFrames={270} fps={30} width={1080} height={1920} defaultProps={{words:[{en:'Gate',ar:'بوابة',frame:0},{en:'Boarding',ar:'الصعود للطائرة',frame:90},{en:'Luggage',ar:'أمتعة',frame:180}],voice:null}}/>
</>;
registerRoot(Root);
