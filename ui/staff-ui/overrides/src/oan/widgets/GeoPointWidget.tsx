'use client';

import { useCallback, useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
    getValueByPath,
    setValueByPath,
    setValues,
    useBaseWidget,
    useWidgetContext,
    type WidgetRootState,
} from '@openg2p/registry-widgets';
import { levelOf, unitUnderPin } from './boundaries';
import { levelsAbove, masterDataChain, type GeoLevel, type HierarchyEntry } from './geoChain';
import { useRow } from './RowFill';

type Config = Record<string, any>;

type Boundaries = {
    url: string;
    pcodeProperty?: string;
    parentProperty?: string;
    geoSource: { service: string; method?: string; levelsEndpoint: string; valuesEndpoint: string };
};
type Handler = (service: string, endpoint: string, method: string, params: Record<string, unknown>) => Promise<unknown>;

/**
 * Table-row mode. In a table's row dialog each cell keeps its value under its own
 * id (`<table>-dlg-<n>-<column>`) and widgets get no data path, so a map column
 * names the row's columns instead, in "oan-row-paths":
 *   {latitude, longitude, altitude?, levels?: {<geo level_id>: <column>}}
 * The pin then writes the row's latitude and longitude (as text, as the columns
 * hold them) and, with levels, the Master Data id of each level under the pin
 * (e.g. {"l1": "region", "l2": "zone", "l3": "woreda", "l4": "kebele"}); a level
 * the boundaries do not reach (the kebele) is cleared, to be chosen.
 */
type RowMode = { paths: Record<string, string>; levels: Record<string, string> };
export function rowMode(config: Config): RowMode | null {
    const spec = config['oan-row-paths'];
    const widgetId = String(config['widget-id'] ?? '');
    const column = String(config['column-key'] ?? '');
    if (!spec || !column || !widgetId.includes('-dlg-') || !widgetId.endsWith(`-${column}`)) return null;
    const prefix = widgetId.slice(0, widgetId.length - column.length);
    const paths: Record<string, string> = {};
    for (const key of ['latitude', 'longitude', 'altitude']) {
        if (spec[key]) paths[key] = `${prefix}${spec[key]}`;
    }
    const levels: Record<string, string> = {};
    for (const [levelId, levelColumn] of Object.entries((spec.levels ?? {}) as Record<string, string>)) {
        levels[levelId] = `${prefix}${levelColumn}`;
    }
    return { paths, levels };
}

const TILE = 256;
const DEFAULTS = {
    tileUrl: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '© OpenStreetMap contributors',
    center: [9.145, 40.4897] as [number, number],
    zoom: 6,
    pinZoom: 15,
    minZoom: 2,
    maxZoom: 19,
    height: 320,
};

const LABELS: Record<string, string> = {
    oan_map_use_my_location: 'Use my location',
    oan_map_clear: 'Clear pin',
    oan_map_hint: 'Use my location fills the latitude and longitude from this device. Drag to move the map, scroll or use + and - to zoom.',
    oan_map_locating: 'Finding your location...',
    oan_map_no_location: 'Your location is not available on this device. Check that location is switched on, then choose Use my location to try again.',
    oan_map_location_refused:
        'Location access was refused. Allow location for this site in your browser settings, then choose Use my location to try again.',
    oan_map_location_timeout: 'Your location could not be found in time. Move to an open area, then choose Use my location to try again.',
    oan_map_location_invalid: 'The location this device gave is not valid. Choose Use my location to try again.',
    oan_map_latitude: 'Latitude',
    oan_map_longitude: 'Longitude',
    oan_map_altitude: 'Altitude (metres)',
    oan_map_outside: 'The pin is outside the country. Place it at the record location.',
    oan_map_no_boundaries: 'The location could not be filled from the map. Choose it in the location fields.',
};

