// Administrative boundaries, GeoJSON (as Master Data serves a country pack's
// boundaries/<level>.geojson) or TopoJSON, for finding which unit a point
// falls in. Only what that needs: lon/lat rings, one bounding box per unit,
// and an even-odd point-in-polygon test.

type Ring = [number, number][];

export type BoundaryUnit = {
    properties: Record<string, unknown>;
    polygons: Ring[][];
    bbox: [number, number, number, number];
};

type Topology = {
    type: 'Topology';
    transform?: { scale: [number, number]; translate: [number, number] };
    arcs: [number, number][][];
    objects: Record<string, { geometries: { type: string; arcs?: unknown; properties?: Record<string, unknown> }[] }>;
};

function decodeArcs(topology: Topology): Ring[] {
    const transform = topology.transform;
    return topology.arcs.map((arc) => {
        let x = 0;
        let y = 0;
        return arc.map(([dx, dy]) => {
            if (!transform) return [dx, dy] as [number, number];
            x += dx;
            y += dy;
            return [x * transform.scale[0] + transform.translate[0], y * transform.scale[1] + transform.translate[1]] as [number, number];
        });
    });
}

function ring(arcs: Ring[], indexes: number[]): Ring {
    const points: Ring = [];
    for (const index of indexes) {
        const arc = index < 0 ? [...arcs[~index]!].reverse() : arcs[index]!;
        // Consecutive arcs share their joining point.
        points.push(...(points.length ? arc.slice(1) : arc));
    }
    return points;
}

type FeatureCollection = {
    type: 'FeatureCollection';
    features: { properties?: Record<string, unknown>; geometry?: { type: string; coordinates: unknown } | null }[];
};

function unit(properties: Record<string, unknown> | undefined, polygons: Ring[][]): BoundaryUnit | null {
    if (!polygons.length) return null;
    const bbox: [number, number, number, number] = [Infinity, Infinity, -Infinity, -Infinity];
    for (const [lon, lat] of polygons.flat(2)) {
        bbox[0] = Math.min(bbox[0], lon);
        bbox[1] = Math.min(bbox[1], lat);
        bbox[2] = Math.max(bbox[2], lon);
        bbox[3] = Math.max(bbox[3], lat);
    }
    return { properties: properties ?? {}, polygons, bbox };
}

/** Every unit of the topology's first object (or the named one). */
export function boundaryUnits(topology: Topology, object?: string): BoundaryUnit[] {
    const arcs = decodeArcs(topology);
    const collection = topology.objects[object ?? Object.keys(topology.objects)[0] ?? ''];
    const units: BoundaryUnit[] = [];
    for (const geometry of collection?.geometries ?? []) {
        const polygons: number[][][] =
            geometry.type === 'Polygon' ? [geometry.arcs as number[][]]
            : geometry.type === 'MultiPolygon' ? (geometry.arcs as number[][][])
            : [];
        const found = unit(geometry.properties, polygons.map((polygon) => polygon.map((indexes) => ring(arcs, indexes))));
        if (found) units.push(found);
    }
    return units;
}

/** Every polygon feature of a GeoJSON FeatureCollection. */
export function featureUnits(collection: FeatureCollection): BoundaryUnit[] {
    const units: BoundaryUnit[] = [];
    for (const feature of collection.features ?? []) {
        const geometry = feature.geometry;
        const polygons =
            geometry?.type === 'Polygon' ? [geometry.coordinates as Ring[]]
            : geometry?.type === 'MultiPolygon' ? (geometry.coordinates as Ring[][])
            : [];
        const found = unit(feature.properties, polygons);
        if (found) units.push(found);
    }
    return units;
}

function inside(lon: number, lat: number, polygon: Ring[]): boolean {
    // Even-odd over the outer ring and its holes.
    let hit = false;
    for (const points of polygon) {
        for (let i = 0, j = points.length - 1; i < points.length; j = i++) {
            const [xi, yi] = points[i]!;
            const [xj, yj] = points[j]!;
            if (yi > lat !== yj > lat && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) hit = !hit;
        }
    }
    return hit;
}

/** The unit containing the point, if any. */
export function unitAt(units: BoundaryUnit[], lat: number, lon: number): BoundaryUnit | null {
    for (const unit of units) {
        const [west, south, east, north] = unit.bbox;
        if (lon < west || lon > east || lat < south || lat > north) continue;
        if (unit.polygons.some((polygon) => inside(lon, lat, polygon))) return unit;
    }
    return null;
}

const cache = new Map<string, Promise<BoundaryUnit[]>>();

/** The units in the GeoJSON or TopoJSON at `url`, fetched once per page. */
export function loadBoundaries(url: string): Promise<BoundaryUnit[]> {
    let units = cache.get(url);
    if (!units) {
        units = fetch(url, { credentials: 'include' })
            .then((response) => {
                if (!response.ok) throw new Error(`${response.status} ${url}`);
                return response.json() as Promise<Topology | FeatureCollection>;
            })
            .then((data) => (data.type === 'Topology' ? boundaryUnits(data) : featureUnits(data)));
        units.catch(() => cache.delete(url));
        cache.set(url, units);
    }
    return units;
}

