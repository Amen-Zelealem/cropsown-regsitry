// Cancel on a Crop Sown intake form (Planning, Cultivation, Sowing, Harvesting) returns to the
// Crop Sown Registry records, /<locale>/register/<type>, not to the form submissions list.
//
// The platform form calls window.location.reload() straight after onCancel, which reloads the
// form before a client-side push can land. Rewriting the current history entry first makes that
// reload load the registry too; assign() covers a platform version without the reload.

type CancelWindow = {
    history: { pushState(data: unknown, unused: string, url: string): void };
    location: { assign(url: string): void };
};

export function registryPath(locale: string, registerType: string): string {
    return `/${encodeURIComponent(locale)}/register/${encodeURIComponent(registerType)}`;
}

export function leaveIntakeFormToRegistry(win: CancelWindow, locale: string, registerType: string): void {
    const path = registryPath(locale, registerType);
    win.history.pushState(null, '', path);
    win.location.assign(path);
}
