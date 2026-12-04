((a)=>{
 const e=document.activeElement,s=getComputedStyle(e),r=e.getBoundingClientRect();
 const radii=[s.borderTopLeftRadius,s.borderTopRightRadius,s.borderBottomRightRadius,s.borderBottomLeftRadius];
 const borders=[s.borderTopWidth,s.borderRightWidth,s.borderBottomWidth,s.borderLeftWidth];
 const radius=radii.every(x=>x===radii[0])&&/^(0|10)px$/.test(radii[0])?parseFloat(radii[0]):null;
 const border=borders.every(x=>x===borders[0])&&/^(0|1)px$/.test(borders[0])?parseFloat(borders[0]):null;
 const supported=(e.id==='batch-files'&&radius===10&&border===1)||(e.id==='batch-results-title'&&radius===0&&border===0);
 const points=[],add=(key,x,y,kind)=>points.push({key,x,y,kind});
 for(const [kind,ps] of Object.entries(a.hitSamples))ps.forEach(([x,y],i)=>add('original-'+kind+'-'+i,x,y,kind));
 if(supported&&r.width>=2*radius&&r.height>=2*radius){
   const corners=[['tl',r.left+radius,r.top+radius,-1,-1],['tr',r.right-radius,r.top+radius,1,-1],
     ['bl',r.left+radius,r.bottom-radius,-1,1],['br',r.right-radius,r.bottom-radius,1,1]];
   for(const [key,x,y,sx,sy] of corners){
     if(radius>0)add('border-arc-'+key,x+sx*(radius-border/2)/Math.SQRT2,y+sy*(radius-border/2)/Math.SQRT2,'paint');
     const d=parseFloat(s.outlineOffset)+parseFloat(s.outlineWidth)/2;
     if(radius>0)add('outline-arc-'+key,x+sx*(radius+d)/Math.SQRT2,y+sy*(radius+d)/Math.SQRT2,'outline');
     else add('outline-corner-'+key,x+sx*d,y+sy*d,'outline');
   }
   if(border>0){
     add('border-top',(r.left+r.right)/2,r.top+border/2,'paint');
     add('border-bottom',(r.left+r.right)/2,r.bottom-border/2,'paint');
     add('border-left',r.left+border/2,(r.top+r.bottom)/2,'paint');
     add('border-right',r.right-border/2,(r.top+r.bottom)/2,'paint');
   }
   add('center',(r.left+r.right)/2,(r.top+r.bottom)/2,'paint');
 }
 const relation=n=>!n?'none':n===e?'focus':e.contains(n)?'descendant':n.contains(e)?'ancestor':'unrelated';
 const identity=n=>n?{tag:n.tagName,id:n.id,classes:[...n.classList],relationship:relation(n)}:null;
 for(const p of points){p.hit=identity(document.elementFromPoint(p.x,p.y));p.stack=document.elementsFromPoint(p.x,p.y).map(identity)}
 return {version:1,focusId:e.id,rect:{left:r.left,top:r.top,right:r.right,bottom:r.bottom,width:r.width,height:r.height},
   viewport:{width:innerWidth,height:innerHeight},scroll:{x:scrollX,y:scrollY},
   helperSerial:window.__focusHelperSerial,transitionHelperMark:window.__focusMark,
   radii,borders,borderStyles:[s.borderTopStyle,s.borderRightStyle,s.borderBottomStyle,s.borderLeftStyle],
   outlineWidth:s.outlineWidth,outlineOffset:s.outlineOffset,outlineStyle:s.outlineStyle,
   outlineColor:s.outlineColor,opacity:s.opacity,pointerEvents:s.pointerEvents,points};
})
