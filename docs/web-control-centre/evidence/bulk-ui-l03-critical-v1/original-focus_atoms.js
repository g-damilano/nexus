(()=>{
 const e=document.activeElement,r=e.getBoundingClientRect(),s=getComputedStyle(e);
 const width=parseFloat(s.outlineWidth)||0,offset=parseFloat(s.outlineOffset)||0;
 const pad=Math.max(0,width+offset);
 const box={left:r.left-pad,top:r.top-pad,right:r.right+pad,bottom:r.bottom+pad};
 let clipped=false;
 for(let p=e.parentElement;p;p=p.parentElement){
   const c=getComputedStyle(p),q=p.getBoundingClientRect();
   if(['hidden','clip','scroll','auto'].includes(c.overflowX)&&
      (box.left<q.left+p.clientLeft||box.right>q.left+p.clientLeft+p.clientWidth))clipped=true;
   if(['hidden','clip','scroll','auto'].includes(c.overflowY)&&
      (box.top<q.top+p.clientTop||box.bottom>q.top+p.clientTop+p.clientHeight))clipped=true;
 }
 const inside=[[r.left,r.top],[r.right-1,r.top],[r.left,r.bottom-1],[r.right-1,r.bottom-1],[(r.left+r.right)/2,(r.top+r.bottom)/2]];
 const ring=pad>0?[[r.left-pad/2,(r.top+r.bottom)/2],[r.right+pad/2,(r.top+r.bottom)/2],
   [(r.left+r.right)/2,r.top-pad/2],[(r.left+r.right)/2,r.bottom+pad/2]]:[];
 const hitOK=(x,y,outline)=>{
   const hit=document.elementFromPoint(x,y);
   return !!hit&&(e===hit||e.contains(hit)||(outline&&hit.contains(e)));
 };
 const labels=e.labels?[...e.labels].map(n=>n.textContent.trim()).join(' '):'';
 return {id:e.id,tag:e.tagName,role:e.getAttribute('role')||(e.tagName==='H4'?'heading':e.type==='file'?'button':e.tagName.toLowerCase()),
   name:e.getAttribute('aria-label')||labels||e.textContent.trim(),
   rect:{left:r.left,top:r.top,right:r.right,bottom:r.bottom,width:r.width,height:r.height},
   outlineRect:box,viewport:{width:innerWidth,height:innerHeight},scroll:{x:scrollX,y:scrollY},
   visible:e.checkVisibility()&&s.visibility==='visible'&&s.display!=='none'&&parseFloat(s.opacity)>0&&r.width>0&&r.height>0,
   disabled:e.matches(':disabled'),focusVisible:e.matches(':focus-visible'),
   outlineWidth:width,outlineOffset:offset,outlineStyle:s.outlineStyle,outlineColor:s.outlineColor,
   fullRect:r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight,
   fullOutline:box.left>=0&&box.top>=0&&box.right<=innerWidth&&box.bottom<=innerHeight,
   clipped,unoccluded:inside.every(([x,y])=>hitOK(x,y,false))&&ring.every(([x,y])=>hitOK(x,y,true)),
   hitSamples:{element:inside,outline:ring},
   blocker:document.getElementById('batch-notice').textContent,
   submitDisabled:document.getElementById('batch-submit').disabled,
   nativeBefore:window.__focusNative===true,
   helperAfterTransition:window.__focusLateHelper===true||window.__focusHelperSerial!==window.__focusMark,
   helperSerial:window.__focusHelperSerial,transitionHelperMark:window.__focusMark,
   transitionComplete:!busy,
   events:window.__focusEvents
 };
})()
