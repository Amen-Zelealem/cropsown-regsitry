// The Master Data chain of the unit under the map pin, from the country down, as
// the geo hierarchy widget saves it. Ancestors and names come from Master Data,
// never from the boundary file, so a unit moved to a new parent gets the new one.

export type GeoLevel = { level_id: string; level_mnemonic: string; parent_level_id?: string | null };
export type GeoValue = { level_value_id: string; level_value_mnemonic?: string; parent_level_value_id?: string | null };
export type HierarchyEntry = {
    level_id: string;
    level: string;
    level_mnemonic: string;
    level_value_id: string;
    level_value_mnemonic: string;
};
/** The values of a level under one parent ('' for the top level). */
export type ValuesOf = (levelId: string, parent: string) => Promise<GeoValue[]>;

/**
 * The chain from the country down to `pcode`, or [] when Master Data has no such
 * chain (a partial one would be a guess).
 *
 * Gen1 codes (openg2p-data #97) do not nest: woreda 100802 is in zone ET0724,
 * zone 705 in region ET08. So at each level the next unit is chosen by its id:
 *   1. the unit itself;
 *   2. a known ancestor (`hints`: the boundary file's parent of the unit, its zone);
 *   3. the one child whose own children hold the unit or a known ancestor (the
 *      region: its zones are read, the zone hint found among them);
 *   4. for an older pack whose codes nest (ET04 > ET0408 > ET040801), the child
 *      whose code starts the unit's;
 *   5. the only child (one country).
 */
export async function masterDataChain(
    levels: GeoLevel[],
    valuesOf: ValuesOf,
    pcode: string,
    hints: string[] = [],
): Promise<HierarchyEntry[]> {
    const known = new Set([pcode, ...hints].filter(Boolean));
    const chain: HierarchyEntry[] = [];
    let parentLevel: string | null = null;
    let parent = '';
    while (parent !== pcode) {
        const level = levels.find((item) => (item.parent_level_id ?? null) === parentLevel);
        if (!level) break;
        const values = await valuesOf(level.level_id, parent);
        const id = (value: GeoValue) => String(value.level_value_id);
        let value =
            values.find((item) => id(item) === pcode) ??
            values.find((item) => known.has(id(item)));
        const below = levels.find((item) => (item.parent_level_id ?? null) === level.level_id);
        if (!value && below && values.length > 1) {
            for (const item of values) {
                const children = await valuesOf(below.level_id, id(item));
                if (children.some((child) => known.has(id(child)))) {
                    value = item;
                    break;
                }
            }
        }
        value ??= values.find((item) => pcode.startsWith(id(item)));
        if (!value && values.length === 1) value = values[0];
        if (!value) break;
        chain.push({
            level_id: level.level_id,
            level: level.level_mnemonic,
            level_mnemonic: level.level_mnemonic,
            level_value_id: value.level_value_id,
            level_value_mnemonic: value.level_value_mnemonic ?? value.level_value_id,
        });
        parentLevel = level.level_id;
        parent = id(value);
    }
    return parent === pcode ? chain : [];
}

/**
 * The level names above `mnemonic`, nearest first, without the top level (the
 * country): woreda -> [zone, region].
 */
export function levelsAbove(levels: GeoLevel[], mnemonic: string): string[] {
    const names: string[] = [];
    let level = levels.find((item) => item.level_mnemonic.toLowerCase() === mnemonic.toLowerCase());
    while (level?.parent_level_id) {
        const parent = levels.find((item) => item.level_id === level!.parent_level_id);
        if (!parent?.parent_level_id) break;
        names.push(parent.level_mnemonic.toLowerCase());
        level = parent;
    }
    return names;
}
