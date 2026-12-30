// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// Motor de "Llavero desde tu logo": todo en el navegador, sin Pyodide.
// Logo redondo tipo sticker → paleta (k-means) → aro original afuera → grilla de 0,1 mm por
// color (sin manchitas sueltas) → un campo suave por color → contornos interpolados (marching
// squares sobre el campo, no escalones) → simplificados → earcut → extrusión → 3MF / STL.
// El disco y el agujero salen de círculos exactos. Así el slicer recibe curvas lisas, con
// pocos vértices, y no hace retracciones por cada escalón de la grilla.
// El frente va arriba y el dorso contra la cama, espejado para que se lea al dar vuelta.

/* earcut 2.2.4 — ISC License — Copyright (c) 2016, Mapbox (https://github.com/mapbox/earcut).
   Permission to use, copy, modify, and/or distribute this software for any purpose with or without
   fee is hereby granted, provided that the above copyright notice and this permission notice appear
   in all copies. THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES. */
const earcut = (function () {
'use strict';

function earcut(data, holeIndices, dim) {

    dim = dim || 2;

    var hasHoles = holeIndices && holeIndices.length,
        outerLen = hasHoles ? holeIndices[0] * dim : data.length,
        outerNode = linkedList(data, 0, outerLen, dim, true),
        triangles = [];

    if (!outerNode || outerNode.next === outerNode.prev) return triangles;

    var minX, minY, maxX, maxY, x, y, invSize;

    if (hasHoles) outerNode = eliminateHoles(data, holeIndices, outerNode, dim);

    // if the shape is not too simple, we'll use z-order curve hash later; calculate polygon bbox
    if (data.length > 80 * dim) {
        minX = maxX = data[0];
        minY = maxY = data[1];

        for (var i = dim; i < outerLen; i += dim) {
            x = data[i];
            y = data[i + 1];
            if (x < minX) minX = x;
            if (y < minY) minY = y;
            if (x > maxX) maxX = x;
            if (y > maxY) maxY = y;
        }

        // minX, minY and invSize are later used to transform coords into integers for z-order calculation
        invSize = Math.max(maxX - minX, maxY - minY);
        invSize = invSize !== 0 ? 32767 / invSize : 0;
    }

    earcutLinked(outerNode, triangles, dim, minX, minY, invSize, 0);

    return triangles;
}

// create a circular doubly linked list from polygon points in the specified winding order
function linkedList(data, start, end, dim, clockwise) {
    var i, last;

    if (clockwise === (signedArea(data, start, end, dim) > 0)) {
        for (i = start; i < end; i += dim) last = insertNode(i, data[i], data[i + 1], last);
    } else {
        for (i = end - dim; i >= start; i -= dim) last = insertNode(i, data[i], data[i + 1], last);
    }

    if (last && equals(last, last.next)) {
        removeNode(last);
        last = last.next;
    }

    return last;
}

// eliminate colinear or duplicate points
function filterPoints(start, end) {
    if (!start) return start;
    if (!end) end = start;

    var p = start,
        again;
    do {
        again = false;

        if (!p.steiner && (equals(p, p.next) || area(p.prev, p, p.next) === 0)) {
            removeNode(p);
            p = end = p.prev;
            if (p === p.next) break;
            again = true;

        } else {
            p = p.next;
        }
    } while (again || p !== end);

    return end;
}

// main ear slicing loop which triangulates a polygon (given as a linked list)
function earcutLinked(ear, triangles, dim, minX, minY, invSize, pass) {
    if (!ear) return;

    // interlink polygon nodes in z-order
    if (!pass && invSize) indexCurve(ear, minX, minY, invSize);

    var stop = ear,
        prev, next;

    // iterate through ears, slicing them one by one
    while (ear.prev !== ear.next) {
        prev = ear.prev;
        next = ear.next;

        if (invSize ? isEarHashed(ear, minX, minY, invSize) : isEar(ear)) {
            // cut off the triangle
            triangles.push(prev.i / dim | 0);
            triangles.push(ear.i / dim | 0);
            triangles.push(next.i / dim | 0);

            removeNode(ear);

            // skipping the next vertex leads to less sliver triangles
            ear = next.next;
            stop = next.next;

            continue;
        }

        ear = next;

        // if we looped through the whole remaining polygon and can't find any more ears
        if (ear === stop) {
            // try filtering points and slicing again
            if (!pass) {
                earcutLinked(filterPoints(ear), triangles, dim, minX, minY, invSize, 1);

            // if this didn't work, try curing all small self-intersections locally
            } else if (pass === 1) {
                ear = cureLocalIntersections(filterPoints(ear), triangles, dim);
                earcutLinked(ear, triangles, dim, minX, minY, invSize, 2);

            // as a last resort, try splitting the remaining polygon into two
            } else if (pass === 2) {
                splitEarcut(ear, triangles, dim, minX, minY, invSize);
            }

            break;
        }
    }
}

// check whether a polygon node forms a valid ear with adjacent nodes
function isEar(ear) {
    var a = ear.prev,
        b = ear,
        c = ear.next;

    if (area(a, b, c) >= 0) return false; // reflex, can't be an ear

    // now make sure we don't have other points inside the potential ear
    var ax = a.x, bx = b.x, cx = c.x, ay = a.y, by = b.y, cy = c.y;

    // triangle bbox; min & max are calculated like this for speed
    var x0 = ax < bx ? (ax < cx ? ax : cx) : (bx < cx ? bx : cx),
        y0 = ay < by ? (ay < cy ? ay : cy) : (by < cy ? by : cy),
        x1 = ax > bx ? (ax > cx ? ax : cx) : (bx > cx ? bx : cx),
        y1 = ay > by ? (ay > cy ? ay : cy) : (by > cy ? by : cy);

    var p = c.next;
    while (p !== a) {
        if (p.x >= x0 && p.x <= x1 && p.y >= y0 && p.y <= y1 &&
            pointInTriangle(ax, ay, bx, by, cx, cy, p.x, p.y) &&
            area(p.prev, p, p.next) >= 0) return false;
        p = p.next;
    }

    return true;
}

function isEarHashed(ear, minX, minY, invSize) {
    var a = ear.prev,
        b = ear,
        c = ear.next;

    if (area(a, b, c) >= 0) return false; // reflex, can't be an ear

    var ax = a.x, bx = b.x, cx = c.x, ay = a.y, by = b.y, cy = c.y;

    // triangle bbox; min & max are calculated like this for speed
    var x0 = ax < bx ? (ax < cx ? ax : cx) : (bx < cx ? bx : cx),
        y0 = ay < by ? (ay < cy ? ay : cy) : (by < cy ? by : cy),
        x1 = ax > bx ? (ax > cx ? ax : cx) : (bx > cx ? bx : cx),
        y1 = ay > by ? (ay > cy ? ay : cy) : (by > cy ? by : cy);

    // z-order range for the current triangle bbox;
    var minZ = zOrder(x0, y0, minX, minY, invSize),
        maxZ = zOrder(x1, y1, minX, minY, invSize);

    var p = ear.prevZ,
        n = ear.nextZ;

    // look for points inside the triangle in both directions
    while (p && p.z >= minZ && n && n.z <= maxZ) {
        if (p.x >= x0 && p.x <= x1 && p.y >= y0 && p.y <= y1 && p !== a && p !== c &&
            pointInTriangle(ax, ay, bx, by, cx, cy, p.x, p.y) && area(p.prev, p, p.next) >= 0) return false;
        p = p.prevZ;

        if (n.x >= x0 && n.x <= x1 && n.y >= y0 && n.y <= y1 && n !== a && n !== c &&
            pointInTriangle(ax, ay, bx, by, cx, cy, n.x, n.y) && area(n.prev, n, n.next) >= 0) return false;
        n = n.nextZ;
    }

    // look for remaining points in decreasing z-order
    while (p && p.z >= minZ) {
        if (p.x >= x0 && p.x <= x1 && p.y >= y0 && p.y <= y1 && p !== a && p !== c &&
            pointInTriangle(ax, ay, bx, by, cx, cy, p.x, p.y) && area(p.prev, p, p.next) >= 0) return false;
        p = p.prevZ;
    }

    // look for remaining points in increasing z-order
    while (n && n.z <= maxZ) {
        if (n.x >= x0 && n.x <= x1 && n.y >= y0 && n.y <= y1 && n !== a && n !== c &&
            pointInTriangle(ax, ay, bx, by, cx, cy, n.x, n.y) && area(n.prev, n, n.next) >= 0) return false;
        n = n.nextZ;
    }

    return true;
}

// go through all polygon nodes and cure small local self-intersections
function cureLocalIntersections(start, triangles, dim) {
    var p = start;
    do {
        var a = p.prev,
            b = p.next.next;

        if (!equals(a, b) && intersects(a, p, p.next, b) && locallyInside(a, b) && locallyInside(b, a)) {

            triangles.push(a.i / dim | 0);
            triangles.push(p.i / dim | 0);
            triangles.push(b.i / dim | 0);

            // remove two nodes involved
            removeNode(p);
            removeNode(p.next);

            p = start = b;
        }
        p = p.next;
    } while (p !== start);

    return filterPoints(p);
}

// try splitting polygon into two and triangulate them independently
function splitEarcut(start, triangles, dim, minX, minY, invSize) {
    // look for a valid diagonal that divides the polygon into two
    var a = start;
    do {
        var b = a.next.next;
        while (b !== a.prev) {
            if (a.i !== b.i && isValidDiagonal(a, b)) {
                // split the polygon in two by the diagonal
                var c = splitPolygon(a, b);

                // filter colinear points around the cuts
                a = filterPoints(a, a.next);
                c = filterPoints(c, c.next);

                // run earcut on each half
                earcutLinked(a, triangles, dim, minX, minY, invSize, 0);
                earcutLinked(c, triangles, dim, minX, minY, invSize, 0);
                return;
            }
            b = b.next;
        }
        a = a.next;
    } while (a !== start);
}

// link every hole into the outer loop, producing a single-ring polygon without holes
function eliminateHoles(data, holeIndices, outerNode, dim) {
    var queue = [],
        i, len, start, end, list;

    for (i = 0, len = holeIndices.length; i < len; i++) {
        start = holeIndices[i] * dim;
        end = i < len - 1 ? holeIndices[i + 1] * dim : data.length;
        list = linkedList(data, start, end, dim, false);
        if (list === list.next) list.steiner = true;
        queue.push(getLeftmost(list));
    }

    queue.sort(compareX);

    // process holes from left to right
    for (i = 0; i < queue.length; i++) {
        outerNode = eliminateHole(queue[i], outerNode);
    }

    return outerNode;
}

function compareX(a, b) {
    return a.x - b.x;
}

// find a bridge between vertices that connects hole with an outer ring and and link it
function eliminateHole(hole, outerNode) {
    var bridge = findHoleBridge(hole, outerNode);
    if (!bridge) {
        return outerNode;
    }

    var bridgeReverse = splitPolygon(bridge, hole);

    // filter collinear points around the cuts
    filterPoints(bridgeReverse, bridgeReverse.next);
    return filterPoints(bridge, bridge.next);
}

// David Eberly's algorithm for finding a bridge between hole and outer polygon
function findHoleBridge(hole, outerNode) {
    var p = outerNode,
        hx = hole.x,
        hy = hole.y,
        qx = -Infinity,
        m;

    // find a segment intersected by a ray from the hole's leftmost point to the left;
    // segment's endpoint with lesser x will be potential connection point
    do {
        if (hy <= p.y && hy >= p.next.y && p.next.y !== p.y) {
            var x = p.x + (hy - p.y) * (p.next.x - p.x) / (p.next.y - p.y);
            if (x <= hx && x > qx) {
                qx = x;
                m = p.x < p.next.x ? p : p.next;
                if (x === hx) return m; // hole touches outer segment; pick leftmost endpoint
            }
        }
        p = p.next;
    } while (p !== outerNode);

    if (!m) return null;

    // look for points inside the triangle of hole point, segment intersection and endpoint;
    // if there are no points found, we have a valid connection;
    // otherwise choose the point of the minimum angle with the ray as connection point

    var stop = m,
        mx = m.x,
        my = m.y,
        tanMin = Infinity,
        tan;

    p = m;

    do {
        if (hx >= p.x && p.x >= mx && hx !== p.x &&
                pointInTriangle(hy < my ? hx : qx, hy, mx, my, hy < my ? qx : hx, hy, p.x, p.y)) {

            tan = Math.abs(hy - p.y) / (hx - p.x); // tangential

            if (locallyInside(p, hole) &&
                (tan < tanMin || (tan === tanMin && (p.x > m.x || (p.x === m.x && sectorContainsSector(m, p)))))) {
                m = p;
                tanMin = tan;
            }
        }

        p = p.next;
    } while (p !== stop);

    return m;
}

// whether sector in vertex m contains sector in vertex p in the same coordinates
function sectorContainsSector(m, p) {
    return area(m.prev, m, p.prev) < 0 && area(p.next, m, m.next) < 0;
}

// interlink polygon nodes in z-order
function indexCurve(start, minX, minY, invSize) {
    var p = start;
    do {
        if (p.z === 0) p.z = zOrder(p.x, p.y, minX, minY, invSize);
        p.prevZ = p.prev;
        p.nextZ = p.next;
        p = p.next;
    } while (p !== start);

    p.prevZ.nextZ = null;
    p.prevZ = null;

    sortLinked(p);
}

// Simon Tatham's linked list merge sort algorithm
// http://www.chiark.greenend.org.uk/~sgtatham/algorithms/listsort.html
function sortLinked(list) {
    var i, p, q, e, tail, numMerges, pSize, qSize,
        inSize = 1;

    do {
        p = list;
        list = null;
        tail = null;
        numMerges = 0;

        while (p) {
            numMerges++;
            q = p;
            pSize = 0;
            for (i = 0; i < inSize; i++) {
                pSize++;
                q = q.nextZ;
                if (!q) break;
            }
            qSize = inSize;

            while (pSize > 0 || (qSize > 0 && q)) {

                if (pSize !== 0 && (qSize === 0 || !q || p.z <= q.z)) {
                    e = p;
                    p = p.nextZ;
                    pSize--;
                } else {
                    e = q;
                    q = q.nextZ;
                    qSize--;
                }

                if (tail) tail.nextZ = e;
                else list = e;

                e.prevZ = tail;
                tail = e;
            }

            p = q;
        }

        tail.nextZ = null;
        inSize *= 2;

    } while (numMerges > 1);

    return list;
}

// z-order of a point given coords and inverse of the longer side of data bbox
function zOrder(x, y, minX, minY, invSize) {
    // coords are transformed into non-negative 15-bit integer range
    x = (x - minX) * invSize | 0;
    y = (y - minY) * invSize | 0;

    x = (x | (x << 8)) & 0x00FF00FF;
    x = (x | (x << 4)) & 0x0F0F0F0F;
    x = (x | (x << 2)) & 0x33333333;
    x = (x | (x << 1)) & 0x55555555;

    y = (y | (y << 8)) & 0x00FF00FF;
    y = (y | (y << 4)) & 0x0F0F0F0F;
    y = (y | (y << 2)) & 0x33333333;
    y = (y | (y << 1)) & 0x55555555;

    return x | (y << 1);
}

// find the leftmost node of a polygon ring
function getLeftmost(start) {
    var p = start,
        leftmost = start;
    do {
        if (p.x < leftmost.x || (p.x === leftmost.x && p.y < leftmost.y)) leftmost = p;
        p = p.next;
    } while (p !== start);

    return leftmost;
}

// check if a point lies within a convex triangle
function pointInTriangle(ax, ay, bx, by, cx, cy, px, py) {
    return (cx - px) * (ay - py) >= (ax - px) * (cy - py) &&
           (ax - px) * (by - py) >= (bx - px) * (ay - py) &&
           (bx - px) * (cy - py) >= (cx - px) * (by - py);
}

// check if a diagonal between two polygon nodes is valid (lies in polygon interior)
function isValidDiagonal(a, b) {
    return a.next.i !== b.i && a.prev.i !== b.i && !intersectsPolygon(a, b) && // dones't intersect other edges
           (locallyInside(a, b) && locallyInside(b, a) && middleInside(a, b) && // locally visible
            (area(a.prev, a, b.prev) || area(a, b.prev, b)) || // does not create opposite-facing sectors
            equals(a, b) && area(a.prev, a, a.next) > 0 && area(b.prev, b, b.next) > 0); // special zero-length case
}

// signed area of a triangle
function area(p, q, r) {
    return (q.y - p.y) * (r.x - q.x) - (q.x - p.x) * (r.y - q.y);
}

// check if two points are equal
function equals(p1, p2) {
    return p1.x === p2.x && p1.y === p2.y;
}

// check if two segments intersect
function intersects(p1, q1, p2, q2) {
    var o1 = sign(area(p1, q1, p2));
    var o2 = sign(area(p1, q1, q2));
    var o3 = sign(area(p2, q2, p1));
    var o4 = sign(area(p2, q2, q1));

    if (o1 !== o2 && o3 !== o4) return true; // general case

    if (o1 === 0 && onSegment(p1, p2, q1)) return true; // p1, q1 and p2 are collinear and p2 lies on p1q1
    if (o2 === 0 && onSegment(p1, q2, q1)) return true; // p1, q1 and q2 are collinear and q2 lies on p1q1
    if (o3 === 0 && onSegment(p2, p1, q2)) return true; // p2, q2 and p1 are collinear and p1 lies on p2q2
    if (o4 === 0 && onSegment(p2, q1, q2)) return true; // p2, q2 and q1 are collinear and q1 lies on p2q2

    return false;
}

// for collinear points p, q, r, check if point q lies on segment pr
function onSegment(p, q, r) {
    return q.x <= Math.max(p.x, r.x) && q.x >= Math.min(p.x, r.x) && q.y <= Math.max(p.y, r.y) && q.y >= Math.min(p.y, r.y);
}

function sign(num) {
    return num > 0 ? 1 : num < 0 ? -1 : 0;
}

// check if a polygon diagonal intersects any polygon segments
function intersectsPolygon(a, b) {
    var p = a;
    do {
        if (p.i !== a.i && p.next.i !== a.i && p.i !== b.i && p.next.i !== b.i &&
                intersects(p, p.next, a, b)) return true;
        p = p.next;
    } while (p !== a);

    return false;
}

// check if a polygon diagonal is locally inside the polygon
function locallyInside(a, b) {
    return area(a.prev, a, a.next) < 0 ?
        area(a, b, a.next) >= 0 && area(a, a.prev, b) >= 0 :
        area(a, b, a.prev) < 0 || area(a, a.next, b) < 0;
}

// check if the middle point of a polygon diagonal is inside the polygon
function middleInside(a, b) {
    var p = a,
        inside = false,
        px = (a.x + b.x) / 2,
        py = (a.y + b.y) / 2;
    do {
        if (((p.y > py) !== (p.next.y > py)) && p.next.y !== p.y &&
                (px < (p.next.x - p.x) * (py - p.y) / (p.next.y - p.y) + p.x))
            inside = !inside;
        p = p.next;
    } while (p !== a);

    return inside;
}

// link two polygon vertices with a bridge; if the vertices belong to the same ring, it splits polygon into two;
// if one belongs to the outer ring and another to a hole, it merges it into a single ring
function splitPolygon(a, b) {
    var a2 = new Node(a.i, a.x, a.y),
        b2 = new Node(b.i, b.x, b.y),
        an = a.next,
        bp = b.prev;

    a.next = b;
    b.prev = a;

    a2.next = an;
    an.prev = a2;

    b2.next = a2;
    a2.prev = b2;

    bp.next = b2;
    b2.prev = bp;

    return b2;
}

// create a node and optionally link it with previous one (in a circular doubly linked list)
function insertNode(i, x, y, last) {
    var p = new Node(i, x, y);

    if (!last) {
        p.prev = p;
        p.next = p;

    } else {
        p.next = last.next;
        p.prev = last;
        last.next.prev = p;
        last.next = p;
    }
    return p;
}

function removeNode(p) {
    p.next.prev = p.prev;
    p.prev.next = p.next;

    if (p.prevZ) p.prevZ.nextZ = p.nextZ;
    if (p.nextZ) p.nextZ.prevZ = p.prevZ;
}

function Node(i, x, y) {
    // vertex index in coordinates array
    this.i = i;

    // vertex coordinates
    this.x = x;
    this.y = y;

    // previous and next vertex nodes in a polygon ring
    this.prev = null;
    this.next = null;

    // z-order curve value
    this.z = 0;

    // previous and next nodes in z-order
    this.prevZ = null;
    this.nextZ = null;

    // indicates whether this is a steiner point
    this.steiner = false;
}

// return a percentage difference between the polygon area and its triangulation area;
// used to verify correctness of triangulation
const _deviation = function (data, holeIndices, dim, triangles) {
    var hasHoles = holeIndices && holeIndices.length;
    var outerLen = hasHoles ? holeIndices[0] * dim : data.length;

    var polygonArea = Math.abs(signedArea(data, 0, outerLen, dim));
    if (hasHoles) {
        for (var i = 0, len = holeIndices.length; i < len; i++) {
            var start = holeIndices[i] * dim;
            var end = i < len - 1 ? holeIndices[i + 1] * dim : data.length;
            polygonArea -= Math.abs(signedArea(data, start, end, dim));
        }
    }

    var trianglesArea = 0;
    for (i = 0; i < triangles.length; i += 3) {
        var a = triangles[i] * dim;
        var b = triangles[i + 1] * dim;
        var c = triangles[i + 2] * dim;
        trianglesArea += Math.abs(
            (data[a] - data[c]) * (data[b + 1] - data[a + 1]) -
            (data[a] - data[b]) * (data[c + 1] - data[a + 1]));
    }

    return polygonArea === 0 && trianglesArea === 0 ? 0 :
        Math.abs((trianglesArea - polygonArea) / polygonArea);
};

function signedArea(data, start, end, dim) {
    var sum = 0;
    for (var i = start, j = end - dim; i < end; i += dim) {
        sum += (data[j] - data[i]) * (data[i + 1] + data[j + 1]);
        j = i;
    }
    return sum;
}

// turn a polygon in a multi-dimensional array form (e.g. as in GeoJSON) into a form Earcut accepts
const _flatten = function (data) {
    var dim = data[0][0].length,
        result = {vertices: [], holes: [], dimensions: dim},
        holeIndex = 0;

    for (var i = 0; i < data.length; i++) {
        for (var j = 0; j < data[i].length; j++) {
            for (var d = 0; d < dim; d++) result.vertices.push(data[i][j][d]);
        }
        if (i > 0) {
            holeIndex += data[i - 1].length;
            result.holes.push(holeIndex);
        }
    }
    return result;
};

return earcut;
})();