// Web Mercator, in pixels of a world 256 * 2^zoom wide.
const project = (lat: number, lon: number, zoom: number) => {
    const world = TILE * 2 ** zoom;
    const sin = Math.min(Math.max(Math.sin((lat * Math.PI) / 180), -0.9999), 0.9999);
    return { x: ((lon + 180) / 360) * world, y: (0.5 - Math.log((1 + sin) / (1 - sin)) / (4 * Math.PI)) * world };
};

const unproject = (x: number, y: number, zoom: number) => {
    const world = TILE * 2 ** zoom;
    const lon = (x / world) * 360 - 180;
    const lat = (Math.atan(Math.sinh(Math.PI * (1 - (2 * y) / world))) * 180) / Math.PI;
    return { lat, lon: ((((lon + 180) % 360) + 360) % 360) - 180 };
};

const num = (value: unknown): number | null => {
    if (value === null || value === undefined || value === '') return null;
    const n = Number(value);
    return Number.isFinite(n) ? n : null;
};

const round = (value: number, places: number) => Number(value.toFixed(places));

const clamp = (value: number, low: number, high: number) => Math.min(Math.max(value, low), high);

// Master Data answers in the registry's envelope, read as the geo hierarchy widget reads it.
type GeoRow = {
    level_id: string;
    level_mnemonic: string;
    parent_level_id?: string | null;
    level_value_id: string;
    level_value_mnemonic?: string;
};
type Envelope = { response_payload?: unknown; response_body?: { response_payload?: unknown } } | GeoRow[] | null;

const payload = (response: unknown): GeoRow[] => {
    const body = response as Envelope;
    if (Array.isArray(body)) return body;
    if (Array.isArray(body?.response_payload)) return body.response_payload as GeoRow[];
    if (Array.isArray(body?.response_body?.response_payload)) return body.response_body.response_payload as GeoRow[];
    return [];
};

const parseHierarchy = (raw: unknown): HierarchyEntry[] => {
    try {
        const value = typeof raw === 'string' ? (raw ? JSON.parse(raw) : null) : raw;
        return Array.isArray(value?.hierarchy) ? value.hierarchy : [];
    } catch {
        return [];
    }
};

// Master Data's levels and the values under each parent, read once per page.
const geoReads = new Map<string, Promise<GeoRow[]>>();
function geoRead(request: Handler, source: Boundaries['geoSource'], endpoint: string, params: Record<string, unknown>) {
    const key = JSON.stringify([source.service, endpoint, params]);
    let rows = geoReads.get(key);
    if (!rows) {
        rows = request(source.service, endpoint, source.method ?? 'POST', params).then(payload);
        rows.catch(() => geoReads.delete(key));
        geoReads.set(key, rows);
    }
    return rows;
}

async function elevationAt(urlTemplate: string, lat: number, lon: number): Promise<number | null> {
    try {
        const url = urlTemplate.replace('{lat}', String(lat)).replace('{lon}', String(lon));
        const response = await fetch(url);
        if (!response.ok) return null;
        const body = await response.json();
        return num(Array.isArray(body?.elevation) ? body.elevation[0] : body?.elevation ?? body?.results?.[0]?.elevation);
    } catch {
        return null;
    }
}

