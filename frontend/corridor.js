// Pontos no formato GeoJSON [longitude, latitude]. Distâncias em km.
function closestOnRoute(point,line){
  const scaleX=111.195*Math.cos(point[1]*Math.PI/180),scaleY=111.195;
  let best={distance:Infinity,order:0};
  for(let i=1;i<line.length;i++){
    const a=line[i-1],b=line[i];
    const x=(point[0]-a[0])*scaleX,y=(point[1]-a[1])*scaleY;
    const dx=(b[0]-a[0])*scaleX,dy=(b[1]-a[1])*scaleY;
    const t=Math.min(1,Math.max(0,(x*dx+y*dy)/(dx*dx+dy*dy||1)));
    const distance=Math.hypot(x-t*dx,y-t*dy);
    if(distance<best.distance)best={distance,order:i-1+t};
  }
  return best;
}
function corridorDistance(pickup,dropoff,line,radius){
  const a=closestOnRoute(pickup,line),b=closestOnRoute(dropoff,line);
  const km=Math.max(a.distance,b.distance);
  return a.order<=b.order && km<=radius?km:null;
}