/* ---------------- fin de earcut ---------------- */

const SRC = 1600; // resolución de trabajo del logo (px): a 60 mm, 0,04 mm por píxel. La imagen se agranda
// suave (bilineal) y después se separa por color: el borde entre colores cae entre píxeles y sale liso, sin
// la escalerita de la foto (las letras en relieve quedan con su curva).

// ---------- 1. imagen -> cuadrado normalizado (sin deformar) ----------
// img: {width,height,data(RGBA)}; devuelve {rgb:Uint8Array(SRC*SRC*3), valid:Uint8Array}
// El dibujo se recorta por lo que no es fondo y se centra en un cuadrado con la MISMA escala en x
// y en y (antes se estiraba al cuadrado y un dibujo apaisado salía deformado). Lo que queda fuera
// de la imagen es blanco.
function colorFondo(img) {
  const { width: w, height: h, data } = img, acc = [0, 0, 0];
  let n = 0;
  const m = Math.max(1, Math.round(Math.min(w, h) * 0.01));
  for (const [x0, y0] of [[0, 0], [w - m, 0], [0, h - m], [w - m, h - m]])
    for (let y = y0; y < y0 + m; y++) for (let x = x0; x < x0 + m; x++) {
      const i = (y * w + x) * 4, a = data[i + 3] / 255;
      for (let c = 0; c < 3; c++) acc[c] += data[i + c] * a + 255 * (1 - a);
      n++;
    }
  return acc.map((v) => v / n);
}
function normalizeLogo(img, resample, plano = false) {
  const { width: w, height: h, data } = img;
  if (plano) {                                            // un dorso generado: entra entero, sin recortar
    const lado = Math.max(w, h), box = { x0: (w - lado) / 2, y0: (h - lado) / 2, lado };
    return aRgb(resample ? resample(box) : nearestResample(img, box));
  }
  const f = colorFondo(img);
  let x0 = w, x1 = -1, y0 = h, y1 = -1;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4, a = data[i + 3] / 255;
    const d = Math.abs(data[i] * a + 255 * (1 - a) - f[0]) + Math.abs(data[i + 1] * a + 255 * (1 - a) - f[1]) + Math.abs(data[i + 2] * a + 255 * (1 - a) - f[2]);
    if (d > 90) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  }
  if (x1 - x0 < w * 0.1 || y1 - y0 < h * 0.1) { x0 = 0; y0 = 0; x1 = w - 1; y1 = h - 1; }
  // cuadrado del lado más largo, con un margen de 2 % para que el fondo rodee al dibujo
  const lado = Math.max(x1 - x0 + 1, y1 - y0 + 1) * 1.04;
  const cx = (x0 + x1 + 1) / 2, cy = (y0 + y1 + 1) / 2;
  const box = { x0: cx - lado / 2, y0: cy - lado / 2, lado };
  // resample(box) -> RGBA SRC*SRC (en navegador lo hace un canvas con suavizado). Lo que cae fuera de
  // la imagen (el margen, o un dibujo que llega al borde) es del color del fondo de la imagen: con un
  // fondo negro no aparece un borde blanco que no está en el dibujo
  return aRgb(resample ? resample(box) : nearestResample(img, box), f);
}
function aRgb(sq, fondo = [255, 255, 255]) {
  const rgb = new Uint8Array(SRC * SRC * 3), valid = new Uint8Array(SRC * SRC).fill(1);
  for (let k = 0; k < SRC * SRC; k++) {
    const i = k * 4, a = sq[i + 3] / 255;
    rgb[k * 3] = sq[i] * a + fondo[0] * (1 - a);
    rgb[k * 3 + 1] = sq[i + 1] * a + fondo[1] * (1 - a);
    rgb[k * 3 + 2] = sq[i + 2] * a + fondo[2] * (1 - a);
  }
  return { rgb, valid };
}
function nearestResample(img, b) {
  const out = new Uint8ClampedArray(SRC * SRC * 4);
  for (let y = 0; y < SRC; y++) for (let x = 0; x < SRC; x++) {
    const sx = Math.floor(b.x0 + (x + 0.5) * b.lado / SRC), sy = Math.floor(b.y0 + (y + 0.5) * b.lado / SRC);
    const di = (y * SRC + x) * 4;
    if (sx < 0 || sy < 0 || sx >= img.width || sy >= img.height) { out[di] = out[di + 1] = out[di + 2] = 255; out[di + 3] = 0; continue; }
    const si = (sy * img.width + sx) * 4;
    for (let j = 0; j < 4; j++) out[di + j] = img.data[si + j];
  }
  return out;
}

