'use client';

import { useTranslations } from 'next-intl';
import { LayoutGrid, List } from 'lucide-react';
import { TOGGLE_ATTR, VIEW_TOGGLE_CSS, type ListView } from './viewToggle';

// A visible two-option List/Card switch (G2R-918): the active view is highlighted,
// the other is one click (or Enter/Space) away. Used by SwitchedListPage.
export default function ListCardToggle({ view, onChange }: { view: ListView; onChange: (view: ListView) => void }) {
    const t = useTranslations();
    const options: { value: ListView; label: string; icon: typeof List }[] = [
        { value: 'list', label: t.has('list_view') ? t('list_view') : 'List view', icon: List },
        { value: 'card', label: t.has('card_view') ? t('card_view') : 'Card view', icon: LayoutGrid },
    ];

    return (
        <div
            {...{ [TOGGLE_ATTR]: '' }}
            role="group"
            aria-label={t.has('view') ? t('view') : 'View'}
            className="flex h-7 shrink-0 items-stretch overflow-hidden rounded-[8px] border border-primary-second sm:h-8.5 sm:rounded-[10px]"
        >
            <style>{VIEW_TOGGLE_CSS}</style>
            {options.map(({ value, label, icon: Icon }) => {
                const active = view === value;
                return (
                    <button
                        key={value}
                        type="button"
                        aria-pressed={active}
                        aria-label={label}
                        title={label}
                        onClick={() => {
                            if (!active) onChange(value);
                        }}
                        className={`flex items-center gap-1.5 px-2.5 text-[14px] sm:px-3 ${
                            active
                                ? 'bg-primary-second font-medium text-neutral-second'
                                : 'bg-neutral-second text-neutral-first hover:bg-secondary-first'
                        }`}
                    >
                        <Icon size={16} aria-hidden="true" />
                        <span className="hidden whitespace-nowrap md:inline">{label}</span>
                    </button>
                );
            })}
        </div>
    );
}