/**
 * The polygons of a chosen location, by its Master Data id. First the unit
 * itself (a woreda in the woreda file, a region in the region file), then the
 * units whose parent it is (a zone: its woredas, by the boundary file's parent
 * property). Gen1 codes (openg2p-data #97) do not nest, so these match ids
 * exactly. Only for an older pack whose codes nest (ET04 > ET0408 > ET040801):
 * the units whose code starts with the id, else the one whose code starts the
 * id, the longest (a kebele: its woreda). None when the id matches nothing.
 */
export function unitsOf(
    units: BoundaryUnit[],
    id: string,
    pcodeProperty = 'pcode',
    parentProperty = 'parent_pcode',
): BoundaryUnit[] {
    if (!id) return [];
    const code = (unit: BoundaryUnit) => String(unit.properties[pcodeProperty] ?? '');
    const own = units.filter((unit) => code(unit) === id);
    if (own.length) return own;
    const children = units.filter((unit) => String(unit.properties[parentProperty] ?? '') === id);
    if (children.length) return children;
    const within = units.filter((unit) => code(unit) !== '' && code(unit).startsWith(id));
    if (within.length) return within;
    let best: BoundaryUnit | null = null;
    for (const unit of units) {
        const own = code(unit);
        if (own && id.startsWith(own) && (!best || own.length > code(best).length)) best = unit;
    }
    return best ? [best] : [];
}

/**
 * The boundary file of another level: the configured URL with its `level` query
 * parameter set (/api/master-data/geo-boundary?level=woreda -> ?level=zone).
 * Null when the URL has no `level` parameter, so only the configured file is used.
 */
export function boundaryUrl(url: string, level: string): string | null {
    const [path, query = ''] = url.split('?', 2);
    const params = new URLSearchParams(query);
    if (!params.has('level') || !level) return null;
    params.set('level', level);
    return `${path}?${params.toString()}`;
}

/** One box around the units: [west, south, east, north], or null for none. */
export function extent(units: BoundaryUnit[]): [number, number, number, number] | null {
    if (!units.length) return null;
    const box: [number, number, number, number] = [Infinity, Infinity, -Infinity, -Infinity];
    for (const { bbox } of units) {
        box[0] = Math.min(box[0], bbox[0]);
        box[1] = Math.min(box[1], bbox[1]);
        box[2] = Math.max(box[2], bbox[2]);
        box[3] = Math.max(box[3], bbox[3]);
    }
    return box;
}

type Load = (url: string) => Promise<BoundaryUnit[]>;
const quietly = (load: Load, url: string) => load(url).catch(() => [] as BoundaryUnit[]);

/** The `level` query parameter of a boundary URL ('' when it has none). */
export function levelOf(url: string): string {
    return new URLSearchParams(url.split('?', 2)[1] ?? '').get('level') ?? '';
}

/**
 * The unit under a point: in the configured file (the woredas), else in the
 * files of the levels above it, nearest first (`levelsUp`: zone, region). Not
 * every unit has a polygon (openg2p-data #97 drew 613 of 1184 woredas), so a
 * pin on an undrawn woreda still finds its zone or region.
 */
export async function unitUnderPin(
    url: string,
    levelsUp: string[],
    lat: number,
    lon: number,
    load: Load = loadBoundaries,
): Promise<BoundaryUnit | null> {
    const sources = [url, ...levelsUp.map((level) => boundaryUrl(url, level)).filter((source): source is string => !!source)];
    for (const source of sources) {
        const found = unitAt(await quietly(load, source), lat, lon);
        if (found) return found;
    }
    return null;
}

/**
 * The box of a chosen location: its deepest level that has polygons, read
 * from that level's own file (a region from the region file), else from the
 * configured file (a zone without its own polygon: its woredas). A kebele, which
 * has none, shows its woreda. Null when nothing in the chain is drawn.
 */
export async function areaOf(
    chain: { level?: string; level_mnemonic?: string; level_value_id: string }[],
    url: string,
    pcodeProperty = 'pcode',
    parentProperty = 'parent_pcode',
    load: Load = loadBoundaries,
): Promise<[number, number, number, number] | null> {
    for (let i = chain.length - 1; i >= 0; i--) {
        const id = String(chain[i]!.level_value_id ?? '');
        if (!id) continue;
        const level = String(chain[i]!.level_mnemonic ?? chain[i]!.level ?? '').toLowerCase();
        for (const source of new Set([boundaryUrl(url, level) ?? url, url])) {
            const box = extent(unitsOf(await quietly(load, source), id, pcodeProperty, parentProperty));
            if (box) return box;
        }
    }
    return null;
}