// ---------- 2. paleta común (k-means) ----------
function kmeans(logos, k) {
  const pts = [];
  for (const L of logos) for (let i = 0; i < SRC * SRC; i += 7) if (L.valid[i]) pts.push(L.rgb[i * 3], L.rgb[i * 3 + 1], L.rgb[i * 3 + 2]);
  const n = pts.length / 3;
  const d2 = (i, c) => { const a = pts[i * 3] - c[0], b = pts[i * 3 + 1] - c[1], e = pts[i * 3 + 2] - c[2]; return a * a + b * b + e * e; };
  // inicio: el más oscuro y luego puntos más lejanos
  let best = 0, bs = 1e9;
  for (let i = 0; i < n; i++) { const s = pts[i * 3] + pts[i * 3 + 1] + pts[i * 3 + 2]; if (s < bs) { bs = s; best = i; } }
  const C = [[pts[best * 3], pts[best * 3 + 1], pts[best * 3 + 2]]];
  while (C.length < k) {
    let far = 0, fd = -1;
    for (let i = 0; i < n; i++) { let m = 1e18; for (const c of C) m = Math.min(m, d2(i, c)); if (m > fd) { fd = m; far = i; } }
    C.push([pts[far * 3], pts[far * 3 + 1], pts[far * 3 + 2]]);
  }
  for (let it = 0; it < 15; it++) {
    const S = C.map(() => [0, 0, 0, 0]);
    for (let i = 0; i < n; i++) { let bj = 0, bd = 1e18; for (let j = 0; j < k; j++) { const d = d2(i, C[j]); if (d < bd) { bd = d; bj = j; } } const s = S[bj]; s[0] += pts[i * 3]; s[1] += pts[i * 3 + 1]; s[2] += pts[i * 3 + 2]; s[3]++; }
    for (let j = 0; j < k; j++) if (S[j][3]) C[j] = [S[j][0] / S[j][3], S[j][1] / S[j][3], S[j][2] / S[j][3]];
  }
  return C.map(c => c.map(Math.round));
}

// Los colores que son la mezcla de otros dos (el gris del borde suavizado entre negro y blanco)
// y ocupan poco no son colores del dibujo: se sacan, si no salen manchitas de otro filamento.
function limpiarPaleta(logos, pal) {
  pal = pal.slice();
  for (;;) {
    if (pal.length <= 2) return pal;
    const cnt = pal.map(() => 0); let n = 0;
    for (const L of logos) for (let i = 0; i < SRC * SRC; i += 5) {
      let bj = 0, bd = 1e18;
      for (let j = 0; j < pal.length; j++) { const a = L.rgb[i * 3] - pal[j][0], b = L.rgb[i * 3 + 1] - pal[j][1], c = L.rgb[i * 3 + 2] - pal[j][2]; const d = a * a + b * b + c * c; if (d < bd) { bd = d; bj = j; } }
      cnt[bj]++; n++;
    }
    let peor = -1, ps = 1;
    // repetidos (dos grupos casi del mismo color) o casi sin uso (ruido del JPG): afuera el menor
    for (let a = 0; a < pal.length; a++) for (let c = 0; c < pal.length; c++) {
      if (a === c) continue;
      const share = cnt[c] / n, d = Math.hypot(pal[a][0] - pal[c][0], pal[a][1] - pal[c][1], pal[a][2] - pal[c][2]);
      if (((d < 24 && cnt[c] <= cnt[a]) || share < 0.012) && share < ps) { peor = c; ps = share; }
    }
    if (peor >= 0) { pal.splice(peor, 1); continue; }
    for (let c = 0; c < pal.length; c++) {
      const share = cnt[c] / n;
      if (share > 0.12 || share >= ps) continue;
      for (let a = 0; a < pal.length && peor !== c; a++) for (let b = a + 1; b < pal.length; b++) {
        if (a === c || b === c) continue;
        const A = pal[a], B = pal[b], C = pal[c];
        const ab = [0, 1, 2].map((q) => B[q] - A[q]), L2 = ab.reduce((s, v) => s + v * v, 0) || 1;
        const t = [0, 1, 2].reduce((s, q) => s + (C[q] - A[q]) * ab[q], 0) / L2;
        if (t < 0.08 || t > 0.92) continue;
        const d = Math.hypot(...[0, 1, 2].map((q) => A[q] + t * ab[q] - C[q]));
        if (d < 32) { peor = c; ps = share; break; }
      }
    }
    if (peor < 0) return pal;
    pal.splice(peor, 1);
  }
}

// Un "color" que en toda la imagen no tiene cuerpo (casi ningún píxel rodeado por los de su color en un
// radio de 2) es el halo del JPG o del suavizado alrededor de otro color, no un color del dibujo: se saca.
// Cualquier zona imprimible (0,3 mm = 5 píxeles de ancho) tiene cuerpo y queda.
function sinHalos(logos, pal) {
  for (;;) {
    if (pal.length <= 2) return pal;
    const labs = logos.map((L) => labelize(L, pal));
    const tot = pal.map(() => 0), cuerpo = pal.map(() => 0);
    for (const lab of labs) for (let y = 2; y < SRC - 2; y++) for (let x = 2; x < SRC - 2; x++) {
      const i = y * SRC + x, v = lab[i]; if (v < 0) continue;
      tot[v]++;
      let ok = true;
      for (let dy = -2; dy <= 2 && ok; dy += 2) for (let dx = -2; dx <= 2; dx += 2) if (lab[i + dy * SRC + dx] !== v) { ok = false; break; }
      if (ok) cuerpo[v]++;
    }
    const n = tot.reduce((a, b) => a + b, 0);
    let peor = -1, pf = 1;
    pal.forEach((_, c) => { const f = cuerpo[c] / Math.max(1, tot[c]); if (tot[c] / n < 0.08 && f < 0.1 && f < pf) { peor = c; pf = f; } });
    if (peor < 0) return pal;
    pal = pal.filter((_, c) => c !== peor);
  }
}

function labelize(L, pal) {
  const lab = new Int8Array(SRC * SRC).fill(-1);
  for (let i = 0; i < SRC * SRC; i++) {
    if (!L.valid[i]) continue;
    let bj = 0, bd = 1e18;
    for (let j = 0; j < pal.length; j++) { const a = L.rgb[i * 3] - pal[j][0], b = L.rgb[i * 3 + 1] - pal[j][1], c = L.rgb[i * 3 + 2] - pal[j][2]; const d = a * a + b * b + c * c; if (d < bd) { bd = d; bj = j; } }
    lab[i] = bj;
  }
  return sinPuntos(lab, SRC, SRC, pal.length);
}
// Saca solo los píxeles sueltos (ruido del JPG, antialias): un píxel cambia al color mayoritario
// de sus 8 vecinos únicamente si casi ninguno es de su color. A diferencia de un filtro de moda,
// no cierra los huecos de 1 o 2 píxeles entre letras ni adentro de una "A".
function sinPuntos(lab, W, H, k) {
  const out = new Int8Array(lab.length); const cnt = new Int32Array(k);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = y * W + x, v0 = lab[i]; if (v0 < 0) { out[i] = -1; continue; }
    cnt.fill(0);
    let n = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      if (!dx && !dy) continue;
      const yy = y + dy, xx = x + dx; if (yy < 0 || xx < 0 || yy >= H || xx >= W) continue;
      const v = lab[yy * W + xx]; if (v >= 0) { cnt[v]++; n++; }
    }
    let b = v0;
    if (cnt[v0] <= 1 && n >= 5) { let bc = -1; for (let j = 0; j < k; j++) if (cnt[j] > bc) { bc = cnt[j]; b = j; } }
    out[i] = b;
  }
  return out;
}
function modeFilter(lab, W, H, k) {
  const out = new Int8Array(lab.length); const cnt = new Int32Array(k);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = y * W + x; if (lab[i] < 0) { out[i] = -1; continue; }
    cnt.fill(0);
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const yy = y + dy, xx = x + dx; if (yy < 0 || xx < 0 || yy >= H || xx >= W) continue;
      const v = lab[yy * W + xx]; if (v >= 0) cnt[v]++;
    }
    let b = lab[i], bc = cnt[b];
    for (let j = 0; j < k; j++) if (cnt[j] > bc) { bc = cnt[j]; b = j; }
    out[i] = b;
  }
  return out;
}