/**
 * Pin a place on an OpenStreetMap map and get its latitude, longitude and
 * altitude, as the ODK form's map question does. Click the map to place the
 * pin, drag to pan, scroll or +/- to zoom, or use the device's position. The
 * altitude is the device's when it reports one, otherwise the ground elevation
 * at the pin from "elevationUrl" (when configured). The three values can also
 * be typed.
 *
 * With "bounds" the map and the pin stay inside that box (Crop sets the whole world,
 * -90..90 and -180..180, so any place a device reports can be kept). With "boundaries" the pin
 * also fills the location hierarchy: "url" serves one level's polygons (Master
 * Data's, seeded from the country pack), the polygon under the pin gives a
 * unit id (a woreda, or where no woreda is drawn its zone or region, from the
 * same URL with another "level"), its chain from the country down is read from
 * Master Data by id (geoChain.ts: Gen1 codes do not nest, so the polygon's
 * parent, "parentProperty", helps find it), and the chain is saved where the
 * geo hierarchy widget keeps it. That widget then
 * shows it and asks only for the levels below (the kebele, which has no
 * polygons). Where there is no polygon, nothing is filled.
 *
 * Section metadata:
 *   widget: "oan-geo-point"
 *   widget-data-path: {latitude, longitude, altitude, hierarchy, location}
 *     (hierarchy and location: the geo hierarchy widget's own two paths)
 *   widget-data-format: {tileUrl, attribution, center: [lat, lon], zoom, pinZoom,
 *                        minZoom, maxZoom, height, elevationUrl ("...{lat}...{lon}..."),
 *                        bounds: [[south, west], [north, east]],
 *                        boundaries: {url, pcodeProperty (default "pcode"),
 *                                     parentProperty (default "parent_pcode"),
 *                                     geoSource: {service, method, levelsEndpoint, valuesEndpoint}}}
 */
