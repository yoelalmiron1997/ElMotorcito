# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Geometría JavaScript del sello de rodillo (ROD-001 y ROD-002)."""
import json
import math
import os
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SCRIPT = r"""
import('./web/rodillo-motor.js').then(R => {
  const mask = {data:new Uint8Array(64*64), width:64, height:64};
  for(let y=12;y<52;y++) for(let x=9;x<55;x++) if((x+y)%9<5) mask.data[y*64+x]=1;
  const result=[];
  for(const [width,diameter,relief] of [[30,68,2],[60,56,1.2],[120,68,0.6]]) {
    const r=R.build(mask,{width,diameter,relief,repeats:2});
    const parts=R.printParts(r).map(p => {
      const edges=new Map(), t=p.mesh.t, v=p.mesh.v;
      for(let i=0;i<t.length;i+=3) for(let k=0;k<3;k++) {
        let a=t[i+k],b=t[i+(k+1)%3]; const key=a<b?a+'_'+b:b+'_'+a;
        if(edges.has(key) && edges.get(key)!==b) throw Error('orientación incorrecta '+p.name);
        edges.set(key,edges.has(key)?-1:a);
      }
      const xs=[],ys=[],zs=[]; for(let i=0;i<v.length;i+=3){xs.push(v[i]);ys.push(v[i+1]);zs.push(v[i+2]);}
      let worst=0;
      for(let i=0;i<t.length;i+=3) {
        const [a,b,c]=t.slice(i,i+3).map(x=>3*x);
        if(Math.max(v[a+2],v[b+2],v[c+2])<1e-6) continue;
        const u=v[b]-v[a], m=v[b+1]-v[a+1], w=v[b+2]-v[a+2];
        const x=v[c]-v[a], y=v[c+1]-v[a+1], z=v[c+2]-v[a+2];
        const nz=u*y-m*x;
        worst=Math.max(worst,-nz/Math.hypot(m*z-w*y,w*x-u*z,nz));
      }
      return {name:p.name,worst,euler:v.length/3-edges.size+t.length/3, closed:[...edges.values()].every(n=>n===-1),
        bounds:[...[xs,ys,zs].flatMap(a=>[a.reduce((x,y)=>Math.min(x,y)),a.reduce((x,y)=>Math.max(x,y))])]};
    });
    result.push({width,parts,summary:r.summary});
  }
  console.log(JSON.stringify(result));
});
"""


@pytest.fixture(scope="module")
def casos():
    out = subprocess.check_output(["node", "--input-type=module", "-e", SCRIPT], cwd=ROOT, text=True)
    return json.loads(out)


@pytest.mark.spec("ROD-001", "ROD-002")
def test_rodillo_y_mango_son_cerrados(casos):
    for caso in casos:
        assert all(p["closed"] for p in caso["parts"]), caso["width"]
        assert caso["summary"]["bore"] == pytest.approx(8.4)
        assert caso["summary"]["repeats"] == 2
        assert caso["summary"]["logoWidth"] == pytest.approx(min(caso["width"] * 0.86, caso["summary"]["arc"] * 0.86, caso["width"]-2*(1.1*caso["summary"]["relief"]+0.6)))


@pytest.mark.spec("ROD-002")
def test_largo_adapta_la_horquilla_y_no_la_empunadura(casos):
    for caso in casos:
        width = caso["width"]
        parts = {p["name"]: p for p in caso["parts"]}
        span = lambda name, axis: parts[name]["bounds"][axis * 2 + 1] - parts[name]["bounds"][axis * 2]
        assert len(parts) == 2
        assert span("rodillo_logo", 2) == pytest.approx(width)
        assert span("mango_encastrable", 0) == pytest.approx(width + 9.1)
        assert span("mango_encastrable", 1) == pytest.approx(155)
        assert parts["mango_encastrable"]["euler"] == 2
        assert parts["rodillo_logo"]["euler"] == 0
        for part in parts.values():
            assert part["bounds"][4] == pytest.approx(0)
            assert min(part["bounds"][:4]) >= 0 and max(part["bounds"][:4]) <= 180
            assert part["worst"] <= math.sqrt(0.5), part