// ---------- 3. detectar el aro original y el color de fondo ----------
function analyzeRing(lab, dark) {
  const c = (SRC - 1) / 2, R = c, A = 360;
  const raw = new Float64Array(A);
  for (let a = 0; a < A; a++) {
    const ca = Math.cos(a * Math.PI / 180), sa = Math.sin(a * Math.PI / 180);
    let seenDark = false, run = 0, rin = 0.92;
    for (let r = 1; r > 0.7; r -= 0.002) {
      const x = Math.round(c + ca * r * R), y = Math.round(c - sa * r * R);
      const v = lab[y * SRC + x];
      if (v === dark) { seenDark = true; run = 0; }
      else if (seenDark && v >= 0) { run++; if (run >= 3) { rin = r - 0.006; break; } }
    }
    raw[a] = rin;
  }
  const table = new Float64Array(A);
  for (let a = 0; a < A; a++) { const w = []; for (let d = -4; d <= 4; d++) w.push(raw[(a + d + A) % A]); w.sort((p, q) => p - q); table[a] = w[4]; }
  const cnt = {};
  for (let a = 0; a < A; a++) {
    const ca = Math.cos(a * Math.PI / 180), sa = Math.sin(a * Math.PI / 180);
    for (let r = table[a] - 0.04; r < table[a]; r += 0.005) {
      const v = lab[Math.round(c - sa * r * R) * SRC + Math.round(c + ca * r * R)];
      if (v >= 0) cnt[v] = (cnt[v] || 0) + 1;
    }
  }
  let bg = 0, bc = -1; for (const k in cnt) if (cnt[k] > bc) { bc = cnt[k]; bg = +k; }
  // ¿es un sticker redondo? el color oscuro tiene que tocar el borde del círculo casi en todo el
  // contorno. Si no (un dibujo apaisado, un sticker con otra forma), el dibujo entero se encaja
  // adentro del disco, sin deformarlo y sin buscarle un aro que no tiene.
  let conAro = 0;
  for (let a = 0; a < A; a++) {
    const ca = Math.cos(a * Math.PI / 180), sa = Math.sin(a * Math.PI / 180);
    for (let r = 1; r > 0.9; r -= 0.004) {
      const v = lab[Math.round(c - sa * r * R) * SRC + Math.round(c + ca * r * R)];
      if (v === dark) { conAro++; break; }
    }
  }
  // (si el oscuro es el fondo mismo de la imagen —un dibujo sobre negro— no es un aro: no es redondo)
  const borde = bordeMayoria(lab);
  const redondo = conAro >= 0.85 * A && dark !== borde;
  if (redondo) return { table, bg, redondo };
  let rmax = 0.3;
  for (let y = 0; y < SRC; y++) for (let x = 0; x < SRC; x++) {
    const v = lab[y * SRC + x];
    if (v >= 0 && v !== borde) { const r = Math.hypot(x - c, y - c) / c; if (r > rmax) rmax = r; }
  }
  return { table: new Float64Array(A).fill(rmax * 1.02), bg: borde, redondo };
}
// el color que más aparece en el borde del cuadrado (el fondo de afuera del dibujo)
function bordeMayoria(lab) {
  const cnt = new Map();
  for (let i = 0; i < SRC; i++) for (const k of [i, (SRC - 1) * SRC + i, i * SRC, i * SRC + SRC - 1]) {
    const v = lab[k]; if (v >= 0) cnt.set(v, (cnt.get(v) || 0) + 1);
  }
  let b = 0, bc = -1; for (const [v, n] of cnt) if (n > bc) { bc = n; b = v; }
  return b;
}

// ---------- 3b. la silueta del dibujo (forma "contorno") ----------
// Afuera es el fondo que toca el borde de la imagen (relleno desde el borde); todo lo demás es la
// pieza, con los blancos de adentro de las letras incluidos. Además busca un agujero ya dibujado:
// un círculo del color de fondo, encerrado, en la parte de arriba (la argolla de un sticker).
function silueta(lab) {
  const n = SRC * SRC, fondo = bordeMayoria(lab);
  const fuera = new Uint8Array(n), pila = new Int32Array(n);
  let top = 0;
  const push = (k) => { if (!fuera[k] && lab[k] === fondo) { fuera[k] = 1; pila[top++] = k; } };
  for (let i = 0; i < SRC; i++) { push(i); push((SRC - 1) * SRC + i); push(i * SRC); push(i * SRC + SRC - 1); }
  while (top) {
    const k = pila[--top], x = k % SRC;
    if (x > 0) push(k - 1); if (x < SRC - 1) push(k + 1); if (k >= SRC) push(k - SRC); if (k < n - SRC) push(k + SRC);
  }
  let x0 = SRC, y0 = SRC, x1 = -1, y1 = -1;
  for (let k = 0; k < n; k++) if (!fuera[k]) { const x = k % SRC, y = (k - x) / SRC; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 < 0) { x0 = y0 = 0; x1 = y1 = SRC - 1; }
  const lado = Math.max(x1 - x0 + 1, y1 - y0 + 1);
  // agujero dibujado: componentes del color de fondo que no tocan el afuera
  const comp = new Uint8Array(n);
  let hole = null;
  for (let s0 = 0; s0 < n; s0++) {
    if (fuera[s0] || comp[s0] || lab[s0] !== fondo) continue;
    let a = 0, bx0 = SRC, by0 = SRC, bx1 = -1, by1 = -1, sx = 0, sy = 0;
    top = 0; pila[top++] = s0; comp[s0] = 1;
    while (top) {
      const k = pila[--top], x = k % SRC, y = (k - x) / SRC;
      a++; sx += x; sy += y;
      if (x < bx0) bx0 = x; if (x > bx1) bx1 = x; if (y < by0) by0 = y; if (y > by1) by1 = y;
      for (const q of [x > 0 ? k - 1 : -1, x < SRC - 1 ? k + 1 : -1, k - SRC, k + SRC])
        if (q >= 0 && q < n && !comp[q] && !fuera[q] && lab[q] === fondo) { comp[q] = 1; pila[top++] = q; }
    }
    const w = bx1 - bx0 + 1, h = by1 - by0 + 1, d = (w + h) / 2;
    const redondo = w / h > 0.75 && w / h < 1.33 && a / (Math.PI * w * h / 4) > 0.82;
    const cx = sx / a, cy = sy / a;
    if (!(redondo && d > 0.02 * lado && d < 0.2 * lado && cy < y0 + 0.4 * (y1 - y0 + 1)) || (hole && a <= hole.a)) continue;
    // tiene que estar pegado al borde de afuera, como la argolla de un sticker (la panza de una
    // "O" queda lejos del borde y no es un agujero)
    let cerca = 1e9;
    for (let t = 0; t < 32; t++) {
      const ux = Math.cos(t * Math.PI / 16), uy = Math.sin(t * Math.PI / 16);
      for (let r = d / 2; r < 3 * d; r += 0.5) {
        const X = Math.round(cx + ux * r), Y = Math.round(cy + uy * r);
        if (X < 0 || Y < 0 || X >= SRC || Y >= SRC || fuera[Y * SRC + X]) { cerca = Math.min(cerca, r - d / 2); break; }
      }
    }
    if (cerca <= 1.2 * d) hole = { x: cx, y: cy, r: d / 2, a };
  }
  return { fuera, fondo, bb: [x0, y0, x1, y1], hole };
}

// muestreo del contenido: q normalizado (1 = borde interno del aro original, por ángulo)
function sampler(lab, info) {
  const c = (SRC - 1) / 2, T = info.table, A = T.length;
  return function (qx, qy) {
    const r = Math.hypot(qx, qy);
    if (r >= 1) return info.bg;
    let ang = Math.atan2(qy, qx) * 180 / Math.PI; if (ang < 0) ang += 360;
    const i0 = Math.floor(ang) % A, f = ang - Math.floor(ang);
    const rin = T[i0] * (1 - f) + T[(i0 + 1) % A] * f;
    const x = Math.round(c + qx * rin * c), y = Math.round(c - qy * rin * c);
    if (x < 0 || y < 0 || x >= SRC || y >= SRC) return info.bg;
    const v = lab[y * SRC + x];
    return v < 0 ? info.bg : v;
  };
}

// ---------- 4. armar las grillas de color del llavero ----------
// p: {diam, outline, scale, hole:{on,d,rim,gap,down}, cell}
function holeGeom(p) {
  const R = p.diam / 2, hr = p.hole.d / 2;
  const hy = R - p.outline - p.hole.gap - p.hole.rim - hr - p.hole.down;
  return { x: 0, y: hy, r: hr, ro: hr + p.hole.rim };
}
function collides(p, sides, scales) {
  if (!p.hole.on) return false;
  const R = p.diam / 2, Rin = R - p.outline, H = holeGeom(p);
  const rr = H.ro + p.hole.gap, step = 0.08;
  for (let si = 0; si < sides.length; si++) {
    const s = sides[si], sc = scales[si];
    for (let y = H.y - rr; y <= H.y + rr; y += step) for (let x = -rr; x <= rr; x += step) {
      if (Math.hypot(x, y - H.y) > rr) continue;
      const v = s.sample((s.mirror ? -x : x) / (Rin * sc), y / (Rin * sc));
      if (v !== s.info.bg && v !== undefined) return true;
    }
  }
  return false;
}
// tamaño máximo del dibujo de una cara para que el agujero no lo toque
function autoScale(p, side) {
  for (let s = 1.0; s >= 0.6; s -= 0.005) if (!collides(p, [side], [s])) return Math.round(s * 1000) / 1000;
  return 0.6;
}

function buildGrids(p, sides, dark) {
  const R = p.diam / 2, Rin = R - p.outline, cell = p.cell;
  const N = Math.ceil(p.diam / cell) + 4;
  const org = -N * cell / 2;
  const H = holeGeom(p);
  const grids = sides.map(() => new Int8Array(N * N).fill(-1));
  const solid = new Uint8Array(N * N);
  // afueraD: distancia (mm) hacia afuera de la pieza (negativa adentro);
  // bandaD: distancia (mm) hacia adentro de la franja que va siempre del color oscuro
  const afueraD = new Float32Array(N * N), bandaD = new Float32Array(N * N);
  const hro = p.hole.on ? H.r : 0, hrim = p.hole.on ? H.ro : 0;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const x = org + (i + 0.5) * cell, y = org + (j + 0.5) * cell, k = j * N + i;
    const r = Math.hypot(x, y);
    const dh = Math.hypot(x - H.x, y - H.y);
    afueraD[k] = hro > 0 ? Math.max(r - R, hro - dh) : r - R;
    let bd = Math.min(r - Rin, R - r);
    if (hrim > 0) bd = Math.max(bd, Math.min(hrim - dh, dh - hro));
    bandaD[k] = bd;
    if (r > R) continue;
    if (p.hole.on && dh < H.r) continue;
    solid[k] = 1;
    const edge = r > Rin || (p.hole.on && dh < H.ro);
    sides.forEach((s, si) => {
      grids[si][k] = edge ? dark : s.sample((s.mirror ? -x : x) / (Rin * p.scales[si]), y / (Rin * p.scales[si]));
    });
  }
  // suavizado de bordes entre colores (mayoría ponderada) y sin manchitas sueltas: cada isla de
  // color de menos de ~0,6 mm² pasa al color que la rodea (cada una es una retracción más)
  const minCeldas = Math.max(3, Math.round(MANCHA_MM2 / (cell * cell)));
  const smooth = grids.map(g => sinManchas(sinPuntos(g, N, N, 8), N, minCeldas));
  // el color del dibujo en cualquier punto (mm), para medir cuánto de cada color cae en una celda
  const muestra = sides.map((s, si) => (x, y) => s.sample((s.mirror ? -x : x) / (Rin * p.scales[si]), y / (Rin * p.scales[si])));
  return { N, org, cell, grids: smooth, solid, hole: H, R, ro: p.hole.on ? H.r : 0, Rin, rim: p.hole.on ? H.ro : 0,
    afueraD, bandaD, forma: "circulo", ancho: 2 * R, alto: 2 * R, muestra };
}

