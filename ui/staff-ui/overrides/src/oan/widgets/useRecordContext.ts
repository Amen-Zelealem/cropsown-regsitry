'use client';

/*
 * What the crop rows need from their crop record, on every page that shows them. The Harvest rows
 * store no season, so they show the record's production season: in the intake form, on older records,
 * in change requests and in the version history. A page of the register gives each tab only its own
 * sections; there the farmer, crop year and season are read from the record once, so that a row
 * edited on it fills itself as in the intake form.
 */
import { useEffect, useMemo, useState } from 'react';
import { HARVEST_REGISTER, STAGE_REGISTERS } from './farmRows';
import { CROP_SOWN_REGISTER, sectionRecords, type Handler } from './lookups';
import { rowsWithSeason } from './rowRules';

type Row = Record<string, any>;

const CONTEXT = ['farmer_id', 'fayda_fan_id', 'crop_year', 'production_season'];
const ROW_REGISTERS = [HARVEST_REGISTER, ...Object.values(STAGE_REGISTERS).flatMap(({ rows, cluster }) => [rows, cluster ?? rows])];

// The two sides of a change request ask at the same time: once is enough.
const asked = new Map<string, Promise<Row | undefined>>();
function cropRecord(request: Handler, recordId: string): Promise<Row | undefined> {
    let answer = asked.get(recordId);
    if (!answer) {
        answer = sectionRecords(request, CROP_SOWN_REGISTER, recordId, CROP_SOWN_REGISTER).then(([record]) => record);
        asked.set(recordId, answer);
        const done = () => asked.delete(recordId);
        answer.then(done, done);
    }
    return answer;
}

export function useRecordContext(
    data: Row | undefined,
    hostContext: Record<string, string | undefined> | undefined,
    request: Handler,
): Row | undefined {
    const recordId = hostContext?.subject_register_id === CROP_SOWN_REGISTER ? hostContext.internal_record_id : undefined;
    const wants = !!recordId && !!data && !data[CROP_SOWN_REGISTER]?.production_season && ROW_REGISTERS.some((register) => register in data);
    const [record, setRecord] = useState<{ id: string; row: Row } | null>(null);
    useEffect(() => {
        if (!wants || !recordId) return;
        let current = true;
        cropRecord(request, recordId)
            .then((row) => current && row && setRecord({ id: recordId, row }))
            .catch(() => undefined); // the season stays empty, as before
        return () => {
            current = false;
        };
    }, [recordId, request, wants]);

    return useMemo(() => {
        if (!data) return data;
        const read = record && record.id === recordId ? record.row : null;
        const own = read && wants
            ? { ...data, [CROP_SOWN_REGISTER]: { ...Object.fromEntries(CONTEXT.map((name) => [name, read[name]])), ...data[CROP_SOWN_REGISTER] } }
            : data;
        return rowsWithSeason(own, HARVEST_REGISTER, own[CROP_SOWN_REGISTER]?.production_season) ?? own;
    }, [data, record, recordId, wants]);
}
