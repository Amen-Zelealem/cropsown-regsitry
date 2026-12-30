// Previous/Next of an intake form section, highlighted or muted (G2R-919, CSR-008).
//
// The widget library's IntakeFormLayout draws both buttons with the same muted
// inline style, and leaves Previous out on the first section. Crop's style sheet,
// on the library's own class names, gives an available button a contrasting fill
// with a visible label and arrow. Where Previous is not allowed (the first
// section) a muted Previous stands in its place: it is drawn by CSS only, so
// mouse, touch and keyboard cannot reach it. A button the library disables gets
// the same muted look. The library's buttons, their clicks and the section saving
// are untouched. The stand-in's label is the screen's own translation of
// "common.previous" (setPreviousLabel, called by validationMessages.ts), as the
// library's Previous button uses.

export const STYLE_ID = 'oan-section-nav';
const LABEL_VAR = '--oan-previous-label';

// The library colours Previous with "!important" from a <style> in the body, after
// this sheet, so these selectors must be more specific than its three classes.
const AVAILABLE = '.intake-form-accordion-item .intake-form-edit-controls > .intake-form-prev-btn:not(:disabled), .intake-form-accordion-item .intake-form-edit-controls > .intake-form-save-btn:not(:disabled)';
const MUTED = '.intake-form-edit-controls > .intake-form-prev-btn:disabled, .intake-form-edit-controls > .intake-form-save-btn:disabled';
const NO_PREVIOUS = '.intake-form-edit-controls:not(:has(> .intake-form-prev-btn))::before';

export const SECTION_NAV_CSS = `
${AVAILABLE} {
  background: var(--owt-color-primary-dark) !important;
  border-color: var(--owt-color-primary-dark) !important;
  color: #ffffff !important;
  font-weight: 500 !important;
}
${AVAILABLE.split(', ').map((s) => `${s} img`).join(', ')} {
  opacity: 1 !important;
  filter: brightness(0) invert(1);
}
${AVAILABLE.split(', ').map((s) => `${s}:hover`).join(', ')} {
  filter: brightness(0.92);
}
${AVAILABLE.split(', ').map((s) => `${s}:focus-visible`).join(', ')} {
  outline: 2px solid var(--owt-color-primary-dark);
  outline-offset: 2px;
}
${MUTED} {
  background: var(--owt-color-bg-alt) !important;
  border-color: var(--owt-color-border-light) !important;
  color: var(--owt-color-text-muted) !important;
  cursor: not-allowed !important;
  opacity: 0.6;
}
${NO_PREVIOUS} {
  content: "\\2039\\00a0\\00a0" var(${LABEL_VAR}, "Previous");
  display: inline-flex;
  align-items: center;
  padding: 8px 24px;
  font-family: Roboto, sans-serif;
  font-size: 14px;
  border-radius: var(--owt-btn-border-radius);
  border: 1px solid var(--owt-color-border-light);
  background: var(--owt-color-bg-alt);
  color: var(--owt-color-text-muted);
  opacity: 0.6;
  cursor: not-allowed;
  pointer-events: none;
  user-select: none;
}
`;

type DocLike = {
    getElementById(id: string): unknown;
    createElement(tag: string): { id: string; textContent: string | null };
    head: { appendChild(node: unknown): unknown };
    documentElement: { style: { setProperty(name: string, value: string): void } };
};

const doc = (): DocLike | undefined => (typeof document === 'undefined' ? undefined : (document as unknown as DocLike));

// Adds the style sheet once; a second call (another provider) adds nothing.
export function installSectionNavStyle(d: DocLike | undefined = doc()): boolean {
    if (!d || d.getElementById(STYLE_ID)) return false;
    const style = d.createElement('style');
    style.id = STYLE_ID;
    style.textContent = SECTION_NAV_CSS;
    d.head.appendChild(style);
    return true;
}

// A CSS string for content: quotes and backslashes escaped, line breaks dropped.
export function cssString(text: string): string {
    return `"${text.replace(/[\r\n]+/g, ' ').replace(/\\/g, '\\\\').replace(/"/g, '\\"')}"`;
}

export function setPreviousLabel(label: string, d: DocLike | undefined = doc()): void {
    if (!d || !label) return;
    d.documentElement.style.setProperty(LABEL_VAR, cssString(label));
}