// ---------- 4b. forma "contorno": la pieza sigue la silueta del dibujo ----------
// distancia euclídea exacta (Felzenszwalb) al conjunto marcado, en celdas, sobre una grilla N×N
function edt(marca, N) {
  const INF = 1e20, f = new Float64Array(N), d = new Float64Array(N), v = new Int32Array(N), z = new Float64Array(N + 1);
  const D = new Float64Array(N * N);
  const linea = (n) => {
    let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF;
    for (let q = 1; q < n; q++) {
      let s;
      for (;;) { const r = v[k]; s = ((f[q] + q * q) - (f[r] + r * r)) / (2 * q - 2 * r); if (s <= z[k]) { k--; if (k < 0) { k = 0; break; } } else break; }
      if (s <= z[k]) { v[0] = q; z[0] = -INF; z[1] = INF; k = 0; continue; }
      k++; v[k] = q; z[k] = s; z[k + 1] = INF;
    }
    k = 0;
    for (let q = 0; q < n; q++) { while (z[k + 1] < q) k++; const r = v[k]; d[q] = (q - r) * (q - r) + f[r]; }
  };
  for (let i = 0; i < N; i++) { for (let j = 0; j < N; j++) f[j] = marca[j * N + i] ? 0 : INF; linea(N); for (let j = 0; j < N; j++) D[j * N + i] = d[j]; }
  for (let j = 0; j < N; j++) { for (let i = 0; i < N; i++) f[i] = D[j * N + i]; linea(N); for (let i = 0; i < N; i++) D[j * N + i] = Math.sqrt(d[i]); }
  return D;
}
// unión suave (filete de radio ~k mm donde la argolla se pega al dibujo)
const smax = (a, b, k) => { const h = Math.min(1, Math.max(0, 0.5 + 0.5 * (a - b) / k)); return a * h + b * (1 - h) + k * h * (1 - h); };

// p.hole.tipo: "auto" (el agujero dibujado si hay, si no una argolla arriba), "dibujo", "argolla"
function buildGridsLibre(p, sides, dark) {
  const cell = p.cell, S0 = sides[0].sil;
  const [bx0, by0, bx1, by1] = S0.bb, ladoPx = Math.max(bx1 - bx0 + 1, by1 - by0 + 1);
  const mmpx = p.diam / ladoPx;                           // p.diam = el lado más largo del dibujo
  const pcx = (bx0 + bx1 + 1) / 2, pcy = (by0 + by1 + 1) / 2;
  const e = p.outline;                                    // borde oscuro extra alrededor del dibujo
  const hr = p.hole.d / 2, anillo = 1.5 + p.hole.rim;      // la argolla agregada: agujero y aro
  const ancho = (bx1 - bx0 + 1) * mmpx, altoD = (by1 - by0 + 1) * mmpx;
  const N = Math.ceil((Math.max(ancho, altoD) + 2 * e + 4 * (hr + anillo) + 4) / cell) + 4;
  const org = -N * cell / 2;
  const n = N * N;
  // adentro de la silueta, muestreado al centro de cada celda
  const dentro = new Uint8Array(n);
  const px = (x) => pcx + x / mmpx, py = (y) => pcy - y / mmpx;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const X = Math.floor(px(org + (i + 0.5) * cell)), Y = Math.floor(py(org + (j + 0.5) * cell));
    if (X >= 0 && Y >= 0 && X < SRC && Y < SRC && !S0.fuera[Y * SRC + X]) dentro[j * N + i] = 1;
  }
  // distancia con signo al borde de la silueta (mm; negativa adentro), suavizada
  const dOut = edt(dentro, N), fuera = new Uint8Array(n);
  for (let k = 0; k < n; k++) fuera[k] = dentro[k] ? 0 : 1;
  const dIn = edt(fuera, N);
  const sd0 = new Float32Array(n);
  for (let k = 0; k < n; k++) sd0[k] = (dentro[k] ? -(dIn[k] - 0.5) : dOut[k] - 0.5) * cell;
  const sd = difuminar(sd0, N);
  // la pieza: la silueta engordada e mm, más la argolla, menos el agujero
  let tipo = p.hole.on ? p.hole.tipo || "auto" : "no";
  if (tipo === "auto") tipo = S0.hole ? "dibujo" : "argolla";
  if (tipo === "dibujo" && !S0.hole) tipo = "argolla";
  let hole = null;
  if (tipo === "dibujo") {
    hole = { x: (S0.hole.x + 0.5 - pcx) * mmpx, y: (pcy - S0.hole.y - 0.5) * mmpx, r: S0.hole.r * mmpx, tipo };
    hole.ro = hole.r;
  } else if (tipo === "argolla") {
    // arriba del punto más alto del dibujo cerca del centro
    let xt = 0, yt = -1e9;
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
      const x = org + (i + 0.5) * cell, y = org + (j + 0.5) * cell;
      if (sd[j * N + i] < 0 && Math.abs(x) < 0.15 * ancho + cell && (y > yt + 1e-9 || (Math.abs(y - yt) < 1e-9 && Math.abs(x) < Math.abs(xt)))) { yt = y; xt = x; }
    }
    hole = { x: xt, y: yt + e + hr + 0.4 - p.hole.down, r: hr, ro: hr + anillo, tipo };
  }
  const forma = new Float32Array(n), banda = new Float32Array(n);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const k = j * N + i, x = org + (i + 0.5) * cell, y = org + (j + 0.5) * cell;
    let S = e - sd[k];
    let B = Math.min(sd[k], S);                                   // la franja del borde extra
    if (hole) {
      const dh = Math.hypot(x - hole.x, y - hole.y);
      if (hole.tipo === "argolla") { const T = hole.ro - dh; S = smax(S, T, 1.2); B = Math.max(B, Math.min(T, sd[k])); }
      S = Math.min(S, dh - hole.r);
    }
    forma[k] = S; banda[k] = Math.min(B, S);
  }
  // grillas de color
  const grids = sides.map(() => new Int8Array(n).fill(-1)), solid = new Uint8Array(n);
  const mapas = sides.map((sd_, si) => {
    if (si === 0) return (x, y) => [px(x), py(y)];
    // un dorso generado: la imagen entera es la caja de la pieza (su lado = el lado más largo), espejada
    if (sd_.plano) { const k2 = SRC / Math.max(ancho, altoD); return (x, y) => [SRC / 2 - x * k2, SRC / 2 - y * k2]; }
    // el dorso: su dibujo encajado en la caja del frente, espejado
    const [cx0, cy0, cx1, cy1] = sd_.sil.bb, l2 = Math.max(cx1 - cx0 + 1, cy1 - cy0 + 1);
    const k2 = l2 / Math.max(ancho, altoD), qx = (cx0 + cx1 + 1) / 2, qy = (cy0 + cy1 + 1) / 2;
    return (x, y) => [qx - x * k2, qy - y * k2];
  });
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const k = j * N + i;
    if (forma[k] <= 0) continue;
    solid[k] = 1;
    const x = org + (i + 0.5) * cell, y = org + (j + 0.5) * cell;
    sides.forEach((s, si) => {
      if (banda[k] > 0 || (si === 0 && sd[k] > 0)) { grids[si][k] = dark; return; }
      const [X, Y] = mapas[si](x, y), xi = Math.floor(X), yi = Math.floor(Y);
      const v = xi < 0 || yi < 0 || xi >= SRC || yi >= SRC ? s.info.bg : s.lab[yi * SRC + xi];
      grids[si][k] = v < 0 || (si > 0 && !s.plano && s.sil.fuera[yi * SRC + xi]) ? (si > 0 ? s.info.bg : dark) : v;
    });
  }
  const minCeldas = Math.max(3, Math.round(MANCHA_MM2 / (cell * cell)));
  const smooth = grids.map((g) => sinManchas(sinPuntos(g, N, N, 8), N, minCeldas));
  const muestra = sides.map((s, si) => (x, y) => {
    const [X, Y] = mapas[si](x, y), xi = Math.floor(X), yi = Math.floor(Y);
    if (xi < 0 || yi < 0 || xi >= SRC || yi >= SRC) return s.info.bg;
    const v = s.lab[yi * SRC + xi];
    return v < 0 || (si > 0 && !s.plano && s.sil.fuera[yi * SRC + xi]) ? (si > 0 ? s.info.bg : dark) : v;
  });
  const afueraD = new Float32Array(n);
  for (let k = 0; k < n; k++) afueraD[k] = -forma[k];
  // medidas reales de la pieza
  let mx0 = 1e9, my0 = 1e9, mx1 = -1e9, my1 = -1e9;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) if (forma[j * N + i] > 0) {
    const x = org + (i + 0.5) * cell, y = org + (j + 0.5) * cell;
    if (x < mx0) mx0 = x; if (x > mx1) mx1 = x; if (y < my0) my0 = y; if (y > my1) my1 = y;
  }
  return { N, org, cell, grids: smooth, solid, forma: "contorno", campo: forma, afueraD, bandaD: banda,
    hole: hole || { x: 0, y: 0, r: 0, ro: 0, tipo: "no" }, R: 0, ro: hole ? hole.r : 0,
    ancho: mx1 - mx0 + cell, alto: my1 - my0 + cell, muestra };
}

// la mancha de color más chica que se imprime: 0,12 mm² (≈ 0,35 × 0,35 mm, lo que deja una boquilla
// de 0,4 en la capa de arriba). Antes era 0,6 mm² y se comía la panza de las "A" chicas.
const MANCHA_MM2 = 0.12;
// islas de un mismo color más chicas que minCeldas → al color vecino más frecuente
function sinManchas(g, N, minCeldas) {
  const comp = new Int32Array(g.length).fill(-1);
  const pila = new Int32Array(g.length);
  const vec = [1, -1, N, -N];
  let id = 0;
  for (let s0 = 0; s0 < g.length; s0++) {
    if (g[s0] < 0 || comp[s0] >= 0) continue;
    const c = g[s0];
    let top = 0, n = 0;
    pila[top++] = s0; comp[s0] = id;
    const celdas = [];
    while (top) {
      const k = pila[--top]; celdas.push(k); n++;
      const x = k % N;
      for (const d of vec) {
        const q = k + d;
        if (q < 0 || q >= g.length || (d === 1 && x === N - 1) || (d === -1 && x === 0)) continue;
        if (comp[q] < 0 && g[q] === c) { comp[q] = id; pila[top++] = q; }
      }
    }
    // además de las islas chicas, las "astillas": zonas finitas (ninguna celda con sus 4 vecinas del
    // mismo color, o sea de 1 o 2 celdas de ancho) que deja el borde suavizado o el JPG entre dos colores.
    // La panza de una letra chica tiene cuerpo y queda.
    let astilla = false;
    if (n >= minCeldas && n < 40 * minCeldas) {
      astilla = true;
      for (const k of celdas) {
        const x = k % N;
        if (x > 0 && x < N - 1 && k >= N && k < g.length - N && g[k + 1] === c && g[k - 1] === c && g[k + N] === c && g[k - N] === c) { astilla = false; break; }
      }
    }
    if (n < minCeldas || astilla) {
      const cnt = new Map();
      for (const k of celdas) {
        const x = k % N;
        for (const d of vec) {
          const q = k + d;
          if (q < 0 || q >= g.length || (d === 1 && x === N - 1) || (d === -1 && x === 0)) continue;
          const v = g[q];
          if (v >= 0 && v !== c) cnt.set(v, (cnt.get(v) || 0) + 1);
        }
      }
      let mejor = -1, mc = 0;
      for (const [v, m] of cnt) if (m > mc) { mc = m; mejor = v; }
      if (mejor >= 0) for (const k of celdas) g[k] = mejor;
    }
    id++;
  }
  return g;
}

