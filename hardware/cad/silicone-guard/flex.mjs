export function createMotionAdapter(runtime) {
  const p=runtime.instances.get("lid-part").mesh.geometry.attributes.position;
  const original=p.array.slice();
  const q=runtime.instances.get("base-part").mesh.geometry.attributes.position;
  const rest=q.array.slice();
  return (_,time,values)=>{
    const h=values["lift-lid"];
    const spread=Math.min(1.2,Math.max(0,(h-.12)*40),Math.max(0,(7.75-h)*.5));
    for(let i=0;i<p.count;i++){
      const x=original[3*i];
      if(Math.abs(p.getY(i))<10 && Math.abs(x)>42)
        p.setX(i,x+Math.sign(x)*Math.max(0,Math.min(1,(38-p.getZ(i))/26))*spread);
    }
    p.needsUpdate=true;
    const gap=-values["lift-base"];
    const delta=Math.min(1.2,Math.max(0,(gap-.12)*40),Math.max(0,(7.75-gap)*.5));
    for(let i=0;i<q.count;i++){
      const y=rest[3*i+1];
      if(Math.abs(q.getX(i))<12 && Math.abs(y)>52)
        q.setY(i,y+Math.sign(y)*Math.max(0,Math.min(1,(q.getZ(i)+31.5)/26))*delta);
    }
    q.needsUpdate=true;
  };
}
