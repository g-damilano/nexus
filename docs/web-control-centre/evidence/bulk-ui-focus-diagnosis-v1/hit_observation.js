((original)=>{
 const focus=document.activeElement, registry=new Map();
 const rect=e=>{const r=e.getBoundingClientRect();return {left:r.left,top:r.top,right:r.right,bottom:r.bottom,width:r.width,height:r.height}};
 const selector=e=>{
   const parts=[];
   for(let n=e;n;n=n.parentElement){
     let part=n.tagName.toLowerCase();
     if(n.id){parts.unshift('#'+CSS.escape(n.id));break}
     const siblings=n.parentElement?[...n.parentElement.children].filter(x=>x.tagName===n.tagName):[n];
     parts.unshift(part+':nth-of-type('+(siblings.indexOf(n)+1)+')');
   }
   return parts.join(' > ');
 };
 const relation=e=>!e?'none':e===focus?'focus':focus.contains(e)?'focus-descendant':e.contains(focus)?'focus-ancestor':'unrelated';
 const identify=e=>{
   if(!e)return null;
   if(!registry.has(e))registry.set(e,{
     ref:'hit-'+registry.size,selector:selector(e),tag:e.tagName,id:e.id,classes:[...e.classList],
     relationship:relation(e),rect:rect(e)
   });
   return registry.get(e).ref;
 };
 const style=e=>{
   const s=getComputedStyle(e);
   const keys=['borderTopLeftRadius','borderTopRightRadius','borderBottomLeftRadius','borderBottomRightRadius',
     'borderTopWidth','borderRightWidth','borderBottomWidth','borderLeftWidth',
     'borderTopStyle','borderRightStyle','borderBottomStyle','borderLeftStyle',
     'borderTopColor','borderRightColor','borderBottomColor','borderLeftColor',
     'paddingTop','paddingRight','paddingBottom','paddingLeft','backgroundColor','backgroundImage',
     'pointerEvents','overflowX','overflowY','clip','clipPath','opacity','visibility','display',
     'position','zIndex','transform','outlineWidth','outlineOffset','outlineStyle','outlineColor',
     'scrollMarginBlockStart','scrollMarginBlockEnd'];
   return Object.fromEntries(keys.map(k=>[k,s[k]]));
 };
 const samples=[];
 for(const [kind,points] of Object.entries(original.hitSamples)){
   for(const [index,[x,y]] of points.entries()){
     const hit=document.elementFromPoint(x,y),stack=document.elementsFromPoint(x,y),outline=kind==='outline';
     const originalHitOK=!!hit&&(focus===hit||focus.contains(hit)||(outline&&hit.contains(focus)));
     samples.push({kind,index,x,y,hit:identify(hit),stack:stack.map(identify),originalHitOK});
   }
 }
 const ancestors=[];
 for(let e=focus;e;e=e.parentElement){
   const r=e.getBoundingClientRect();
   ancestors.push({ref:identify(e),style:style(e),borderRect:rect(e),
     clientClipBounds:{left:r.left+e.clientLeft,top:r.top+e.clientTop,
       right:r.left+e.clientLeft+e.clientWidth,bottom:r.top+e.clientTop+e.clientHeight},
     clientWidth:e.clientWidth,clientHeight:e.clientHeight,scrollLeft:e.scrollLeft,scrollTop:e.scrollTop});
 }
 return {purpose:'OBSERVATION ONLY: original sample coordinates and hitOK, no alternate points/oracle',
   activeId:focus.id,focusRect:rect(focus),viewport:{width:innerWidth,height:innerHeight},
   scroll:{x:scrollX,y:scrollY},helperSerial:window.__focusHelperSerial,transitionHelperMark:window.__focusMark,
   samples,elements:[...registry.values()],focusAndAncestors:ancestors};
})