// ---------- 5. contornos ----------
// Un campo suave por color: el indicador del color difuminado (gaussiana de ~0,8 celdas) menos
// el máximo de los otros colores y de "afuera" (círculo exacto del disco y del agujero). El
// borde entre dos colores es donde sus campos se igualan: los dos lados lo calculan igual, así
// que los colores siguen encastrando sin huecos, pero el borde sale liso y no en escalones.
function difuminar(I, N) {
  const K = [0.0545, 0.2442, 0.4026, 0.2442, 0.0545];          // gaussiana σ ≈ 0,8 celdas
  const a = new Float32Array(I.length), b = new Float32Array(I.length);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    let s = 0;
    for (let d = -2; d <= 2; d++) { const x = Math.min(N - 1, Math.max(0, i + d)); s += K[d + 2] * I[j * N + x]; }
    a[j * N + i] = s;
  }
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    let s = 0;
    for (let d = -2; d <= 2; d++) { const y = Math.min(N - 1, Math.max(0, j + d)); s += K[d + 2] * a[y * N + i]; }
    b[j * N + i] = s;
  }
  return b;
}
// campo de "afuera": 0,5 justo sobre el borde de la pieza (círculo, silueta o agujero), con la
// misma pendiente que un borde difuminado
function campoAfuera(G) {
  const { N, cell, afueraD } = G;
  const f = new Float32Array(N * N);
  const k = 0.5 / (cell * 1.0);
  for (let q = 0; q < N * N; q++) f[q] = Math.min(1, Math.max(0, 0.5 + afueraD[q] * k));
  return f;
}
// Cuánto de cada color cae en cada celda, medido en SUB×SUB puntos: el borde entre colores queda donde
// está en el dibujo y no en la escalera de la grilla (las letras chicas salen con su forma, no
// "gorditas"). Solo cuentan los colores que la grilla ya limpia tiene alrededor de esa celda, así no
// vuelven las manchitas que se sacaron.
const SUB = 4;
function cobertura(G, g, k, muestra) {
  const { N, cell, org, bandaD } = G;
  const I = Array.from({ length: k }, () => new Float32Array(N * N));
  const cnt = new Float32Array(k), ok = new Uint8Array(k);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const q = j * N + i, v = g[q];
    if (v < 0) continue;
    // borde entre colores: alguna vecina de otro color (si no, la celda es entera de v)
    let mezcla = false;
    ok.fill(0); ok[v] = 1;
    for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
      const a = i + di, b = j + dj;
      if (a < 0 || b < 0 || a >= N || b >= N) continue;
      const w = g[b * N + a];
      if (w >= 0 && w !== v) { ok[w] = 1; mezcla = true; }
    }
    if (!mezcla || bandaD[q] > 0) { I[v][q] = 1; continue; }
    cnt.fill(0);
    const x0 = org + i * cell, y0 = org + j * cell;
    for (let sj = 0; sj < SUB; sj++) for (let si = 0; si < SUB; si++) {
      const c = muestra(x0 + (si + 0.5) * cell / SUB, y0 + (sj + 0.5) * cell / SUB);
      cnt[c >= 0 && c < k && ok[c] ? c : v]++;
    }
    for (let c = 0; c < k; c++) if (cnt[c]) I[c][q] = cnt[c] / (SUB * SUB);
  }
  return I;
}
function camposColores(G, g, k, dark, si = 0) {
  const { N, cell, bandaD } = G;
  let I;
  if (G.muestra && G.muestra[si]) I = cobertura(G, g, k, G.muestra[si]);
  else {
    I = Array.from({ length: k }, () => new Float32Array(N * N));
    for (let i = 0; i < g.length; i++) if (g[i] >= 0) I[g[i]][i] = 1;
  }
  const F = I.map(x => difuminar(x, N));
  // el aro de afuera, el borde extra y el borde del agujero (color oscuro) salen de su forma exacta
  const kk = 0.5 / cell;
  const D = F[dark];
  for (let q = 0; q < N * N; q++) {
    const f = Math.min(1, Math.max(0, 0.5 + bandaD[q] * kk));
    if (f > D[q]) D[q] = f;
    if (f > 0.5) for (let c = 0; c < k; c++) if (c !== dark) F[c][q] = Math.min(F[c][q], 1 - f);
  }
  return F;
}
// el campo con signo de un color: positivo adentro de su zona
function campoDe(ci, F, fuera) {
  const n = fuera.length, out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    let m = fuera[i];
    for (let j = 0; j < F.length; j++) if (j !== ci && F[j][i] > m) m = F[j][i];
    const d = F[ci][i] - m;
    // casi empate (la cobertura da fracciones justas, p. ej. un borde recto justo en el centro de una fila
    // de celdas): va afuera con un margen, así el contorno no pasa pegado a los nodos y no se degenera
    out[i] = d > -0.01 && d < 0.01 ? -0.01 : d;
  }
  return out;
}

// marching squares sobre un campo (positivo = adentro), con el corte interpolado en cada arista.
// devuelve polígonos [{outer:[[x,y]...], holes:[[...]]}] en mm
function contours(F, N, org, cell, tol) {
  const W = N + 2;
  const V = new Float32Array(W * W).fill(-1);
  // con un temblor mínimo y fijo por nodo: dos bordes de colores no quedan exactamente alineados (un
  // borde recto que cae justo entre filas daba puntos de anillos distintos en la misma recta, y earcut
  // armaba triángulos chatos que dejaban la malla abierta). Mueve el borde menos de una milésima de mm.
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const h = (((i * 73856093) ^ (j * 19349663)) >>> 0) % 1000 / 1000 - 0.5;
    V[(j + 1) * W + i + 1] = F[j * N + i] + h * 2e-4;
  }
  const B = new Uint8Array(W * W);
  for (let q = 0; q < V.length; q++) B[q] = V[q] > 0 ? 1 : 0;
  // puntos medios de aristas: id horizontal (i,j)-(i+1,j): 2*(j*W+i); vertical (i,j)-(i,j+1): 2*(j*W+i)+1
  const next = new Map();
  const hE = (i, j) => 2 * (j * W + i), vE = (i, j) => 2 * (j * W + i) + 1;
  const seg = (a, b) => next.set(a, b);
  for (let j = 0; j < W - 1; j++) for (let i = 0; i < W - 1; i++) {
    const a = B[j * W + i], b = B[j * W + i + 1], c = B[(j + 1) * W + i + 1], d = B[(j + 1) * W + i];
    // esquinas: a=(i,j) b=(i+1,j) c=(i+1,j+1) d=(i,j+1); y crece hacia arriba
    const code = a | (b << 1) | (c << 2) | (d << 3);
    const S = hE(i, j), E = vE(i + 1, j), Nn = hE(i, j + 1), Ww = vE(i, j);
    switch (code) {
      case 1: seg(Ww, S); break;
      case 2: seg(S, E); break;
      case 3: seg(Ww, E); break;
      case 4: seg(E, Nn); break;
      case 5: seg(Ww, Nn); seg(E, S); break; // a y c unidos
      case 6: seg(S, Nn); break;
      case 7: seg(Ww, Nn); break;
      case 8: seg(Nn, Ww); break;
      case 9: seg(Nn, S); break;
      case 10: seg(Nn, E); seg(S, Ww); break; // b y d unidos
      case 11: seg(Nn, E); break;
      case 12: seg(E, Ww); break;
      case 13: seg(E, S); break;
      case 14: seg(S, Ww); break;
    }
  }
  const pt = (id) => {
    const k = id >> 1, i = k % W, j = (k - i) / W;
    // arista horizontal (i,j)-(i+1,j) o vertical (i,j)-(i,j+1): el cero del campo, interpolado
    const a = V[j * W + i], b = (id & 1) ? V[(j + 1) * W + i] : V[j * W + i + 1];
    let t = a / (a - b);
    // pegado a un nodo: se corre al 2 % (con un temblor por arista, para no alinear puntos de anillos distintos)
    if (!(t >= 0.02 && t <= 0.98)) t = (t < 0.02 || t !== t ? 0.02 : 0.98) + ((id * 2654435761) >>> 0) % 1000 * 1e-6;
    const gx = (id & 1) ? i : i + t, gy = (id & 1) ? j + t : j;
    return [org + (gx - 1 + 0.5) * cell, org + (gy - 1 + 0.5) * cell];
  };
  const loops = [];
  for (const start of next.keys()) {
    if (!next.has(start)) continue;
    const loop = []; let cur = start;
    while (next.has(cur)) { loop.push(pt(cur)); const n = next.get(cur); next.delete(cur); cur = n; }
    if (loop.length >= 3) loops.push(simplificar(loop.reverse(), tol));
  }
  const outers = [], holes = [];
  for (const l of loops) { if (l.length < 3) continue; const a = area(l); if (Math.abs(a) < 0.0005) continue; (a > 0 ? outers : holes).push({ pts: l, a: Math.abs(a), bb: bbox(l) }); }
  outers.sort((p, q) => p.a - q.a);
  const polys = outers.map(o => ({ outer: o.pts, holes: [], o }));
  for (const h of holes) {
    const p0 = h.pts[0];
    for (const P of polys) {
      const b = P.o.bb;
      if (P.o.a < h.a || p0[0] < b[0] || p0[0] > b[2] || p0[1] < b[1] || p0[1] > b[3]) continue;
      if (pip(p0, P.outer)) { P.holes.push(h.pts); break; }
    }
  }
  return polys;
}
function area(l) { let s = 0; for (let i = 0, n = l.length; i < n; i++) { const a = l[i], b = l[(i + 1) % n]; s += a[0] * b[1] - b[0] * a[1]; } return s / 2; }
function bbox(l) { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const p of l) { if (p[0] < a) a = p[0]; if (p[1] < b) b = p[1]; if (p[0] > c) c = p[0]; if (p[1] > d) d = p[1]; } return [a, b, c, d]; }
function pip(p, l) { let ins = false; for (let i = 0, j = l.length - 1; i < l.length; j = i++) { const a = l[i], b = l[j]; if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) ins = !ins; } return ins; }
// Douglas–Peucker en lazo cerrado: deja los vértices que se apartan más de tol (mm) de la cuerda
function simplificar(l, tol) {
  const n = l.length;
  if (n < 8 || !(tol > 0)) return simplify(l);
  // partir en el punto más lejano del primero, para tener dos tramos abiertos
  let far = 0, fd = -1;
  for (let i = 1; i < n; i++) { const d = (l[i][0] - l[0][0]) ** 2 + (l[i][1] - l[0][1]) ** 2; if (d > fd) { fd = d; far = i; } }
  const keep = new Uint8Array(n); keep[0] = keep[far] = 1;
  const t2 = tol * tol;
  const tramo = (a, b) => {               // a < b, índices en l (b puede ser n = vuelta a 0)
    const pila = [[a, b]];
    while (pila.length) {
      const [i0, i1] = pila.pop();
      if (i1 - i0 < 2) continue;
      const A = l[i0], Bp = l[i1 % n];
      const dx = Bp[0] - A[0], dy = Bp[1] - A[1], L2 = dx * dx + dy * dy || 1e-12;
      let md = -1, mi = -1;
      for (let i = i0 + 1; i < i1; i++) {
        const P = l[i];
        const t = Math.max(0, Math.min(1, ((P[0] - A[0]) * dx + (P[1] - A[1]) * dy) / L2));
        const ex = A[0] + t * dx - P[0], ey = A[1] + t * dy - P[1];
        const d = ex * ex + ey * ey;
        if (d > md) { md = d; mi = i; }
      }
      if (md > t2) { keep[mi] = 1; pila.push([i0, mi], [mi, i1]); }
    }
  };
  tramo(0, far); tramo(far, n);
  const out = [];
  for (let i = 0; i < n; i++) if (keep[i]) out.push(l[i]);
  return out.length >= 3 ? out : simplify(l);
}
function simplify(l) { // saca puntos colineales (exacto, no mueve bordes compartidos)
  const out = []; const n = l.length;
  for (let i = 0; i < n; i++) {
    const a = l[(i - 1 + n) % n], b = l[i], c = l[(i + 1) % n];
    const cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]);
    if (Math.abs(cr) > 1e-9) out.push(b);
  }
  return out;
}

