"use client";

import {
  SectionsContainer,
} from '@openg2p/registry-widgets';
import type { SectionChanges } from '@openg2p/registry-widgets';
import { RegistryWidgetProvider } from '@/shared/widgets';
import { useTranslations } from 'next-intl';
import { useIncidentStop } from '@/oan/widgets/useIncidentStop';
import { useOwnRows } from '@/oan/widgets/useOwnRows';
import { useLandPlace } from '@/oan/widgets/useLandPlace';

interface Props {
  sectionsConfig: any[];
  schemaData: any;
  showActions: boolean;
  onSectionSave: (sectionChanges: SectionChanges) => void;
  onFormReady: (handle: any) => void;
  onCancel: () => void;
  onSubmit: () => void;
  isSubmitDisabled: boolean;
  widgetStore: any;
  submissionId?: string;
  formRegisterId?: string;
}

// OAN: same as the platform's, except that Submit stops while a sown land with a pest or disease has no
// infestation incident, or an incident does not agree with its Sowing row (see oan/widgets/incidentRules.ts).
// The new form and a reopened draft both submit here. A section filled from the lands of the rows is saved
// with them and not shown (see oan/widgets/useLandPlace.ts).
export default function IntakeFormSections({
  sectionsConfig,
  schemaData,
  showActions,
  onSectionSave,
  onFormReady,
  onCancel,
  onSubmit,
  isSubmitDisabled,
  widgetStore,
  submissionId,
  formRegisterId,
}: Props) {
  const t = useTranslations();
  const submit = useIncidentStop(sectionsConfig, schemaData, widgetStore, onSubmit);

  const { save, steps } = useLandPlace(sectionsConfig, schemaData, showActions, onSectionSave);
  const saveSection = useOwnRows(sectionsConfig, schemaData, widgetStore, save); // rows keep their own fields

  return (
    <RegistryWidgetProvider
      store={widgetStore}
      schemaData={schemaData}
      hostContext={{
        submission_id: submissionId,
        form_register_id: formRegisterId,
      }}
    >
      <div className="flex flex-col gap-1">
        <SectionsContainer
          sections={steps}
          mode="IntakeForm"
          isDraft={showActions}
          onSectionSave={saveSection}
          onFormReady={onFormReady}
        />

        {showActions && (
          <div className="flex items-center justify-end gap-3 pt-2">
            <button
              onClick={onCancel}
              className="px-8 py-2.5 rounded-full bg-secondary-second text-neutral-first font-bold text-[14px] hover:bg-secondary-third transition-colors"
            >
              {t('cancel')}
            </button>
            <button
              onClick={submit}
              className="px-8 py-2.5 rounded-full bg-neutral-first text-neutral-second font-bold text-[14px]
                   disabled:bg-secondary-second disabled:text-secondary-third disabled:cursor-not-allowed"
              disabled={isSubmitDisabled || !steps.length}
            >
              {t('submit')}
            </button>
          </div>
        )}
      </div>
    </RegistryWidgetProvider>
  );
}
