// Crop by category, and the crop's details from Master Data (G2R-921, CSR-004, F07).
//
// A Crop column marked "oan-crop-filter" in a table row dialog lists only the crops
// whose Master Data category (the CROP_COMMODITY value's attributes.category) is the
// Crop category chosen in the same row. The mark names the category column and the
// columns the chosen crop fills, each from one of the crop's attributes:
//
//   "oan-crop-filter": {"category": "crop_category",
//                       "fill": {"scientific_name": "scientific_name", ...},
//                       "fill_if_defined": {"cropping_system": "cropping_system"}}
//
// (column -> attribute). A "fill" column whose attribute the crop does not have is
// cleared, so nothing is left over from another crop; a "fill_if_defined" column
// is then left as the user set it. Planned date and area are not
// in the mark, so they stay as typed. These are pure helpers; useCropFilter.ts reads
// and writes the row.

export const CROP_FILTER = 'oan-crop-filter';

type Config = Record<string, any>;
export type CropValue = { value_code?: unknown; value_display?: unknown; attributes?: Record<string, unknown> | null };
export type Option = { value: string; label: string };

export type CropCells = { category: string; fill: Record<string, string>; fillIfDefined: Record<string, string> };

// The sibling cells of the row dialog the crop column works with, or null outside
// a row dialog or without the mark.
export function cropCells(config: Config): CropCells | null {
    const mark = config[CROP_FILTER];
    const widgetId = String(config['widget-id'] ?? '');
    const column = String(config['column-key'] ?? '');
    if (!mark || typeof mark !== 'object' || !mark.category || !column) return null;
    if (!widgetId.includes('-dlg-') || !widgetId.endsWith(`-${column}`)) return null;
    const prefix = widgetId.slice(0, widgetId.length - column.length);
    const cellsOf = (map: unknown) => {
        const out: Record<string, string> = {};
        for (const [target, attribute] of Object.entries((map as Record<string, unknown>) ?? {})) {
            if (typeof attribute === 'string' && attribute) out[`${prefix}${target}`] = attribute;
        }
        return out;
    };
    return { category: `${prefix}${mark.category}`, fill: cellsOf(mark.fill), fillIfDefined: cellsOf(mark.fill_if_defined) };
}

const text = (value: unknown) => (value === null || value === undefined ? '' : String(value).trim());

export const categoryOf = (crop: CropValue | undefined) => text(crop?.attributes?.category);

// Whether this Master Data gives categories at all. An API that returns no attributes does not:
// the Crop list and the row's cells are then left as the platform has them.
export const canFilter = (crops: CropValue[]) => crops.some((crop) => categoryOf(crop) !== '');

// Whether the Crop select waits disabled until a category is chosen: never when Master Data is
// unavailable/uncategorized, never for an earlier record, and never when the row already holds a crop.
export const isCropBlocked = (
    enabled: boolean,
    fullList: boolean,
    earlier: boolean,
    category: unknown,
    crop: unknown,
): boolean => enabled && !fullList && !earlier && text(category) === '' && text(crop) === '';

// The crops of a category, as select options in the list's own order. No category:
// no crops, unless the row already has a crop (an older row), which stays listed.
export function cropOptions(crops: CropValue[], category: unknown, current?: unknown): Option[] {
    const wanted = text(category);
    const kept = text(current);
    return crops
        .filter((crop) => (wanted ? categoryOf(crop) === wanted : kept !== '' && text(crop.value_code) === kept))
        .map((crop) => ({ value: text(crop.value_code), label: text(crop.value_display) || text(crop.value_code) }));
}

// After the category changed: does the chosen crop still belong to it?
export function cropFits(crops: CropValue[], crop: unknown, category: unknown): boolean {
    const code = text(crop);
    if (!code) return true;
    const found = crops.find((value) => text(value.value_code) === code);
    return !!found && categoryOf(found) === text(category);
}

// The values the chosen crop gives its detail cells: the attribute's text, or null to
// clear a "fill" cell; a "fill_if_defined" cell is only set when the crop has a value.
export function cropDetails(
    crops: CropValue[],
    crop: unknown,
    fill: Record<string, string>,
    fillIfDefined: Record<string, string> = {},
): Record<string, string | null> {
    const code = text(crop);
    const found = code ? crops.find((value) => text(value.value_code) === code) : undefined;
    const details: Record<string, string | null> = {};
    for (const [cell, attribute] of Object.entries(fill)) {
        const value = text(found?.attributes?.[attribute]);
        details[cell] = value === '' ? null : value;
    }
    for (const [cell, attribute] of Object.entries(fillIfDefined)) {
        const value = text(found?.attributes?.[attribute]);
        if (value !== '') details[cell] = value;
    }
    return details;
}

// Did this crop and category come with a picked plan (G2R-924)? picked: the cells the pick set.
// The category the plan does not hold only counts in the update that brought the crop.
export function fromPick(
    picked: Record<string, unknown> | undefined,
    cropCell: string,
    categoryCell: string,
    crop: unknown,
    category: unknown,
    cropChanged: boolean,
): boolean {
    if (!picked || text(picked[cropCell]) !== text(crop)) return false;
    return cropChanged || text(picked[categoryCell]) === text(category);
}

// The crop details without the cells still holding what the picked plan put there.
export function keepPicked(
    details: Record<string, string | null>,
    picked: Record<string, unknown>,
    row: Record<string, unknown>,
): Record<string, string | null> {
    return Object.fromEntries(
        Object.entries(details).filter(([cell]) => !(cell in picked) || text(row[cell]) !== text(picked[cell])),
    );
}

// The list the attribute values endpoint answers (the same shapes as the season list).
export function cropList(response: unknown): CropValue[] {
    const body = response as any;
    for (const list of [body, body?.attribute_values, body?.response_payload, body?.response_payload?.attribute_values,
        body?.response_body?.response_payload, body?.response_body?.response_payload?.attribute_values]) {
        if (Array.isArray(list)) return list as CropValue[];
    }
    return [];
}