// ---------- 6. extrusión a malla ----------
// área de un anillo (mm², con signo)
function areaAnillo(r) {
  let a = 0;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) a += (r[j][0] - r[i][0]) * (r[j][1] + r[i][1]);
  return a / 2;
}
function sinAlineados(r) {
  let out = r;
  for (let pasada = 0; pasada < 3; pasada++) {
    const n = out.length, q = [];
    for (let i = 0; i < n; i++) {
      const A = out[(i + n - 1) % n], B = out[i], C = out[(i + 1) % n];
      const cr = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]);
      const rep = Math.abs(B[0] - A[0]) < 1e-9 && Math.abs(B[1] - A[1]) < 1e-9;
      if (!rep && Math.abs(cr) > 1e-10) q.push(B);
    }
    if (q.length === out.length || q.length < 3) return q.length < 3 ? out : q;
    out = q;
  }
  return out;
}
const AREA_MIN = 0.004;          // mm²: una tira de ancho casi cero (sale de un empate entre colores) no se extruye
function extrude(polys, z0, z1, mesh) {
  mesh = mesh || { v: [], t: [] };
  for (const P0 of polys) {
    if (Math.abs(areaAnillo(P0.outer)) < AREA_MIN) continue;
    // sin puntos alineados ni repetidos: earcut los saca de la tapa y las paredes no, y quedaría abierta
    const P = { outer: sinAlineados(P0.outer), holes: P0.holes.filter((h) => Math.abs(areaAnillo(h)) >= AREA_MIN).map(sinAlineados) };
    const rings = [P.outer, ...P.holes];
    const flat = [], holeIdx = [];
    for (const r of rings) { if (r !== P.outer) holeIdx.push(flat.length / 2); for (const p of r) flat.push(p[0], p[1]); }
    const tri = earcut(flat, holeIdx, 2);
    const n = flat.length / 2, base = mesh.v.length / 3;
    for (let i = 0; i < n; i++) mesh.v.push(flat[i * 2], flat[i * 2 + 1], z0);
    for (let i = 0; i < n; i++) mesh.v.push(flat[i * 2], flat[i * 2 + 1], z1);
    for (let i = 0; i < tri.length; i += 3) {
      let a = tri[i], b = tri[i + 1], c = tri[i + 2];
      const cr = (flat[b * 2] - flat[a * 2]) * (flat[c * 2 + 1] - flat[a * 2 + 1]) - (flat[b * 2 + 1] - flat[a * 2 + 1]) * (flat[c * 2] - flat[a * 2]);
      if (cr < 0) { const t = b; b = c; c = t; }
      mesh.t.push(base + n + a, base + n + b, base + n + c); // arriba
      mesh.t.push(base + a, base + c, base + b);             // abajo
    }
    let off = 0;
    for (const r of rings) {
      const m = r.length;
      for (let i = 0; i < m; i++) {
        const a = off + i, b = off + (i + 1) % m;
        mesh.t.push(base + a, base + b, base + n + b, base + a, base + n + b, base + n + a);
      }
      off += m;
    }
  }
  return mesh;
}

