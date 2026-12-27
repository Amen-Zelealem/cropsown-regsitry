export function useTranslations() {
    const translate = ((key: string, options?: { defaultValue?: string }) => options?.defaultValue ?? key) as ((key: string, options?: { defaultValue?: string }) => string) & { has: (key: string) => boolean };
    translate.has = () => false;
    return translate;
}
