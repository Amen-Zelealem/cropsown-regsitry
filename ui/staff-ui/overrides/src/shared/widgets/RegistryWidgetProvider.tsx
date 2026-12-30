'use client';

import { useMemo, useRef, type ComponentProps } from 'react';
import { WidgetProvider, createWidgetStore } from '@openg2p/registry-widgets';
import { useTranslations } from 'next-intl';
import { useRuntimeConfig } from '@/context/RuntimeConfigContext';
import { dataSourceRequestHandler } from '@/shared/services';
import { brandingToWidgetTheme } from './brandingToWidgetTheme';
// OAN: registers the OAN widgets once, after the package's defaults, wherever
// registry widgets render.
import '@/oan/widgets/register';
// OAN: the record header without its created and approved rows while they are empty.
import '@/oan/widgets/recordHeader.css';
// OAN: validation messages show their translated text, not their key.
import { nextIntlLookup, translateValidationAction, translatingStore } from '@/oan/validationMessages';
import { installDateEntry } from '@/oan/widgets/dateEntry';
// OAN: crop rows know the season, crop year and farmer of their crop record.
import { useRecordContext } from '@/oan/widgets/useRecordContext';

type RegistryWidgetProviderProps = ComponentProps<typeof WidgetProvider>;

export function RegistryWidgetProvider({
  t,
  theme,
  store,
  dataSourceRequestHandler: handler,
  schemaData,
  ...props
}: RegistryWidgetProviderProps) {
  const translations = useTranslations();
  const { config } = useRuntimeConfig();
  const brandingTheme = useMemo(
    () => brandingToWidgetTheme(config.branding),
    [config.branding],
  );

  // OAN: the same store (WidgetProvider makes one when none is given), with a
  // dispatch that translates "validation_*" message keys. The lookup is read
  // through a ref so a new translator never replaces the store.
  const lookup = useRef(nextIntlLookup(translations));
  lookup.current = nextIntlLookup(translations);
  const widgetStore = useMemo(
    () => translatingStore(store ?? createWidgetStore(), (key) => lookup.current(key)),
    [store],
  );
  const dateOptions = {
    translateAction: (action: unknown) => translateValidationAction(action, (key) => lookup.current(key)),
    fullDateMessage: 'validation_date_full',
  };
  installDateEntry(widgetStore, dateOptions);

  const data = useRecordContext(schemaData, props.hostContext, handler ?? dataSourceRequestHandler);

  return (
    <div ref={(element) => { if (element) installDateEntry(widgetStore, dateOptions, element); }} style={{ display: 'contents' }}>
      <WidgetProvider
        {...props}
        schemaData={data}
        store={widgetStore}
        t={t ?? translations}
        theme={theme ?? brandingTheme}
        dataSourceRequestHandler={handler ?? dataSourceRequestHandler}
      />
    </div>
  );
}
