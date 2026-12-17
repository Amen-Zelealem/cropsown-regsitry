'use client';

import { useState, useRef } from 'react';
import { useFetch } from '@/shared/hooks';
import { toast } from 'react-toastify';
import { BaseModal, FileUploadField } from '@/features/configuration/shared';
import { useFileUpload } from '@/features/shared/hooks';
import { useTranslations } from 'next-intl';
import { sampleFileFor, sampleFileLabel } from '@/oan/sampleFiles';

interface ImportModalProps {
    onClose: () => void;
    importFileConfig?: any;
}

export default function ImportModal({
    onClose,
    importFileConfig
}: ImportModalProps) {
    const t = useTranslations();
    // The sample file of this import configuration, if it has one.
    const sample = sampleFileFor(importFileConfig?.data_model_id);

    const { execute } = useFetch();

    const { uploadFile } = useFileUpload('import-files');

    const fileInputRef = useRef<HTMLInputElement>(null);

    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [uploadedFileName, setUploadedFileName] = useState('');
    const [uploading, setUploading] = useState(false);

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;

        setSelectedFile(file);
        setUploadedFileName(file.name);
        e.target.value = '';
    };

    const handleRemoveFile = () => {
        setSelectedFile(null);
        setUploadedFileName('');
    };

    const handleImport = async () => {
        if (!selectedFile) {
            toast.warn(t('all_fields_are_required'));
            return;
        }

        try {
            setUploading(true);

            const uploadResult = await uploadFile([selectedFile]);
            if (!uploadResult) {
                return;
            }
            const uploadedDoc = Array.isArray(uploadResult) ? uploadResult[0] : null;

            if (!uploadedDoc?.document_id) {
                toast.error(t('file_upload_failed'));
                return;
            }

            const result = await execute('/api/input-mechanism/enqueue-import', {
                method: 'POST',
                body: JSON.stringify({
                    document_id: uploadedDoc.document_id,
                    data_model_id: importFileConfig.data_model_id,
                    register_id: importFileConfig.register_id,
                    intake_form_id: importFileConfig.form_id,
                }),
            });

            if (result) {
                toast.success(t('import_successful'));
                onClose();
            }
        } finally {
            setUploading(false);
        }
    };

    return (
        <BaseModal
            title={t('import_file')}
            onClose={onClose}
            primaryActionLabel={t('import')}
            onPrimaryAction={handleImport}
            maxWidth="max-w-150"
        >
            {sample && (
                <p className="mb-3 text-sm">
                    <a
                        href={sample.href}
                        download={sample.fileName}
                        className="underline text-primary-first"
                        data-testid="import-sample-file"
                    >
                        {sampleFileLabel(t as never)}
                    </a>
                </p>
            )}
            <FileUploadField
                label={t('upload_file')}
                fileInputRef={fileInputRef}
                uploading={uploading}
                fileName={uploadedFileName}
                fileId=""
                onFileChange={handleFileChange}
                onRemove={handleRemoveFile}
            />
        </BaseModal>
    );
}