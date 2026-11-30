// Supplementary targeted interior witness test; node witnesses.mjs <pinned.step>
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
function samples(s){
 const m=new Map([...s.matchAll(/#(\d+)\s*=\s*([\s\S]*?);/g)].map(x=>[+x[1],x[2]])),refs=v=>[...v.matchAll(/#(\d+)/g)].map(x=>+x[1]),vec=id=>m.get(id).match(/\(([-+\d.Ee,\s]+)\)\s*\)$/)[1].split(",").map(Number),ents=p=>[...m].filter(([k,v])=>v.startsWith(p)),prod=new Map(ents("PRODUCT(").map(([k,v])=>[k,v.match(/^PRODUCT\('([^']+)'/)[1]])),groups={};
 const dot=(a,b)=>a.reduce((t,v,i)=>t+v*b[i],0),sub=(a,b)=>a.map((v,i)=>v-b[i]);
 for(let [k,v] of ents("SHAPE_DEFINITION_REPRESENTATION(")){let [pd,r]=refs(v),def=refs(m.get(pd))[0],form=refs(m.get(def))[0],name=prod.get(refs(m.get(form))[0]);if(!/^A01_LEG[1-4]_NEG_P[12]$/.test(name))continue;let id=refs(m.get(r)).find(i=>m.get(i).startsWith("MANIFOLD_SOLID_BREP")),faces=refs(m.get(refs(m.get(id))[0])).map(fid=>{let rr=refs(m.get(fid)),sf=rr.at(-1);if(!m.get(sf).startsWith("PLANE("))throw Error("nonplanar");let [origin,normal]=refs(m.get(refs(m.get(sf))[0])).map(vec);let loops=rr.slice(0,-1).map(bid=>refs(m.get(refs(m.get(bid))[0])).map(oe=>{let e=m.get(oe),r=refs(m.get(refs(e)[0]));if(!m.get(r[2]).startsWith("LINE("))throw Error("nonlinear");return vec(refs(m.get(r[/\.T\.\s*\)$/.test(e)?0:1]))[0])}));let drop=normal.map(Math.abs).indexOf(Math.max(...normal.map(Math.abs)));return {origin,normal,drop,loops,poly:loops.map(l=>l.map(p=>p.filter((v,i)=>i!==drop)))}});let points=faces.flatMap(f=>f.loops.flat());groups[name]={id,faces,min:[0,1,2].map(i=>Math.min(...points.map(p=>p[i]))),max:[0,1,2].map(i=>Math.max(...points.map(p=>p[i])))}}
 function poly(p,q){let c=false;for(let i=0,j=q.length-1;i<q.length;j=i++){let a=q[i],b=q[j];if((a[1]>p[1])!==(b[1]>p[1])&&p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])c=!c}return c}
 const rays=[[1,.371390676,.217328312],[-.218384,1,.417312]],eps=1e-5;
 function inside(p,s){if(p.some((v,i)=>v<=s.min[i]+eps||v>=s.max[i]-eps))return false;return rays.every(ray=>{let ts=[];for(let f of s.faces){let d=dot(f.normal,sub(f.origin,p)),den=dot(f.normal,ray);if(Math.abs(d)<eps)return false;if(Math.abs(den)<1e-12)continue;let t=d/den;if(t<=eps)continue;let q=p.map((v,i)=>v+t*ray[i]).filter((v,i)=>i!==f.drop);if(f.poly.reduce((r,l)=>r!==poly(q,l),false))ts.push(t)}ts.sort((a,b)=>a-b);return !ts.some((t,i)=>i&&Math.abs(t-ts[i-1])<eps)&&ts.length%2===1})}
 let rows=[];for(let i=1;i<=4;i++){let a=groups[`A01_LEG${i}_NEG_P1`],b=groups[`A01_LEG${i}_NEG_P2`];let n=a.faces[0].normal,expected=[[-1,1],[-1,-1],[1,-1],[1,1]][i-1];let len=Math.hypot(expected[0],expected[1],.094175);let d=[expected[0],expected[1],-.094175].map(x=>2*x/len);let lo=a.min.map((x,j)=>Math.max(x+d[j],b.min[j])),hi=a.max.map((x,j)=>Math.min(x+d[j],b.max[j]));let point=null,checks=0;outer:for(let u of [.5,.25,.75,.125,.375,.625,.875])for(let v of [.5,.25,.75,.125,.375,.625,.875])for(let w of [.5,.25,.75,.125,.375,.625,.875]){if(lo.some((x,j)=>hi[j]<=x))break outer;let p=[u,v,w].map((t,j)=>lo[j]+t*(hi[j]-lo[j]));checks++;if(inside(p,b)&&inside(sub(p,d),a)){point=p;break outer}}rows.push({leg:i,moving:`A01_LEG${i}_NEG_P1`,fixed:`A01_LEG${i}_NEG_P2`,d,point,checks})}return rows
}
const s=readFileSync(process.argv[2]);if(createHash('sha256').update(s).digest('hex')!=='7d9223037b404399b6a92deda3bd36260e8b3a7088a6985abbcd5ee7f896077e')throw Error('wrong STEP');console.log(JSON.stringify(samples(s.toString('ascii')),null,2));
// Actual result:
/*
[
  {
    "leg": 1,
    "moving": "A01_LEG1_NEG_P1",
    "fixed": "A01_LEG1_NEG_P2",
    "d": [
      -1.4110883121574118,
      1.4110883121574118,
      -0.13288924179742426
    ],
    "point": [
      -15.548521931626706,
      -170.97419851922132,
      199.93355537910128
    ],
    "checks": 1
  },
  {
    "leg": 2,
    "moving": "A01_LEG2_NEG_P1",
    "fixed": "A01_LEG2_NEG_P2",
    "d": [
      -1.4110883121574118,
      -1.4110883121574118,
      -0.13288924179742426
    ],
    "point": [
      170.9741985192513,
      -15.548521931626706,
      199.93355537910128
    ],
    "checks": 1
  },
  {
    "leg": 3,
    "moving": "A01_LEG3_NEG_P1",
    "fixed": "A01_LEG3_NEG_P2",
    "d": [
      1.4110883121574118,
      -1.4110883121574118,
      -0.13288924179742426
    ],
    "point": [
      15.548521931628704,
      170.9741985192513,
      199.93355537910128
    ],
    "checks": 1
  },
  {
    "leg": 4,
    "moving": "A01_LEG4_NEG_P1",
    "fixed": "A01_LEG4_NEG_P2",
    "d": [
      1.4110883121574118,
      1.4110883121574118,
      -0.13288924179742426
    ],
    "point": [
      -170.97419851922132,
      15.548521931628704,
      199.93355537910128
    ],
    "checks": 1
  }
]
*/
