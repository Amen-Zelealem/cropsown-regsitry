/*
 * Validation messages in the registry's language.
 *
 * A section's UI schema names its client-side messages by key
 * (patternMessage / minDateMessage: "validation_farmer_id", ...), and the text of
 * each key is in the registry language's domain translation. The pinned widget
 * package shows those values as they are: it never looks them up, so staff saw
 * "validation_farmer_id" under a wrong Farmer ID instead of the sentence.
 *
 * Every widget error reaches the screen through the widget store's setError
 * action, both from a field's own check and from the section check on Next and
 * Submit. translatingStore wraps the store's dispatch and replaces each
 * "validation_*" key in those errors with its translation, whole ("validation_x")
 * or inside a row message ("Row 1, Farmer ID: validation_x"). A key without a
 * translation, and any other text, is left exactly as it was.
 */
import type { WidgetStore } from '@openg2p/registry-widgets';
import { setPreviousLabel } from './widgets/sectionNav';

/** Looks up a translation; returns undefined when there is none. */
export type MessageLookup = (key: string) => string | undefined;

const KEY = /\bvalidation_[a-z0-9_]+\b/g;

export function translateValidationMessage(message: unknown, lookup: MessageLookup): unknown {
    if (typeof message !== 'string' || !message.includes('validation_')) return message;
    return message.replace(KEY, (key) => lookup(key) ?? key);
}

export function translateValidationAction<A>(action: A, lookup: MessageLookup): A {
    const candidate = action as { type?: unknown; payload?: { errors?: unknown } };
    const errors = candidate?.payload?.errors;
    if (candidate?.type !== 'widget/setError' || !Array.isArray(errors)) return action;
    const translated = errors.map((error) => translateValidationMessage(error, lookup));
    if (translated.every((error, index) => error === errors[index])) return action;
    return { ...candidate, payload: { ...candidate.payload, errors: translated } } as A;
}

/** The same store, whose dispatch translates validation message keys first. */
export function translatingStore(store: WidgetStore, lookup: MessageLookup): WidgetStore {
    const dispatch = ((action: unknown) =>
        store.dispatch(translateValidationAction(action, lookup) as never)) as WidgetStore['dispatch'];
    return { ...store, dispatch };
}

/** A lookup over next-intl's translator: raw text, so "{label}" or an apostrophe is never parsed. */
export function nextIntlLookup(t: { has: (key: string) => boolean; raw: (key: string) => unknown }): MessageLookup {
    const lookup: MessageLookup = (key) => {
        if (!t.has(key)) return undefined;
        const text = t.raw(key);
        return typeof text === 'string' && text.trim() ? text : undefined;
    };
    // The registry provider calls this with the screen's translator on every render, so the
    // muted Previous on a form's first section (sectionNav.ts, G2R-919) takes its words here,
    // without another line in Crop's copy of the platform's provider.
    setPreviousLabel(lookup('common.previous') ?? 'Previous');
    return lookup;
}