export function GeoPointWidget({ config }: { config: Config }) {
    // The land's place in a crop row comes with the land (RowFill.tsx).
    const grey = useRow(config)?.isGrey(config);
    const dispatch = useDispatch();
    const { t, schemaData, dataSourceRequestHandler } = useWidgetContext();
    const values = useSelector((state: WidgetRootState) => state.widget.values);
    const row = useMemo(() => rowMode(config), [config]);
    const paths = (row?.paths ?? config['widget-data-path'] ?? {}) as Record<string, string>;
    const format = { ...DEFAULTS, ...(config['widget-data-format'] ?? {}) };
    const base = useBaseWidget({ config: { ...config, 'widget-data-path': paths.latitude } as never });
    const readonly = config['widget-readonly'] === true || !base.isEnabled || !!grey;

    const label = useCallback(
        (key: string) => {
            const fallback = LABELS[key] ?? key;
            const text = t ? t(key, { defaultValue: fallback }) : fallback;
            return !text || text === key ? fallback : text;
        },
        [t],
    );

    const read = (path?: string) =>
        path ? num(getValueByPath(values, path) ?? getValueByPath(schemaData ?? {}, path)) : null;
    // The stored text, shown as it is stored (the fields are never typed into).
    const shown = (path?: string) => {
        const value = path ? getValueByPath(values, path) ?? getValueByPath(schemaData ?? {}, path) : null;
        return value === null || value === undefined ? '' : String(value);
    };
    const lat = read(paths.latitude);
    const lon = read(paths.longitude);
    const pinned = lat !== null && lon !== null;

    const box = useRef<HTMLDivElement>(null);
    const [width, setWidth] = useState(600);
    const bounds = format.bounds as [[number, number], [number, number]] | undefined;
    const boundsKey = JSON.stringify(bounds ?? null);
    const within = useCallback(
        (point: { lat: number; lon: number }) =>
            !bounds ||
            (point.lat >= bounds[0][0] && point.lat <= bounds[1][0] && point.lon >= bounds[0][1] && point.lon <= bounds[1][1]),
        // eslint-disable-next-line react-hooks/exhaustive-deps
        [boundsKey],
    );
    // The centre stays inside the bounds, so the map cannot be panned away.
    type View = { center: { lat: number; lon: number }; zoom: number };
    const fit = useCallback(
        (v: View): View =>
            bounds
                ? { ...v, center: { lat: clamp(v.center.lat, bounds[0][0], bounds[1][0]), lon: clamp(v.center.lon, bounds[0][1], bounds[1][1]) } }
                : v,
        // eslint-disable-next-line react-hooks/exhaustive-deps
        [boundsKey],
    );
    const [view, setRawView] = useState<View>(() => ({
        center: pinned ? { lat: lat!, lon: lon! } : { lat: format.center[0], lon: format.center[1] },
        zoom: pinned ? format.pinZoom : format.zoom,
    }));
    const setView = useCallback(
        (next: View | ((v: View) => View)) => setRawView((v) => fit(typeof next === 'function' ? next(v) : next)),
        [fit],
    );
    const [status, setStatus] = useState<string | null>(null);

    // Centre on a stored pin once it arrives (the record loads after mount).
    const centred = useRef(pinned);
    useEffect(() => {
        if (pinned && !centred.current) {
            centred.current = true;
            setView({ center: { lat: lat!, lon: lon! }, zoom: format.pinZoom });
        }
    }, [pinned, lat, lon, format.pinZoom]);

    useEffect(() => {
        const element = box.current;
        if (!element) return;
        const observer = new ResizeObserver(([entry]) => entry && setWidth(entry.contentRect.width));
        observer.observe(element);
        return () => observer.disconnect();
    }, []);

    const height = Number(format.height);
    const clampZoom = (z: number) => Math.min(Math.max(z, Number(format.minZoom)), Number(format.maxZoom));
    const centre = project(view.center.lat, view.center.lon, view.zoom);
    const origin = { x: centre.x - width / 2, y: centre.y - height / 2 };

    const write = useCallback(
        (next: { latitude?: number | null; longitude?: number | null; altitude?: number | null }) => {
            let patch: Record<string, unknown> = {};
            for (const [key, value] of Object.entries(next)) {
                const path = paths[key];
                // A table row's latitude and longitude columns hold text.
                const stored = row && value !== null && value !== undefined ? String(value) : value;
                if (path) patch = setValueByPath(patch, path, stored);
            }
            dispatch(setValues(patch as never));
            base.onBlur?.();
        },
        [base, dispatch, paths, row],
    );

    // The location hierarchy under the pin, saved for the geo hierarchy widget.
    const boundaries = format.boundaries as Boundaries | undefined;
    const fillLocation = useCallback(
        async (point: { lat: number; lon: number }) => {
            const rowLevels = row && Object.keys(row.levels).length > 0 ? row.levels : null;
            if (!boundaries?.url || !(paths.hierarchy || rowLevels) || !dataSourceRequestHandler) return;
            try {
                const request = dataSourceRequestHandler as Handler;
                const source = boundaries.geoSource;
                const levels = (await geoRead(request, source, source.levelsEndpoint, { current_page: 1, page_size: 100 })) as GeoLevel[];
                // The woreda under the pin, else (an undrawn woreda) its zone or region.
                const unit = await unitUnderPin(boundaries.url, levelsAbove(levels, levelOf(boundaries.url)), point.lat, point.lon);
                if (!unit) {
                    setStatus(label('oan_map_no_boundaries'));
                    return;
                }
                const pcode = String(unit.properties[boundaries.pcodeProperty ?? 'pcode'] ?? '');
                // Its parent in the boundary file helps find it in Master Data (Gen1 codes do not nest).
                const hint = String(unit.properties[boundaries.parentProperty ?? 'parent_pcode'] ?? '');
                const valuesOf = (levelId: string, parent: string) =>
                    geoRead(request, source, source.valuesEndpoint, {
                        current_page: 1,
                        page_size: 500,
                        level_id: levelId,
                        parent_level_value_id: parent,
                    });
                const chain = pcode ? await masterDataChain(levels, valuesOf, pcode, hint ? [hint] : []) : [];
                const last = chain[chain.length - 1];
                if (!last) {
                    setStatus(label('oan_map_no_boundaries'));
                    return;
                }
                setStatus(chain.slice(1).map((entry) => entry.level_value_mnemonic).join(' / '));
                if (rowLevels) {
                    // The same unit as before: keep what was chosen below it.
                    const lastCell = rowLevels[last.level_id];
                    if (lastCell && (values as Record<string, unknown>)[lastCell] === last.level_value_id) return;
                    const rowPatch: Record<string, unknown> = {};
                    for (const [levelId, cell] of Object.entries(rowLevels)) {
                        const entry = chain.find((item) => item.level_id === levelId);
                        // A level below the unit (the kebele) is still to be chosen.
                        rowPatch[cell] = entry ? entry.level_value_id : null;
                    }
                    dispatch(setValues(rowPatch as never));
                    return;
                }
                const raw = getValueByPath(values, paths.hierarchy) ?? getValueByPath(schemaData ?? {}, paths.hierarchy);
                // The same unit as before: keep what was chosen below it.
                if (parseHierarchy(raw).some((entry) => entry.level_value_id === last.level_value_id)) return;
                const document = { hierarchy: chain, lowest_level_value_id: last.level_value_id };
                let patch: Record<string, unknown> = setValueByPath(
                    {},
                    paths.hierarchy,
                    typeof raw === 'string' ? JSON.stringify(document) : document,
                );
                // The levels below are still to be chosen.
                if (paths.location) patch = setValueByPath(patch, paths.location, null);
                dispatch(setValues(patch as never));
            } catch {
                setStatus(label('oan_map_no_boundaries'));
            }
        },
        [boundaries, dataSourceRequestHandler, dispatch, label, paths.hierarchy, paths.location, row, schemaData, values],
    );

    const pin = useCallback(
        async (point: { lat: number; lon: number }, altitude: number | null = null) => {
            if (!(point.lat >= -90 && point.lat <= 90 && point.lon >= -180 && point.lon <= 180)) {
                setStatus(label('oan_map_location_invalid'));
                return;
            }
            if (!within(point)) {
                setStatus(label('oan_map_outside'));
                return;
            }
            setStatus(null);
            // The device's own value, whole: no rounding, no padding.
            write({ latitude: point.lat, longitude: point.lon, ...(altitude !== null ? { altitude: round(altitude, 1) } : {}) });
            void fillLocation(point);
            if (altitude === null && format.elevationUrl) {
                const elevation = await elevationAt(String(format.elevationUrl), point.lat, point.lon);
                if (elevation !== null) write({ altitude: round(elevation, 1) });
            }
        },
        [fillLocation, format.elevationUrl, label, within, write],
    );

    // Drag to pan. Neither a click nor a drag moves the pin: only the device's location does.
    const drag = useRef<{ x: number; y: number; origin: typeof origin; moved: boolean } | null>(null);
    const onPointerDown = (event: ReactPointerEvent<HTMLDivElement>) => {
        if ((event.target as HTMLElement).closest('button')) return;
        event.currentTarget.setPointerCapture(event.pointerId);
        drag.current = { x: event.clientX, y: event.clientY, origin, moved: false };
    };
    const onPointerMove = (event: ReactPointerEvent<HTMLDivElement>) => {
        const start = drag.current;
        if (!start) return;
        const dx = event.clientX - start.x;
        const dy = event.clientY - start.y;
        if (!start.moved && Math.hypot(dx, dy) < 4) return;
        start.moved = true;
        const c = unproject(start.origin.x - dx + width / 2, start.origin.y - dy + height / 2, view.zoom);
        setView((v) => ({ ...v, center: c }));
    };
    const onPointerUp = () => {
        drag.current = null;
    };

    // Zoom about the cursor. A native listener, so the page does not scroll.
    const zoomAt = useCallback(
        (delta: number, px?: number, py?: number) => {
            setView((v) => {
                const zoom = clampZoom(v.zoom + delta);
                if (zoom === v.zoom) return v;
                const c = project(v.center.lat, v.center.lon, v.zoom);
                const ox = (px ?? width / 2) - width / 2;
                const oy = (py ?? height / 2) - height / 2;
                const anchor = unproject(c.x + ox, c.y + oy, v.zoom);
                const a = project(anchor.lat, anchor.lon, zoom);
                return { zoom, center: unproject(a.x - ox, a.y - oy, zoom) };
            });
        },
        // eslint-disable-next-line react-hooks/exhaustive-deps
        [width, height, format.minZoom, format.maxZoom, setView],
    );
    useEffect(() => {
        const element = box.current;
        if (!element) return;
        const onWheel = (event: WheelEvent) => {
            event.preventDefault();
            const rect = element.getBoundingClientRect();
            zoomAt(event.deltaY < 0 ? 1 : -1, event.clientX - rect.left, event.clientY - rect.top);
        };
        element.addEventListener('wheel', onWheel, { passive: false });
        return () => element.removeEventListener('wheel', onWheel);
    }, [zoomAt]);

    const tiles = useMemo(() => {
        const n = 2 ** view.zoom;
        const list: { key: string; src: string; left: number; top: number }[] = [];
        for (let ty = Math.floor(origin.y / TILE); ty <= Math.floor((origin.y + height) / TILE); ty++) {
            if (ty < 0 || ty >= n) continue;
            for (let tx = Math.floor(origin.x / TILE); tx <= Math.floor((origin.x + width) / TILE); tx++) {
                const wrapped = ((tx % n) + n) % n;
                list.push({
                    key: `${view.zoom}/${tx}/${ty}`,
                    src: String(format.tileUrl).replace('{z}', String(view.zoom)).replace('{x}', String(wrapped)).replace('{y}', String(ty)),
                    left: tx * TILE - origin.x,
                    top: ty * TILE - origin.y,
                });
            }
        }
        return list;
    }, [format.tileUrl, height, origin.x, origin.y, view.zoom, width]);

    const marker = pinned ? project(lat!, lon!, view.zoom) : null;

    const locateDevice = () => {
        if (!navigator.geolocation) {
            setStatus(label('oan_map_no_location'));
            return;
        }
        setStatus(label('oan_map_locating'));
        navigator.geolocation.getCurrentPosition(
            ({ coords }) => {
                setView({ center: { lat: coords.latitude, lon: coords.longitude }, zoom: Number(format.pinZoom) });
                void pin({ lat: coords.latitude, lon: coords.longitude }, coords.altitude ?? null);
            },
            (error) =>
                setStatus(
                    label(
                        error.code === error.PERMISSION_DENIED
                            ? 'oan_map_location_refused'
                            : error.code === error.TIMEOUT
                              ? 'oan_map_location_timeout'
                              : 'oan_map_no_location',
                    ),
                ),
            { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 },
        );
    };

    const locateButton = (
        <button type="button" className="oan-geo-locate" onClick={locateDevice}>
            {label('oan_map_use_my_location')}
        </button>
    );
    const clearButton = pinned ? (
        <button type="button" onClick={() => write({ latitude: null, longitude: null, altitude: null })}>
            {label('oan_map_clear')}
        </button>
    ) : null;
    const title = config['widget-label'] ? label(String(config['widget-label'])) : '';

    return (
        <div className={`mb-[10px] oan-geo${row ? ' oan-geo-row' : ''}`}>
            <style>{`
                /* In a table row dialog (two fields a row) the map takes the whole row,
                   so the row's Latitude and Longitude sit side by side under it. */
                .dialog-table-field:has(.oan-geo-row) { grid-column: 1 / -1; }
                .oan-geo-title { font-weight: 500; margin-bottom: 6px; color: var(--owt-color-text, #111827); }
                .oan-geo-map {
                    position: relative; overflow: hidden; border-radius: 10px; touch-action: none; user-select: none;
                    border: 1px solid var(--owt-color-border, #d1d5db); background: #e5e3df; cursor: grab;
                }
                .oan-geo-map img.tile { position: absolute; width: ${TILE}px; height: ${TILE}px; pointer-events: none; }
                .oan-geo-pin { position: absolute; width: 26px; height: 26px; margin: -26px 0 0 -13px; pointer-events: none; }
                .oan-geo-zoom { position: absolute; top: 8px; right: 8px; display: flex; flex-direction: column; gap: 4px; }
                .oan-geo-zoom button, .oan-geo-actions button, .oan-geo-fields button {
                    min-width: 30px; height: 30px; padding: 0 10px; font-size: 14px; cursor: pointer;
                    border-radius: var(--owt-btn-border-radius, 6px); background: var(--owt-btn-secondary-bg, #fff);
                    color: var(--owt-btn-secondary-color, #374151); border: 1px solid var(--owt-btn-secondary-border, #d1d5db);
                }
                .oan-geo-attr { position: absolute; right: 0; bottom: 0; padding: 1px 6px; font-size: 11px; background: rgba(255,255,255,.8); }
                .oan-geo-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 8px; }
                .oan-geo-fields { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 8px; align-items: flex-end; }
                .oan-geo-status { margin-top: 6px; }
                .oan-geo-fields label { display: flex; flex-direction: column; font-size: 13px; color: var(--owt-color-text-muted, #6b7280); }
                .oan-geo-fields input {
                    background: var(--owt-color-surface-muted, #f3f4f6); cursor: default;
                    height: 30px; width: 150px; padding: 0 8px; border-radius: 10px; font-size: 14px;
                    border: 1px solid var(--owt-color-border, #d1d5db); color: var(--owt-color-text, #111827);
                }
                .oan-geo-hint { font-size: 12px; color: var(--owt-widget-helptext-color, #6b7280); }
            `}</style>
            {title && <div className="oan-geo-title owt-field-label">{title}</div>}
            <div
                ref={box}
                className="oan-geo-map"
                style={{ height }}
                onPointerDown={onPointerDown}
                onPointerMove={onPointerMove}
                onPointerUp={onPointerUp}
                onPointerCancel={() => (drag.current = null)}
            >
                {tiles.map((tile) => (
                    <img key={tile.key} className="tile" src={tile.src} alt="" draggable={false}
                         style={{ left: tile.left, top: tile.top }} />
                ))}
                {marker && (
                    <svg className="oan-geo-pin" viewBox="0 0 24 24" style={{ left: marker.x - origin.x, top: marker.y - origin.y }}>
                        <path d="M12 0C7 0 3 4 3 9c0 7 9 15 9 15s9-8 9-15c0-5-4-9-9-9z" fill="var(--owt-color-primary, #ed7c22)" stroke="#fff" strokeWidth="1.5" />
                        <circle cx="12" cy="9" r="3.2" fill="#fff" />
                    </svg>
                )}
                <div className="oan-geo-zoom">
                    <button type="button" aria-label="Zoom in" onClick={() => zoomAt(1)}>+</button>
                    <button type="button" aria-label="Zoom out" onClick={() => zoomAt(-1)}>-</button>
                </div>
                <div className="oan-geo-attr">{format.attribution}</div>
            </div>
            {/* Not in a table row: there the row's own Latitude and Longitude columns sit under the
                map, and the button stays with the map. */}
            {!readonly && row && (
                <div className="oan-geo-actions">
                    {locateButton}
                    {clearButton}
                    <span className="oan-geo-hint">{status ?? label('oan_map_hint')}</span>
                </div>
            )}
            {/* In a table row the row's own Latitude and Longitude columns (read-only; the map fills
                them) show the values, so the map draws no boxes of its own there. */}
            {!row && (
                <>
                    <div className="oan-geo-fields">
                        {(['latitude', 'longitude', 'altitude'] as const).map((key) => (
                            <label key={key}>
                                {label(`oan_map_${key}`)}
                                <input type="text" readOnly value={shown(paths[key])} />
                            </label>
                        ))}
                        {!readonly && locateButton}
                        {!readonly && clearButton}
                    </div>
                    {!readonly && <div className="oan-geo-hint oan-geo-status">{status ?? label('oan_map_hint')}</div>}
                </>
            )}
        </div>
    );
}
