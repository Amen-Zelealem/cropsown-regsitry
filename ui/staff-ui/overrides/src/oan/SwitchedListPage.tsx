'use client';

import { useState } from 'react';
import EntityListPage from '@/components/shared/entity-list/EntityListPage';
import type { EntityListPageProps } from '@/components/shared/entity-list/types';
import ListCardToggle from './ListCardToggle';
import { readView, storeView, type ListView } from './viewToggle';

// OpenG2P's list page with a visible List/Card switch beside pagination in place of
// the three-dot menu (G2R-918). It takes the platform list's own props, so a page
// changes only where it imports the list from. See viewToggle.ts.
export default function SwitchedListPage<T>({
    actions,
    defaultView = 'list',
    viewStorageKey,
    ...props
}: EntityListPageProps<T> & { viewStorageKey: string }) {
    const [view, setView] = useState<ListView>(() => readView(viewStorageKey, defaultView));
    const changeView = (next: ListView) => {
        storeView(next, viewStorageKey);
        setView(next);
    };

    return (
        <EntityListPage<T>
            {...props}
            key={view}
            defaultView={view}
            viewStorageKey={viewStorageKey}
            actions={
                <>
                    {actions}
                    <ListCardToggle view={view} onChange={changeView} />
                </>
            }
        />
    );
}
