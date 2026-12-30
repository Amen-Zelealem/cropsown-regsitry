/**
 * The address of the record a table cell names by its record number, without the language.
 * The cell has only its own value, so the row is found by that value: exactly one row with an
 * internal id gives a link; none, several or no id gives null, and the cell stays plain text.
 */
export function recordPath(register: string, rows: unknown, column: string, value: unknown): string | null {
  if (!Array.isArray(rows) || !value) return null;
  const matches = rows.filter((row) => row?.[column] === value);
  const id = matches.length === 1 ? matches[0].internal_record_id : null;
  if (!id) return null;
  // As the product's own search list: the record name goes along for the breadcrumb.
  const name = matches[0].record_name?.trim();
  const query = name ? `?record_name=${encodeURIComponent(name)}` : '';
  return `/register/${register}/${encodeURIComponent(id)}${query}`;
}
