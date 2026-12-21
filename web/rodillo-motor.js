// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
import { earcut } from "./logo-motor.js";
const TAU = Math.PI * 2;
const clamp = x => Math.max(0, Math.min(1, x));

// Muestrear dentro de la imagen original, antes de centrarla en el rodillo.
function maskFromImage(data, width, height, invert = false) {
  const corners = [0, width - 1, width * (height - 1), width * height - 1];
  const bg = [0,1,2,3].map(c => corners.reduce((s,i) => s + data[4*i+c], 0) / 4);
  const field = new Float32Array(width * height);
  for (let i = 0; i < field.length; i++) {
    const k = i * 4;
    const difference = Math.hypot(data[k]-bg[0], data[k+1]-bg[1], data[k+2]-bg[2]);
    const ink = data[k+3] / 255 * (bg[3] < 128 ? 1 : clamp((difference - 28) / 160));
    field[i] = invert ? 1 - ink : ink;
  }
  // Filtro separable para conservar cobertura fraccionaria en las curvas.
  const tmp = new Float32Array(field.length);
  for (let i = 0; i < field.length; i++) {
    const x = i % width;
    tmp[i] = (field[x ? i-1 : i] + 2*field[i] + field[x+1 < width ? i+1 : i]) / 4;
  }
  for (let i = 0; i < field.length; i++) {
    field[i] = ((tmp[i-width] ?? tmp[i]) + 2*tmp[i] + (tmp[i+width] ?? tmp[i])) / 4;
  }
  // Descontar el margen vacío simétrico al calcular cuánto se puede ampliar.
  let spanX=0, spanY=0;
  for (let i=0; i<field.length; i++) if (field[i]>=0.5) {
    spanX=Math.max(spanX, Math.abs(2*(i%width)+1-width)+1);
    spanY=Math.max(spanY, Math.abs(2*Math.floor(i/width)+1-height)+1);
  }
  return {data:field, width, height, spanX, spanY};
}

function layout(mask, {width=34, diameter=56, relief=1.2, repeats=1, bore=8.4, logoPercent=100}) {
  const arc = Math.PI * (diameter + 2*relief) / repeats;
  const usable = width-2*(1.1*relief+0.6);
  const original = Math.min(0.86*width/mask.width, usable/mask.width, 0.86*arc/mask.height);
  const limit = Math.min(usable/(mask.spanX || mask.width), (arc-2)/(mask.spanY || mask.height));
  const maxPercent = Math.max(100, Math.floor(100*limit/original));
  const percent = Math.min(maxPercent,Math.max(10,logoPercent));
  const scale = original*percent/100;
  return {width, diameter, relief, repeats, bore, arc, percent, maxPercent,
    logoWidth:mask.width*scale, logoHeight:mask.height*scale};
}

