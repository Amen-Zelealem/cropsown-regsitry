/** Full (unmasked) exports: the permissions, and the reason the staff API logs. */
export const FULL_EXPORT_PERMISSIONS = ['register:export', 'register:export_full'] as const;
export const FULL_EXPORT_URL = '/api/register/export-full-register-records';
export const REASON_MIN = 10;
export const REASON_MAX = 500;

export const reasonIsValid = (reason: string) => {
    const { length } = reason.trim();
    return length >= REASON_MIN && length <= REASON_MAX;
};
