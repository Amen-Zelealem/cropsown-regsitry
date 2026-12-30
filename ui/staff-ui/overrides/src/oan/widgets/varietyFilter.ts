// Variety by crop: SEED_VARIETY values carry their crop in attributes.crop. Pure helpers for the
// Variety and Crop columns of a table row dialog; useVarietyFilter.ts and useCropFilter.ts use them.
import type { CropValue, Option } from './cropFilter';

const text = (value: unknown) => (value === null || value === undefined ? '' : String(value).trim());
const bare = (code: unknown) => text(code).toUpperCase().replace(/[\s_]+/g, '_').replace(/^CROP_/, '').replace(/^COMMODITY_/, '');
const cropOf = (variety: CropValue | undefined) => bare(variety?.attributes?.crop);

export const everyOption = (values: CropValue[]): Option[] =>
    values.map((value) => ({ value: text(value.value_code), label: text(value.value_display) || text(value.value_code) }));

export const sameOptions = (a: Option[] | undefined, b: Option[]): boolean =>
    a === b || (!!a && a.length === b.length && a.every((option, i) => option.value === b[i].value && option.label === b[i].label));

// Whether this Master Data says which crop a variety is of; else the full list stays.
export const namesCrops = (varieties: CropValue[]) => varieties.some((variety) => cropOf(variety) !== '');

// Whether the Variety select waits disabled until a crop is chosen: never when Master Data is
// unavailable/unlinked, and never when the row already holds a variety.
export const isVarietyBlocked = (
    enabled: boolean,
    unavailable: boolean,
    crop: unknown,
    variety: unknown,
): boolean => enabled && !unavailable && text(crop) === '' && text(variety) === '';

// The varieties of a crop. An older row's own variety stays listed.
export function varietyOptions(varieties: CropValue[], crop: unknown, current?: unknown): Option[] {
    const wanted = bare(crop);
    const kept = text(current);
    return everyOption(varieties
        .filter((variety) => (wanted !== '' && cropOf(variety) === wanted) || (kept !== '' && text(variety.value_code) === kept)));
}

// After the crop changed: is the chosen variety one of it?
export function varietyFits(varieties: CropValue[], variety: unknown, crop: unknown): boolean {
    const code = text(variety);
    if (!code) return true;
    return bare(crop) !== '' && cropOf(varieties.find((value) => text(value.value_code) === code)) === bare(crop);
}

// The category of a crop, to fill it when the crop came without one.
export const categoryOfCrop = (crops: CropValue[], crop: unknown) =>
    text(crops.find((value) => bare(value.value_code) === bare(crop))?.attributes?.category);