function roller(mask, opts = {}) {
  const {width,diameter,relief,repeats,bore,arc,logoWidth,logoHeight} = layout(mask, opts);
  const radius = diameter/2, tip = radius+relief;
  const nx = Math.ceil(width / 0.18), per = Math.ceil(arc / 0.18), nt = per*repeats;
  const v = [], t = [], outline = [];
  const vertex = (x,j,r) => {
    const a = Math.PI + (j/per - 0.5)*TAU/repeats;
    // En la cama Z = ancho/2 - x. Desplazar sólo la raíz del dibujo
    // deja una rampa autoportante sin alterar la cara que transfiere tinta.
    if (r===radius && Math.abs(x)<width/2) x += 1.1*relief;
    v.push(x,r*Math.cos(a),tip+r*Math.sin(a));
    return v.length/3-1;
  };
  const xAt = i => width*(i/nx-0.5);
  // El frente se ve en espejo. El arco se mide a la altura de contacto con el papel.
  function sample(i,j) {
    const u = 0.5 - xAt(i)/logoWidth, w = 0.5 + (j%per/per-0.5)*arc/logoHeight;
    if (u<0 || u>=1 || w<0 || w>=1) return 0;
    const x = u*(mask.width-1), y = w*(mask.height-1);
    const k = Math.floor(y)*mask.width+Math.floor(x);
    const dx = x%1, dy = y%1, d = mask.data;
    return (1-dy)*((1-dx)*d[k]+dx*d[k+1]) + dy*((1-dx)*d[k+mask.width]+dx*d[k+mask.width+1]);
  }

  // En tramos lisos alcanza con los extremos. Conservar la grilla completa
  // junto a cada cruce de nivel, también en las dos filas vecinas.
  const rows = [];
  for (let j=0; j<per; j++) {
    const row = new Float32Array(nx+1);
    for (let i=0; i<=nx; i++) row[i] = sample(i,j);
    rows.push(row);
  }
  function ring(j) {
    const row = rows[j%per], prev = rows[(j+per-1)%per], next = rows[(j+1)%per];
    const points = [];
    for (let i=0; i<=nx; i++) {
      const raised = row[i]>=0.5;
      if (i && i<nx && [prev,row,next].every(r =>
        (r[i-1]>=0.5)===raised && (r[i]>=0.5)===raised && (r[i+1]>=0.5)===raised)) continue;
      const x = xAt(i);
      points.push({i,j,x,raised,value:row[i],id:vertex(x,j,raised ? tip : radius)});
    }
    return {points,left:vertex(-width/2,j,bore/2),right:vertex(width/2,j,bore/2)};
  }

  // Vectorizar cada triángulo atravesado por el contorno. Ambos lados
  // comparten el mismo corte y se unen con una rampa inclinada.
  const cuts = new Map();
  function cut(a,b) {
    const key = Math.min(a.id,b.id)*1e7+Math.max(a.id,b.id);
    if (cuts.has(key)) return cuts.get(key);
    const f = Math.max(0.04, Math.min(0.96,(0.5-a.value)/(b.value-a.value)));
    const x = a.x+(b.x-a.x)*f, j = a.j+(b.j-a.j)*f;
    const point = {low:vertex(x,j,radius),high:vertex(x,j,tip),x:-x,y:(j-per/2)*arc/per};
    cuts.set(key,point);
    return point;
  }
  function triangle(a,b,c) {
    if (a.raised===b.raised && b.raised===c.raised) {
      t.push(a.id,b.id,c.id);
      return;
    }
    if (a.raised===b.raised) [a,b,c]=[c,a,b];
    else if (a.raised===c.raised) [a,b,c]=[b,c,a];
    const p=cut(a,b), q=cut(a,c);
    const one=a.raised?'high':'low', other=a.raised?'low':'high';
    t.push(a.id,p[one],q[one], p[other],b.id,c.id, p[other],c.id,q[other],
      q[one],p[one],p[other], q[one],p[other],q[other]);
    outline.push(a.raised ? [p,q] : [q,p]);
    if (outline.length>120000) throw new Error("Demasiados detalles. Probá con un logo más simple.");
  }
  const first=ring(0);
  let last=first;
  for (let j=1; j<=nt; j++) {
    const current=j===nt ? first : ring(j);
    const a=last.points, b=current.points;
    let i=0, k=0;
    while (i+1<a.length || k+1<b.length) {
      if ((a[i+1]?.i ?? Infinity) <= (b[k+1]?.i ?? Infinity)) {
        triangle(a[i],b[k],a[i+1]); i++;
      } else {
        triangle(a[i],b[k],b[k+1]); k++;
      }
    }
    const l=last.left, r=last.right, L=current.left, R=current.right;
    t.push(l,r,R,l,R,L, a[0].id,L,b[0].id,a[0].id,l,L,
      a[i].id,b[k].id,R,a[i].id,R,r);
    last=current;
  }
  if (!outline.length) throw new Error("No encontramos un dibujo separado del fondo.");
  return {v,t,outline};
}