// ---------- 7. salida: 3MF (Bambu Studio) y STL ----------
function threeMF(parts, center) {
  const enc = (m, id) => {
    const v = m.v, t = m.t; const out = [`<object id="${id}" type="model"><mesh><vertices>`];
    for (let i = 0; i < v.length; i += 3) out.push(`<vertex x="${v[i].toFixed(3)}" y="${v[i + 1].toFixed(3)}" z="${v[i + 2].toFixed(3)}"/>`);
    out.push("</vertices><triangles>");
    for (let i = 0; i < t.length; i += 3) out.push(`<triangle v1="${t[i]}" v2="${t[i + 1]}" v3="${t[i + 2]}"/>`);
    out.push("</triangles></mesh></object>");
    return out.join("");
  };
  const NS = 'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"';
  const sub = `<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" ${NS}><resources>` + parts.map((p, i) => enc(p.mesh, i + 1)).join("") + "</resources><build/></model>";
  const mid = parts.length + 1;
  const comps = parts.map((p, i) => `<component p:path="/3D/Objects/object_1.model" objectid="${i + 1}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>`).join("");
  const main = `<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" ${NS} xmlns:BambuStudio="http://schemas.bambulab.com/package/2021"><metadata name="Application">BambuStudio-01.09.00.00</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><metadata name="Title">Llavero El Motorcito</metadata><resources><object id="${mid}" type="model"><components>${comps}</components></object></resources><build><item objectid="${mid}" transform="1 0 0 0 1 0 0 0 1 ${center} ${center} 0" printable="1"/></build></model>`;
  let cfg = `<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <object id="${mid}">\n    <metadata key="name" value="Llavero"/>\n    <metadata key="extruder" value="${parts[0].ext}"/>\n`;
  parts.forEach((p, i) => { cfg += `    <part id="${i + 1}" subtype="normal_part">\n      <metadata key="name" value="${p.name}"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="${p.ext}"/>\n    </part>\n`; });
  cfg += `  </object>\n  <plate>\n    <metadata key="plater_id" value="1"/>\n    <metadata key="plater_name" value=""/>\n    <metadata key="locked" value="false"/>\n    <model_instance>\n      <metadata key="object_id" value="${mid}"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="1"/>\n    </model_instance>\n  </plate>\n</config>\n`;
  return [
    ["[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="png" ContentType="image/png"/></Types>'],
    ["_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'],
    ["3D/3dmodel.model", main],
    ["3D/_rels/3dmodel.model.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'],
    ["3D/Objects/object_1.model", sub],
    ["Metadata/model_settings.config", cfg],
  ];
}
function stl(mesh) {
  const nt = mesh.t.length / 3, buf = new ArrayBuffer(84 + nt * 50), dv = new DataView(buf);
  dv.setUint32(80, nt, true);
  const v = mesh.v, t = mesh.t;
  for (let i = 0; i < nt; i++) {
    const o = 84 + i * 50;
    for (let j = 0; j < 3; j++) { const k = t[i * 3 + j] * 3; dv.setFloat32(o + 12 + j * 12, v[k], true); dv.setFloat32(o + 16 + j * 12, v[k + 1], true); dv.setFloat32(o + 20 + j * 12, v[k + 2], true); }
  }
  return new Uint8Array(buf);
}

// ZIP (con deflate si el navegador tiene CompressionStream)
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(u8) { let c = 0xffffffff; for (let i = 0; i < u8.length; i++) c = CRC[(c ^ u8[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
async function deflate(u8) {
  if (typeof CompressionStream === "undefined") return null;
  try { const s = new Blob([u8]).stream().pipeThrough(new CompressionStream("deflate-raw")); return new Uint8Array(await new Response(s).arrayBuffer()); } catch (e) { return null; }
}
async function zip(files) {
  const te = new TextEncoder(), chunks = [], central = []; let off = 0;
  for (const [name, content] of files) {
    const raw = typeof content === "string" ? te.encode(content) : content;
    const comp = await deflate(raw); const method = comp ? 8 : 0, data = comp || raw;
    const nm = te.encode(name), crc = crc32(raw);
    const lh = new DataView(new ArrayBuffer(30));
    lh.setUint32(0, 0x04034b50, true); lh.setUint16(4, 20, true); lh.setUint16(8, method, true);
    lh.setUint32(14, crc, true); lh.setUint32(18, data.length, true); lh.setUint32(22, raw.length, true); lh.setUint16(26, nm.length, true);
    chunks.push(new Uint8Array(lh.buffer), nm, data);
    const ch = new DataView(new ArrayBuffer(46));
    ch.setUint32(0, 0x02014b50, true); ch.setUint16(4, 20, true); ch.setUint16(6, 20, true); ch.setUint16(10, method, true);
    ch.setUint32(16, crc, true); ch.setUint32(20, data.length, true); ch.setUint32(24, raw.length, true); ch.setUint16(28, nm.length, true); ch.setUint32(42, off, true);
    central.push(new Uint8Array(ch.buffer), nm);
    off += 30 + nm.length + data.length;
  }
  const csize = central.reduce((s, c) => s + c.length, 0);
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true); end.setUint32(12, csize, true); end.setUint32(16, off, true);
  return new Blob([...chunks, ...central, new Uint8Array(end.buffer)]);
}

// ---------- 8. orquestación ----------
// opciones.paleta: colores fijos ([r,g,b], p. ej. los 4 de "Logo en 4 colores"): se usan tal
// cual, sin k-means (solo quedan los que aparecen). opciones.nucleo = "borde": el núcleo (que se ve
// en el canto) va del color del borde del dibujo en vez del más oscuro.
function prepare(imgs, k, resamplers, opciones = {}) {
  // opciones.planos[i]: esa imagen es un dorso dibujado acá (texto, Instagram) del tamaño de la pieza:
  // no se recorta ni se le busca silueta; en la forma Silueta llena toda la pieza
  const planos = opciones.planos || [];
  const logos = imgs.map((im, i) => normalizeLogo(im, resamplers && resamplers[i], !!planos[i]));
  let pal;
  if (opciones.paleta) {
    pal = opciones.paleta.map((c) => c.slice());
    const usado = pal.map(() => false);
    for (const L of logos) {
      const lab = labelize(L, pal);
      for (let i = 0; i < lab.length; i++) if (lab[i] >= 0) usado[lab[i]] = true;
    }
    pal = pal.filter((_, i) => usado[i]);
  } else pal = sinHalos(logos, limpiarPaleta(logos, kmeans(logos, k)));
  // orden: oscuro primero para detectar aro
  const lum = c => c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11;
  const dark = pal.reduce((b, c, i) => lum(c) < lum(pal[b]) ? i : b, 0);
  const labs = logos.map(L => engrosarFinos(labelize(L, pal)));
  const sides = labs.map((lab, i) => { const info = analyzeRing(lab, dark); return { lab, info, sample: sampler(lab, info), mirror: i === 1, sil: silueta(lab), plano: !!planos[i] }; });
  // filamentos: 1 = fondo del frente, 2 = oscuro, luego por área
  const area = pal.map(() => 0); for (const lab of labs) for (let i = 0; i < lab.length; i++) if (lab[i] >= 0) area[lab[i]]++;
  const bg = sides[0].info.bg;
  const order = [bg, ...(dark !== bg ? [dark] : []), ...pal.map((_, i) => i).filter(i => i !== bg && i !== dark).sort((a, b) => area[b] - area[a])];
  const ext = pal.map(() => 0); order.forEach((ci, n) => ext[ci] = n + 1);
  // núcleo del color del borde: el que más aparece justo adentro de la silueta del frente
  let nucleo = dark;
  if (opciones.nucleo === "borde") {
    const { fuera } = sides[0].sil, lab = sides[0].lab, cuenta = pal.map(() => 0);
    for (let y = 1; y < SRC - 1; y++) for (let x = 1; x < SRC - 1; x++) {
      const q = y * SRC + x;
      if (fuera[q] || lab[q] < 0) continue;
      if (fuera[q - 1] || fuera[q + 1] || fuera[q - SRC] || fuera[q + SRC]) cuenta[lab[q]]++;
    }
    const mejor = cuenta.reduce((b, c, i) => (c > cuenta[b] ? i : b), 0);
    if (cuenta[mejor] > 0) nucleo = mejor;
  }
  // forma sugerida: un sticker redondo va en círculo; cualquier otra forma sigue su contorno
  return { pal, dark, nucleo, sides, ext, redondo: sides[0].info.redondo, agujeroDibujado: !!sides[0].sil.hole };
}

// Líneas finitas del dibujo (el hilo de una caña de pescar, un contorno de un píxel): lo de un color
// más angosto que FINO_PX de ancho se engorda ENGROSA_PX de cada lado, solo sobre el fondo de la
// imagen (no pisa otros colores). A 60 mm: lo de menos de ~0,4 mm pasa a tener ~0,3 mm más y se
// imprime, en vez de salir cortado en puntitos o perderse.
const FINO_PX = Math.round(SRC * 0.0068), ENGROSA_PX = Math.round(SRC * 0.0025);
// ventana cuadrada de lado 2r+1 (separable, con sumas acumuladas: O(n) para cualquier r).
// todos = true: la celda queda en 1 si TODA la ventana es 1 (erosión); si no, si ALGUNA lo es (dilatación)
function ventana(M, r, todos) {
  const n = SRC * SRC, A = new Uint8Array(n), B = new Uint8Array(n), acc = new Int32Array(SRC + 1), lado = 2 * r + 1;
  for (let y = 0; y < SRC; y++) {
    const o = y * SRC;
    for (let x = 0; x < SRC; x++) acc[x + 1] = acc[x] + M[o + x];
    for (let x = 0; x < SRC; x++) {
      const a = Math.max(0, x - r), b = Math.min(SRC, x + r + 1), sum = acc[b] - acc[a];
      A[o + x] = todos ? (sum === lado ? 1 : 0) : (sum > 0 ? 1 : 0);
    }
  }
  for (let x = 0; x < SRC; x++) {
    acc[0] = 0;
    for (let y = 0; y < SRC; y++) acc[y + 1] = acc[y] + A[y * SRC + x];
    for (let y = 0; y < SRC; y++) {
      const a = Math.max(0, y - r), b = Math.min(SRC, y + r + 1), sum = acc[b] - acc[a];
      B[y * SRC + x] = todos ? (sum === lado ? 1 : 0) : (sum > 0 ? 1 : 0);
    }
  }
  return B;
}
function engrosarFinos(lab) {
  const n = SRC * SRC, fondo = bordeMayoria(lab);
  let k = 0;
  for (let i = 0; i < n; i++) if (lab[i] >= k) k = lab[i] + 1;
  const r = Math.max(1, Math.round(FINO_PX / 2)), g = ENGROSA_PX;
  for (let c = 0; c < k; c++) {
    if (c === fondo) continue;
    const M = new Uint8Array(n);
    let hay = 0;
    for (let i = 0; i < n; i++) if (lab[i] === c) { M[i] = 1; hay++; }
    if (hay < 10) continue;
    // apertura (erosión + dilatación): lo que no sobrevive es lo fino de ese color
    const abierto = ventana(ventana(M, r, true), r, false);
    const fino = new Uint8Array(n);
    let nf = 0;
    for (let i = 0; i < n; i++) if (M[i] && !abierto[i]) { fino[i] = 1; nf++; }
    if (nf < 3) continue;
    // solo las líneas (tramos finos largos): las puntitas y esquinas de un dibujo no se engordan
    const largo = FINO_PX * 6, vis = new Uint8Array(n), pila = new Int32Array(n), zona = new Int32Array(n);
    for (let s0 = 0; s0 < n; s0++) {
      if (!fino[s0] || vis[s0]) continue;
      let top = 0, nz = 0; vis[s0] = 1; pila[top++] = s0;
      let x0 = SRC, x1 = -1, y0 = SRC, y1 = -1;
      while (top) {
        const q = pila[--top], x = q % SRC, y = (q - x) / SRC;
        zona[nz++] = q;
        if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
        for (let dy = -1; dy <= 1; dy++) {
          const yy = y + dy;
          if (yy < 0 || yy >= SRC) continue;
          for (let dx = -1; dx <= 1; dx++) {
            const xx = x + dx;
            if (xx < 0 || xx >= SRC) continue;
            const v = yy * SRC + xx;
            if (fino[v] && !vis[v]) { vis[v] = 1; pila[top++] = v; }
          }
        }
      }
      if (Math.max(x1 - x0, y1 - y0) < largo) for (let t = 0; t < nz; t++) fino[zona[t]] = 0;
    }
    const crece = ventana(fino, g, false);
    for (let i = 0; i < n; i++) if (crece[i] && lab[i] === fondo) lab[i] = c;
  }
  return lab;
}

// distancia euclídea (en celdas) de cada celda a la celda "semilla" más cercana (Felzenszwalb).
// semilla[i] = 1 donde la distancia es 0. Devuelve distancias al cuadrado.
function distancia2(semilla, N) {
  const INF = 1e12, D = new Float64Array(N * N), f = new Float64Array(N), d = new Float64Array(N);
  const v = new Int32Array(N), z = new Float64Array(N + 1);
  const pasada = (n) => {
    let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF;
    for (let q = 1; q < n; q++) {
      let s2 = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]);
      while (s2 <= z[k]) { k--; s2 = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]); }
      k++; v[k] = q; z[k] = s2; z[k + 1] = INF;
    }
    k = 0;
    for (let q = 0; q < n; q++) { while (z[k + 1] < q) k++; d[q] = (q - v[k]) * (q - v[k]) + f[v[k]]; }
  };
  for (let i = 0; i < N * N; i++) D[i] = semilla[i] ? 0 : INF;
  for (let x = 0; x < N; x++) { for (let y = 0; y < N; y++) f[y] = D[y * N + x]; pasada(N); for (let y = 0; y < N; y++) D[y * N + x] = d[y]; }
  for (let y = 0; y < N; y++) { for (let x = 0; x < N; x++) f[x] = D[y * N + x]; pasada(N); for (let x = 0; x < N; x++) D[y * N + x] = d[x]; }
  return D;
}

// En relieve, lo más angosto que ANCHO_RELIEVE (mm) no sube: una pared alta de 0,3 mm se quiebra o
// se despega al imprimir. Se abre la máscara del color (erosión + dilatación con radio ANCHO/2) y lo
// que sobrevive sube; el resto (contornos finos, letras chicas, puntitos) queda al ras, con su color.
// Devuelve dos campos con el mismo borde entre ellos: [alto, bajo].
const ANCHO_RELIEVE = 1.0;
// Entre 0,3 y 1 mm de ancho (letras chicas, contornos de letras) sube igual, pero a lo sumo 0,6 mm
// (3 capas): se ve el relieve y la pared no queda alta y finita (Bambu Studio, con Arachne, imprime
// paredes de 0,3 mm con boquilla de 0,4). Lo de menos de 0,3 mm queda al ras.
const ANCHO_MEDIO = 0.3, RELIEVE_MEDIO = 0.6;
function partirRelieve(m, N, cell, ancho = ANCHO_RELIEVE) {
  const r = ancho / 2 / cell, n = N * N;
  const fuera = new Uint8Array(n);
  for (let i = 0; i < n; i++) fuera[i] = m[i] > 0 ? 0 : 1;
  const dFuera = distancia2(fuera, N);
  const nucleo = new Uint8Array(n);
  let hay = false;
  for (let i = 0; i < n; i++) if (dFuera[i] > r * r) { nucleo[i] = 1; hay = true; }
  if (!hay) return [null, m];
  const dNuc = distancia2(nucleo, N);
  const alto = new Float32Array(n), bajo = new Float32Array(n);
  let resto = false;
  for (let i = 0; i < n; i++) {
    const g = (r + 0.5) - Math.sqrt(dNuc[i]);         // > 0 dentro de lo que sobrevive a la apertura
    alto[i] = Math.min(m[i], g);
    bajo[i] = Math.min(m[i], -g);
    if (bajo[i] > 0) resto = true;
  }
  return [alto, resto ? bajo : null];
}

// p.modo: "plano" (todo al ras, los colores en las últimas capas de cada cara) o
// "relieve" (en el frente los detalles sobresalen p.relieve mm sobre el fondo; con
// p.escalonado el color oscuro (contornos) sube la mitad, como un sticker en capas).
// El dorso va contra la cama: siempre plano.
function generate(prep, p) {
  const libre = p.forma === "contorno";
  const G = libre ? buildGridsLibre(p, prep.sides, prep.dark) : buildGrids(p, prep.sides, prep.dark);
  const { N, org, cell } = G;
  const dos = prep.sides.length > 1;
  const zb = dos ? p.tColor : 0;
  const parts = [];
  const tol = cell * 0.2;                         // 0,02 mm: no se ve, y saca miles de vértices
  // el núcleo: el disco con el agujero, de círculos exactos (lados de ~0,15 mm)
  const circ = (cx, cy, r, horario) => {
    const n = Math.max(48, Math.ceil(2 * Math.PI * r / 0.15)), out = [];
    for (let i = 0; i < n; i++) { const a = (horario ? -1 : 1) * 2 * Math.PI * i / n; out.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]); }
    return out;
  };
  // en "contorno" el núcleo es la silueta (campo con signo, liso)
  const nucleo = libre ? contours(G.campo, N, org, cell, tol)
    : [{ outer: circ(0, 0, G.R, false), holes: G.ro > 0 ? [circ(G.hole.x, G.hole.y, G.ro, true)] : [] }];
  const cn = prep.nucleo ?? prep.dark;
  parts.push({ name: "nucleo", ext: prep.ext[cn], ci: cn, mesh: extrude(nucleo, zb, zb + p.tCore) });
  const fuera = campoAfuera(G);
  const zf = zb + p.tCore;
  const capas = dos ? [["dorso", 1, 0], ["frente", 0, zf]] : [["frente", 0, zf]];
  const bg = prep.sides[0].info.bg;
  let alto = zf + p.tColor;
  for (const [nm, si, z0] of capas) {
    const g = G.grids[si];
    const F = camposColores(G, g, prep.pal.length, prep.dark, si);
    for (let ci = 0; ci < prep.pal.length; ci++) {
      let any = false;
      for (let i = 0; i < g.length; i++) if (g[i] === ci) { any = true; break; }
      if (!any) continue;
      const m = campoDe(ci, F, fuera);
      let z1 = z0 + p.tColor;
      const sube = nm === "frente" && p.modo === "relieve" && ci !== bg;
      if (sube) z1 += p.relieve * (p.escalonado && ci === prep.dark ? 0.5 : 1);
      // en relieve: lo ancho sube entero, lo angosto sube menos y lo finito queda al ras (ver partirRelieve)
      const [mAlto, resto] = sube ? partirRelieve(m, N, cell) : [m, null];
      const [mMedio, mBajo] = resto ? partirRelieve(resto, N, cell, ANCHO_MEDIO) : [null, null];
      if (mMedio) {
        const zm = z0 + p.tColor + Math.min(z1 - z0 - p.tColor, RELIEVE_MEDIO);
        alto = Math.max(alto, zm);
        const mesh = extrude(contours(mMedio, N, org, cell, tol), z0, zm);
        if (mesh.t.length) parts.push({ name: `${nm}_color${prep.ext[ci]}_medio`, ext: prep.ext[ci], ci, mesh });
      }
      if (mAlto) {
        alto = Math.max(alto, z1);
        const mesh = extrude(contours(mAlto, N, org, cell, tol), z0, z1);
        if (mesh.t.length) parts.push({ name: `${nm}_color${prep.ext[ci]}`, ext: prep.ext[ci], ci, mesh });
      }
      if (mBajo) {
        const mesh = extrude(contours(mBajo, N, org, cell, tol), z0, z0 + p.tColor);
        if (mesh.t.length) parts.push({ name: `${nm}_color${prep.ext[ci]}_ras`, ext: prep.ext[ci], ci, mesh });
      }
    }
  }
  return { G, parts, total: alto };
}

// volumen de una malla cerrada (mm³)
function volumen(m) {
  const v = m.v, t = m.t; let s = 0;
  for (let i = 0; i < t.length; i += 3) {
    const a = t[i] * 3, b = t[i + 1] * 3, c = t[i + 2] * 3;
    s += v[a] * (v[b + 1] * v[c + 2] - v[b + 2] * v[c + 1]) - v[a + 1] * (v[b] * v[c + 2] - v[b + 2] * v[c]) + v[a + 2] * (v[b] * v[c + 1] - v[b + 1] * v[c]);
  }
  return s / 6;
}

// una malla por filamento (para el visor, el STL y los gramos)
function porFilamento(parts) {
  const by = new Map();
  for (const pt of parts) {
    let m = by.get(pt.ext);
    if (!m) { m = { ext: pt.ext, ci: pt.ci, v: [], t: [] }; by.set(pt.ext, m); }
    const b = m.v.length / 3;
    for (const x of pt.mesh.v) m.v.push(x);
    for (const x of pt.mesh.t) m.t.push(x + b);
  }
  return [...by.values()].sort((a, b) => a.ext - b.ext);
}

export { SRC, ANCHO_RELIEVE, ANCHO_MEDIO, RELIEVE_MEDIO, partirRelieve, prepare, generate, buildGrids, autoScale, collides, holeGeom, threeMF, stl, zip, volumen, porFilamento, earcut, extrude };