// Una sola extrusión plana con dos pivotes unidos por sus propios bordes.
// Coordenadas de impresión: X cruza la horquilla, Y apunta al puño, Z es espesor.
function handle(width) {
  const gap = width/2 + 0.55, outside = gap + 4, h = 12;
  const right = [[gap, -5], [gap+1,-6], [outside-1,-6], [outside,-5],
    [outside,59], [outside-3,62], [15,62], [11,66], [10,75], [12,98], [12,137]];
  for (let i=1; i<=12; i++) {
    const a = i*Math.PI/24;
    right.push([12*Math.cos(a),137+12*Math.sin(a)]);
  }
  const path = [...right, ...right.slice(0,-1).reverse().map(([x,y])=>[-x,y]),
    [-gap,48],[-gap+4,52],[gap-4,52],[gap,48]];
  const v=[], t=[], n=path.length;
  const add = (x,y,z) => v.push(x,y,z)/3-1;
  for (const z of [0,h]) for (const [x,y] of path) add(x,y,z);
  const faces = earcut(path.flat(),[],2);
  for (let i=0; i<faces.length; i+=3) {
    const [a,b,c] = faces.slice(i,i+3);
    t.push(a,c,b,a+n,b+n,c+n);
  }
  for (let a=0; a<n; a++) {
    const b=(a+1)%n;
    if (Math.abs(path[a][0])===gap && path[a][0]===path[b][0]) {
      pivot([a,b,b+n,a+n],Math.sign(path[a][0]));
    } else t.push(a,b,b+n,a,b+n,a+n);
  }

  function pivot(wall,side) {
    const r=3.85, depth=3.15, x=side*gap;
    // La cara inferior sube 1,1 mm por mm de vuelo. Arriba se conserva
    // el arco circular de apoyo, con 0,35 mm de juego radial.
    const bottom=2.65, start=Math.acos(bottom/r);
    const split=Math.acos((bottom-depth*1.1)/r);
    const base=[], end=[];
    for (let i=0; i<=48; i++) {
      const k=Math.min(i,48-i);
      const angle=k<=12 ? start+(split-start)*k/12 : split+(Math.PI-split)*(k-12)/12;
      const y=(i>24 ? -1 : 1)*r*Math.sin(angle);
      const z=h/2-r*Math.cos(angle);
      base.push(add(x,y,z));
      end.push(i===0 || i===48 ? base[i] : add(x-side*Math.min(depth,(z-h/2+bottom)/1.1),y,z));
    }
    // La normal de la pared interior apunta hacia el centro.
    function face(a,b,c) {
      if (side>0) t.push(a,c,b);
      else t.push(a,b,c);
    }
    const ids=wall.concat(base);
    const triangles=earcut(ids.flatMap(i=>[v[i*3+1],v[i*3+2]]),[4],2);
    for (let i=0; i<triangles.length; i+=3)
      face(ids[triangles[i]],ids[triangles[i+1]],ids[triangles[i+2]]);
    for (let i=0; i<48; i++) {
      const j=i+1;
      if (j<48) face(base[i],base[j],end[j]);
      if (i) face(base[i],end[j],end[i]);
    }
    // Dos tapas planas comparten la arista del chaflán.
    for (const loop of [end.slice(12,37),end.slice(36).concat(end.slice(0,13))])
      for (let i=1; i<loop.length-1; i++) face(loop[0],loop[i],loop[i+1]);
  }
  return {v,t};
}

function rotate(mesh,fn) {
  const v=[];
  for (let i=0; i<mesh.v.length; i+=3) v.push(...fn(mesh.v[i],mesh.v[i+1],mesh.v[i+2]));
  return {v,t:mesh.t};
}

function build(mask, opts = {}) {
  const summary=layout(mask,opts);
  const {width,diameter,relief}=summary;
  const parts=[{name:"rodillo_logo",ext:1,mesh:roller(mask,opts),role:"roller"}];
  if (opts.handle!==false) {
    const mesh=rotate(handle(width),(x,y,z)=>[x,6-z,y+diameter/2+relief]);
    parts.push({name:"mango_encastrable",ext:1,mesh,role:"handle"});
  }
  return {parts,summary};
}

// De pie sobre la corona plana. El rodillo ocupa el espacio al lado del puño.
// En la cama de 180 mm quedan al menos 6 mm entre las dos piezas.
function printParts({parts,summary}) {
  const {width,diameter,relief}=summary;
  const tip=diameter/2+relief;
  const center=parts.length===1 ? 90 : 80;
  return parts.map(p=>({...p,mesh:p.role==="roller"
    ? rotate(p.mesh,(x,y,z)=>[parts.length===1 ? 90+z-tip : 140+z-tip,parts.length===1 ? 90+y : 132+y,width/2-x])
    : rotate(p.mesh,(x,y,z)=>[center+x,18+z-tip,6-y])}));
}

function volume(mesh) {
  let sum = 0; const { v, t } = mesh;
  for (let i = 0; i < t.length; i += 3) { const a=t[i]*3,b=t[i+1]*3,c=t[i+2]*3;
    sum += v[a]*(v[b+1]*v[c+2]-v[b+2]*v[c+1])-v[a+1]*(v[b]*v[c+2]-v[b+2]*v[c])+v[a+2]*(v[b]*v[c+1]-v[b+1]*v[c]);
  }
  return Math.abs(sum / 6);
}

export { layout, maskFromImage, roller, build, volume, handle, printParts };
