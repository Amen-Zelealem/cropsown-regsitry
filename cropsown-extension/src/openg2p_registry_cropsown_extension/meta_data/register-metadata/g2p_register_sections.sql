-- g2p_register_sections: the definitions as they are.
-- Edit the rows here. Every seed run upserts them, so an edit reaches existing
-- databases; removing a row also needs a data migration.
INSERT INTO "public"."g2p_register_sections" ("register_id","section_id","section_register_id","is_core_section","section_mnemonic","section_description","documents_required","no_of_verifications_required","is_list","section_weightage","section_ui_schema","cr_auto_approve_for_bene_portal","cr_auto_approve_for_agent_portal","cr_auto_approve_for_staff_portal","cr_auto_approve_for_partner") VALUES
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_record_header','6b06a95a-9a6c-5a33-a33d-c1625716c59c',FALSE,'cs_record_header','Record status',FALSE,0,FALSE,0,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "header-section",
       "widget-id": "registry-header",
       "widget-type": "group",
       "widget-data-path": {
        "name": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.record_name",
        "status": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.record_status",
        "createdAt": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.created_at",
        "createdBy": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.created_by",
        "functionalId": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.functional_record_id",
        "statusReason": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.record_status_reason",
        "lastApprovedAt": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.last_approved_at",
        "lastApprovedBy": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.last_approved_by"
       },
       "widget-data-format": {"nameColor": "#ED7C22", "statusColors": {"ACTIVE": "#16A34A", "ARCHIVED": "#6B7280", "INACTIVE": "#D97706"}},
       "widget-field-config": {
        "status": {
         "data-source": {
          "type": "static",
          "options": [
           {"label": "Active", "value": "ACTIVE"},
           {"label": "Inactive", "value": "INACTIVE"},
           {"label": "Archived", "value": "ARCHIVED"}
          ]
         }
        }
       }
      }
     ],
     "panel-id": "cropsown_record_header_inside_panel",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "cropsown_record_header_outside_panel",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_record_header",
 "section-title": "",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','crop_farmer_lookup','6b06a95a-9a6c-5a33-a33d-c1625716c59c',FALSE,'crop_farmer_lookup','Farmer lookup',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "farmer_id",
       "oan-farmer-lookup": {"kind": "farmer_id", "other": "fayda_fan_id"},
       "widget-type": "input",
       "widget-label": "Farmer ID",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.farmer_id",
       "widget-data-options": {"actions": [{"action": "require", "condition": {"field": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.fayda_fan_id", "operator": "empty"}}]},
       "widget-data-validation": {"pattern": "^\\s*FR-[0-9]{10}\\s*$", "patternMessage": "validation_farmer_id"},
       "widget-data-placeholder": "FR- followed by 10 digits"
      }
     ],
     "panel-id": "crop_farmer_lookup_farmer_id",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "fayda_fan_id",
       "oan-farmer-lookup": {"kind": "fayda_fan_id", "other": "farmer_id"},
       "widget-type": "input",
       "widget-label": "Fayda Alias Number (FAN)",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.fayda_fan_id",
       "widget-data-options": {"actions": [{"action": "require", "condition": {"field": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.farmer_id", "operator": "empty"}}]},
       "widget-data-validation": {"pattern": "^\\s*[0-9](?:\\s*[0-9]){15}\\s*$", "patternMessage": "validation_fayda_fan_id"},
       "widget-data-placeholder": "16-digit FAN"
      }
     ],
     "panel-id": "crop_farmer_lookup_fan_id",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "crop_farmer_lookup_fields",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "crop_farmer_lookup",
 "section-title": "Enter either Farmer ID or FAN",
 "section-editable": true,
 "section-required-for-submit": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cluster_details_section_01','62098187-a3f7-517a-be6d-b25da981153e',FALSE,'cs_cluster_details','Cluster information details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "cs_cluster_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Cluster Information",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "62098187-a3f7-517a-be6d-b25da981153e.records",
       "widget-data-columns": [
        {
         "widget": "text",
         "column-key": "land_id",
         "widget-type": "input",
         "widget-label": "Land ID",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "land_id",
         "widget-data-validation": {
          "equals": {
           "value": {"path": "0c0343ca-bac1-5c41-ae5d-72476fa21033.records[0].land_id"},
           "message": "Land ID in cluster must match land ID specified in crop planning"
          },
          "pattern": "\\S",
          "patternMessage": "validation_land_id",
          "maxLength": 50
         }
        },
        {
         "widget": "text",
         "column-key": "cluster_id",
         "widget-type": "input",
         "widget-label": "Cluster ID",
         "widget-readonly": true,
         "widget-data-path": "cluster_id"
        },
        {
         "widget": "text",
         "column-key": "cluster_name",
         "widget-type": "input",
         "widget-label": "Farmer production cluster name",
         "widget-readonly": false,
         "widget-data-path": "cluster_name"
        },
        {
         "widget": "select",
         "column-key": "season",
         "widget-type": "input",
         "column-group": "Season details",
         "widget-label": "Season",
         "widget-readonly": false,
         "widget-data-path": "season",
         "oan-season-dates": {"start": "start_gc", "end": "end_gc", "year": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.crop_year"},
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROP_SEASON"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "date",
         "column-key": "start_gc",
         "widget-type": "input",
         "widget-label": "Start date",
         "widget-readonly": false,
         "widget-data-path": "start_gc",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_start_gc_min"}
        },
        {
         "widget": "date",
         "column-key": "end_gc",
         "widget-type": "input",
         "widget-label": "End date",
         "widget-readonly": false,
         "widget-data-path": "end_gc",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_end_gc_min"}
        },
        {
         "widget": "date",
         "column-key": "establishing_date",
         "widget-type": "input",
         "column-group": "Establishing date",
         "widget-label": "Establishing date",
         "widget-readonly": false,
         "widget-data-path": "establishing_date",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_establishing_date_min"},
         "widget-data-placeholder": "Day/month/year"
        },
        {
         "widget": "select",
         "column-key": "region",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Region",
         "widget-readonly": false,
         "widget-data-path": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l1"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id"
         }
        },
        {
         "widget": "select",
         "column-key": "zone",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Zone",
         "widget-readonly": false,
         "widget-data-path": "zone",
         "oan-parent-column": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l2"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         }
        },
        {
         "widget": "select",
         "column-key": "woreda",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Woreda",
         "widget-readonly": false,
         "widget-data-path": "woreda",
         "oan-parent-column": "zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l3"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         }
        },
        {
         "widget": "select",
         "column-key": "kebele",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Kebele",
         "widget-readonly": false,
         "widget-data-path": "kebele",
         "oan-parent-column": "woreda",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l4"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         }
        },
        {
         "widget": "text",
         "column-key": "sub_kebele",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Sub-kebele",
         "widget-readonly": false,
         "widget-data-path": "sub_kebele"
        },
        {
         "widget": "select",
         "column-key": "agro_ecological_zone",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Agro-ecological Zone",
         "widget-readonly": false,
         "widget-data-path": "agro_ecological_zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "AGRO_ECOLOGICAL_ZONE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "text",
         "column-key": "latitude",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Plot latitude",
         "widget-readonly": false,
         "widget-data-path": "latitude"
        },
        {
         "widget": "text",
         "column-key": "longitude",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Plot longitude",
         "widget-readonly": false,
         "widget-data-path": "longitude"
        },
        {
         "widget": "text",
         "column-key": "reference",
         "widget-type": "input",
         "widget-label": "Cluster reference",
         "widget-readonly": false,
         "widget-data-path": "reference"
        },
        {
         "widget": "select",
         "column-key": "primary_commodity",
         "widget-type": "input",
         "column-group": "Commodity",
         "widget-label": "Primary commodity",
         "widget-readonly": false,
         "widget-data-path": "primary_commodity",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 300, "attribute_id": "CROP_COMMODITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "secondary_commodity",
         "widget-type": "input",
         "column-group": "Commodity",
         "widget-label": "Secondary commodity",
         "widget-readonly": false,
         "widget-data-path": "secondary_commodity",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 300, "attribute_id": "CROP_COMMODITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "fpc_type",
         "widget-type": "input",
         "widget-label": "Farmer production cluster type",
         "widget-readonly": false,
         "widget-data-path": "fpc_type",
         "widget-data-source": {"type": "static", "options": [{"label": "Green", "value": "GREEN"}]}
        },
        {
         "widget": "text",
         "column-key": "leader",
         "widget-type": "input",
         "column-group": "Leadership",
         "widget-label": "Leader",
         "widget-readonly": false,
         "widget-data-path": "leader"
        },
        {
         "widget": "text",
         "column-key": "co_leader",
         "widget-type": "input",
         "column-group": "Leadership",
         "widget-label": "Co-leader",
         "widget-readonly": false,
         "widget-data-path": "co_leader"
        },
        {
         "widget": "text",
         "column-key": "coordinator",
         "widget-type": "input",
         "column-group": "Leadership",
         "widget-label": "Coordinator",
         "widget-readonly": false,
         "widget-data-path": "coordinator"
        },
        {
         "widget": "text",
         "column-key": "secretary",
         "widget-type": "input",
         "column-group": "Leadership",
         "widget-label": "Secretary",
         "widget-readonly": false,
         "widget-data-path": "secretary"
        },
        {
         "widget": "number",
         "column-key": "cluster_area_timad",
         "widget-type": "input",
         "column-group": "Cultivation details",
         "widget-label": "Total cultivated area (timad, a local unit of 0.25 hectares)",
         "widget-readonly": false,
         "widget-data-path": "cluster_area_timad",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "cluster_area_hectare",
         "widget-type": "input",
         "column-group": "Cultivation details",
         "widget-label": "Total cultivated area (hectares)",
         "widget-readonly": true,
         "widget-data-path": "cluster_area_hectare",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "cluster_plan",
         "widget-type": "input",
         "column-group": "Cultivation details",
         "widget-label": "Planned area (hectares)",
         "widget-readonly": false,
         "widget-data-path": "cluster_plan",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "collected_land",
         "widget-type": "input",
         "column-group": "Cultivation details",
         "widget-label": "Collected land (hectares)",
         "widget-readonly": false,
         "widget-data-path": "collected_land",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "collected_quintal",
         "widget-type": "input",
         "column-group": "Cultivation details",
         "widget-label": "Quantity collected (quintal)",
         "widget-readonly": false,
         "widget-data-path": "collected_quintal",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "collected_by_combiner",
         "widget-type": "input",
         "column-group": "Cultivation details",
         "widget-label": "Area collected by combine harvester (hectares)",
         "widget-readonly": false,
         "widget-data-path": "collected_by_combiner",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "select",
         "column-key": "water_source",
         "widget-type": "input",
         "column-group": "Water details",
         "widget-label": "Water Source",
         "widget-readonly": false,
         "widget-data-path": "water_source",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "water_source_method",
         "widget-type": "input",
         "column-group": "Water details",
         "widget-label": "Water application method",
         "widget-readonly": false,
         "widget-data-path": "water_source_method",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE_METHOD"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "water_source_frequency",
         "widget-type": "input",
         "column-group": "Water details",
         "widget-label": "Watering frequency",
         "widget-readonly": false,
         "widget-data-path": "water_source_frequency",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE_FREQUENCY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "number",
         "column-key": "number_of_smallholders",
         "widget-type": "input",
         "widget-label": "Number of Smallholders",
         "widget-readonly": false,
         "widget-data-path": "number_of_smallholders",
         "widget-data-format": {"textAlign": "right", "numericType": "integer", "thousandSeparator": ","}
        },
        {
         "widget": "text",
         "column-key": "da_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent name",
         "widget-readonly": false,
         "widget-data-path": "da_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_da_name"
         }
        },
        {
         "widget": "text",
         "column-key": "da_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent mobile number",
         "widget-readonly": false,
         "widget-data-path": "da_mobile_number"
        },
        {
         "widget": "text",
         "column-key": "supervisor_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Name",
         "widget-readonly": false,
         "widget-data-path": "supervisor_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_supervisor_name"
         }
        },
        {
         "widget": "text",
         "column-key": "supervisor_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Mobile Number",
         "widget-readonly": false,
         "widget-data-path": "supervisor_mobile_number"
        }
       ],
       "widget-data-add-label": "add_cluster_line",
       "widget-data-operations": {"add": true, "edit": true, "remove": true},
       "widget-data-visible-columns": ["land_id", "cluster_name", "cluster_status", "cluster_area_hectare"],
       "widget-data-dialog-title-add": "Add Cluster",
       "widget-data-dialog-title-edit": "Edit Cluster"
      }
     ],
     "panel-id": "vertical_panel_cs_cluster_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_cluster_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_cluster_details_section_01",
 "section-title": "Cluster Information Details",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_common_intake_record_section_01','6b06a95a-9a6c-5a33-a33d-c1625716c59c',FALSE,'cs_common_intake_record','Farmer identity',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "farmer_id",
       "widget-type": "input",
       "widget-label": "Farmer ID",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.farmer_id",
       "widget-data-validation": {"pattern": "^\\s*FR-[0-9]{10}\\s*$", "patternMessage": "validation_farmer_id"},
       "widget-data-placeholder": "FR- followed by 10 digits"
      },
      {
       "widget": "text",
       "widget-id": "fayda_fan_id",
       "widget-type": "input",
       "widget-label": "Fayda Alias Number (FAN)",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.fayda_fan_id",
       "widget-data-validation": {"pattern": "^\\s*[0-9](?:\\s*[0-9]){15}\\s*$", "patternMessage": "validation_fayda_fan_id"},
       "widget-data-placeholder": "16-digit FAN"
      }
     ],
     "panel-id": "vertical_panel_cs_common_intake_record_ids",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [],
     "panel-id": "vertical_panel_cs_common_intake_record_verification",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_common_intake_record",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_common_intake_record_section_01",
 "section-title": "Farmer Identity",
 "section-editable": true,
 "section-required-for-submit": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_common_intake_season_section_01','6b06a95a-9a6c-5a33-a33d-c1625716c59c',FALSE,'cs_common_intake_season','Production season',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "widgets": [
    {
     "widget": "select",
     "widget-id": "crop_year",
     "widget-type": "input",
     "widget-label": "Crop year",
     "widget-readonly": false,
     "widget-required": true,
     "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.crop_year",
     "widget-data-source": {
      "type": "api",
      "method": "POST",
      "params": {"page_size": 50, "attribute_id": "CROP_YEAR"},
      "service": "attributes",
      "endpoint": "values",
      "labelKey": "value_display",
      "valueKey": "value_code"
     }
    },
    {
     "widget": "select",
     "widget-id": "production_season",
     "widget-type": "input",
     "widget-label": "Production season",
     "widget-readonly": false,
     "widget-required": true,
     "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.production_season",
     "widget-data-source": {
      "type": "api",
      "method": "POST",
      "params": {"page_size": 50, "attribute_id": "CROP_SEASON"},
      "service": "attributes",
      "endpoint": "values",
      "labelKey": "value_display",
      "valueKey": "value_code"
     }
    }
   ],
   "panel-id": "vertical_panel_cs_common_intake_season",
   "panel-orientation": "vertical"
  }
 ],
 "section-id": "cropsown_common_intake_season_section_01",
 "section-title": "Production season",
 "section-editable": true,
 "section-required-for-submit": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cropsown_location_section_03','6b06a95a-9a6c-5a33-a33d-c1625716c59c',FALSE,'cs_cropsown_location','Crop location',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "geo-hierarchy",
       "widget-id": "cropsown_geo_hierarchy",
       "widget-type": "input",
       "widget-label": "Location",
       "widget-required": false,
       "widget-data-path": {
        "value": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.geo_lowest_level_value_id",
        "hierarchy": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.geo_code_hierarchy_json"
       },
       "widget-geo-layout": {"columnSpan": 1},
       "widget-data-source": {
        "type": "api",
        "method": "POST",
        "service": "master-data",
        "levelsEndpoint": "get-all-g2p-geo-levels",
        "valuesEndpoint": "geo-level-values"
       }
      }
     ],
     "panel-id": "vertical_panel_cs_address_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_cropsown_location",
   "panel-orientation": "horizontal"
  },
  {
   "widgets": [
    {
     "widget": "oan-geo-point",
     "widget-id": "cropsown_geo_point",
     "widget-type": "input",
     "widget-label": "Map location",
     "widget-readonly": false,
     "widget-required": false,
     "widget-data-path": {
      "latitude": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.latitude",
      "location": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.geo_lowest_level_value_id",
      "hierarchy": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.geo_code_hierarchy_json",
      "longitude": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.longitude"
     },
     "widget-data-format": {
      "bounds": [[-90, -180], [90, 180]],
      "height": 420,
      "minZoom": 5,
      "boundaries": {
       "url": "/api/master-data/geo-boundary?level=woreda",
       "geoSource": {
        "method": "POST",
        "service": "master-data",
        "levelsEndpoint": "get-all-g2p-geo-levels",
        "valuesEndpoint": "geo-level-values"
       }
      }
     }
    }
   ],
   "panel-id": "location_widgets",
   "panel-orientation": "vertical"
  }
 ],
 "section-id": "cropsown_cropsown_location_section_03",
 "section-title": "Crop location",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cropsown_record_section_01','6b06a95a-9a6c-5a33-a33d-c1625716c59c',FALSE,'cs_cropsown_record','Farmer identity',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "display",
       "widget-id": "functional_record_id",
       "widget-type": "display",
       "widget-label": "Crop Sown ID",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.functional_record_id"
      },
      {
       "widget": "select",
       "widget-id": "crop_year",
       "widget-type": "input",
       "widget-label": "Crop year",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.crop_year",
       "widget-data-source": {
        "type": "api",
        "method": "POST",
        "params": {"page_size": 50, "attribute_id": "CROP_YEAR"},
        "service": "attributes",
        "endpoint": "values",
        "labelKey": "value_display",
        "valueKey": "value_code"
       }
      },
      {
       "widget": "select",
       "widget-id": "production_season",
       "widget-type": "input",
       "widget-label": "Production season",
       "widget-readonly": true,
       "widget-required": true,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.production_season",
       "widget-data-source": {
        "type": "api",
        "method": "POST",
        "params": {"page_size": 50, "attribute_id": "CROP_SEASON"},
        "service": "attributes",
        "endpoint": "values",
        "labelKey": "value_display",
        "valueKey": "value_code"
       }
      }
     ],
     "panel-id": "vertical_panel_cs_cropsown_record_1",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "display",
       "widget-id": "farmer_id",
       "widget-type": "display",
       "widget-label": "Farmer ID",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.farmer_id",
       "widget-data-validation": {"pattern": "^\\s*FR-[0-9]{10}\\s*$", "patternMessage": "validation_farmer_id"},
       "widget-data-placeholder": "FR- followed by 10 digits"
      },
      {
       "widget": "display",
       "widget-id": "farmer_name",
       "widget-type": "display",
       "widget-label": "Farmer name",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.farmer_name",
       "widget-data-validation": {
        "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
        "patternMessage": "validation_farmer_name"
       }
      }
     ],
     "panel-id": "vertical_panel_cs_cropsown_record_2",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "display",
       "widget-id": "fayda_fan_id",
       "widget-type": "display",
       "widget-label": "Fayda Alias Number (FAN)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.fayda_fan_id",
       "widget-data-validation": {"pattern": "^\\s*[0-9](?:\\s*[0-9]){15}\\s*$", "patternMessage": "validation_fayda_fan_id"},
       "widget-data-placeholder": "16-digit FAN"
      }
     ],
     "panel-id": "vertical_panel_cs_cropsown_record_3",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_cropsown_record",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_cropsown_record_section_01",
 "section-title": "Crop record",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cultivation_cluster_details_section_01','3392fa94-39fa-5eb7-891d-e593ab973e21',FALSE,'cs_cultivation_cluster_details','Cultivation cluster information details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "cs_cultivation_cluster_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Cultivation cluster information",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "3392fa94-39fa-5eb7-891d-e593ab973e21.records",
       "widget-data-columns": [
        {
         "widget": "text",
         "column-key": "land_id",
         "widget-type": "input",
         "widget-label": "Land ID",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "land_id",
         "widget-data-validation": {
          "equals": {
           "value": {"path": "0c0343ca-bac1-5c41-ae5d-72476fa21033.records[0].land_id"},
           "message": "Land ID in cultivation cluster must match land ID specified in crop planning"
          },
          "pattern": "\\S",
          "patternMessage": "validation_land_id",
          "maxLength": 50
         }
        },
        {
         "widget": "text",
         "column-key": "cluster_id",
         "widget-type": "input",
         "widget-label": "Cluster ID",
         "widget-readonly": true,
         "widget-data-path": "cluster_id"
        },
        {
         "widget": "text",
         "column-key": "cluster_name",
         "widget-type": "input",
         "widget-label": "Farmer production cluster name",
         "widget-readonly": false,
         "widget-data-path": "cluster_name"
        },
        {
         "widget": "select",
         "column-key": "season",
         "widget-type": "input",
         "column-group": "Season details",
         "widget-label": "Season",
         "widget-readonly": false,
         "widget-data-path": "season",
         "oan-season-dates": {"start": "start_gc", "end": "end_gc", "year": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.crop_year"},
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROP_SEASON"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "date",
         "column-key": "start_gc",
         "widget-type": "input",
         "widget-label": "Start date",
         "widget-readonly": false,
         "widget-data-path": "start_gc",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_start_gc_min"}
        },
        {
         "widget": "date",
         "column-key": "end_gc",
         "widget-type": "input",
         "widget-label": "End date",
         "widget-readonly": false,
         "widget-data-path": "end_gc",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_end_gc_min"}
        },
        {
         "widget": "date",
         "column-key": "establishing_date",
         "widget-type": "input",
         "column-group": "Establishing date",
         "widget-label": "Establishing date",
         "widget-readonly": false,
         "widget-data-path": "establishing_date",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_establishing_date_min"},
         "widget-data-placeholder": "Day/month/year"
        },
        {
         "widget": "select",
         "column-key": "region",
         "widget-type": "input",
         "column-group": "Address details",
         "widget-label": "Region",
         "widget-readonly": false,
         "widget-data-path": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l1"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id"
         }
        },
        {
         "widget": "select",
         "column-key": "zone",
         "widget-type": "input",
         "column-group": "Address details",
         "widget-label": "Zone",
         "widget-readonly": false,
         "widget-data-path": "zone",
         "oan-parent-column": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l2"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         }
        },
        {
         "widget": "select",
         "column-key": "woreda",
         "widget-type": "input",
         "column-group": "Address details",
         "widget-label": "Woreda",
         "widget-readonly": false,
         "widget-data-path": "woreda",
         "oan-parent-column": "zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l3"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         }
        },
        {
         "widget": "select",
         "column-key": "kebele",
         "widget-type": "input",
         "column-group": "Address details",
         "widget-label": "Kebele",
         "widget-readonly": false,
         "widget-data-path": "kebele",
         "oan-parent-column": "woreda",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l4"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         }
        },
        {
         "widget": "text",
         "column-key": "sub_kebele",
         "widget-type": "input",
         "column-group": "Address details",
         "widget-label": "Sub-kebele",
         "widget-readonly": false,
         "widget-data-path": "sub_kebele"
        },
        {
         "widget": "select",
         "column-key": "agro_ecological_zone",
         "widget-type": "input",
         "column-group": "Address details",
         "widget-label": "Agro-ecological Zone",
         "widget-readonly": false,
         "widget-data-path": "agro_ecological_zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "AGRO_ECOLOGICAL_ZONE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "text",
         "column-key": "latitude",
         "widget-type": "input",
         "column-group": "Address details",
         "widget-label": "Plot latitude",
         "widget-readonly": false,
         "widget-data-path": "latitude"
        },
        {
         "widget": "text",
         "column-key": "longitude",
         "widget-type": "input",
         "column-group": "Address details",
         "widget-label": "Plot longitude",
         "widget-readonly": false,
         "widget-data-path": "longitude"
        },
        {
         "widget": "text",
         "column-key": "reference",
         "widget-type": "input",
         "widget-label": "Cluster reference",
         "widget-readonly": false,
         "widget-data-path": "reference"
        },
        {
         "widget": "select",
         "column-key": "primary_commodity",
         "widget-type": "input",
         "column-group": "Commodity",
         "widget-label": "Primary commodity",
         "widget-readonly": false,
         "widget-data-path": "primary_commodity",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 300, "attribute_id": "CROP_COMMODITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "secondary_commodity",
         "widget-type": "input",
         "column-group": "Commodity",
         "widget-label": "Secondary commodity",
         "widget-readonly": false,
         "widget-data-path": "secondary_commodity",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 300, "attribute_id": "CROP_COMMODITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "fpc_type",
         "widget-type": "input",
         "widget-label": "Farmer production cluster type",
         "widget-readonly": false,
         "widget-data-path": "fpc_type",
         "widget-data-source": {"type": "static", "options": [{"label": "Green", "value": "GREEN"}]}
        },
        {
         "widget": "text",
         "column-key": "leader",
         "widget-type": "input",
         "column-group": "Leadership",
         "widget-label": "Leader",
         "widget-readonly": false,
         "widget-data-path": "leader"
        },
        {
         "widget": "text",
         "column-key": "co_leader",
         "widget-type": "input",
         "column-group": "Leadership",
         "widget-label": "Co-leader",
         "widget-readonly": false,
         "widget-data-path": "co_leader"
        },
        {
         "widget": "text",
         "column-key": "coordinator",
         "widget-type": "input",
         "column-group": "Leadership",
         "widget-label": "Coordinator",
         "widget-readonly": false,
         "widget-data-path": "coordinator"
        },
        {
         "widget": "text",
         "column-key": "secretary",
         "widget-type": "input",
         "column-group": "Leadership",
         "widget-label": "Secretary",
         "widget-readonly": false,
         "widget-data-path": "secretary"
        },
        {
         "widget": "number",
         "column-key": "cluster_area_timad",
         "widget-type": "input",
         "column-group": "Cluster metrics",
         "widget-label": "Total cultivated area (timad, a local unit of 0.25 hectares)",
         "widget-readonly": false,
         "widget-data-path": "cluster_area_timad",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "cluster_area_hectare",
         "widget-type": "input",
         "column-group": "Cluster metrics",
         "widget-label": "Total cultivated area (hectares)",
         "widget-readonly": true,
         "widget-data-path": "cluster_area_hectare",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "cluster_plan",
         "widget-type": "input",
         "column-group": "Cluster metrics",
         "widget-label": "Actual planned area (hectares)",
         "widget-readonly": false,
         "widget-data-path": "cluster_plan",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "collected_land",
         "widget-type": "input",
         "column-group": "Cluster metrics",
         "widget-label": "Actual collected land (hectares)",
         "widget-readonly": false,
         "widget-data-path": "collected_land",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "collected_quintal",
         "widget-type": "input",
         "column-group": "Cluster metrics",
         "widget-label": "Actual quantity collected (quintal)",
         "widget-readonly": false,
         "widget-data-path": "collected_quintal",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "collected_by_combiner",
         "widget-type": "input",
         "column-group": "Cluster metrics",
         "widget-label": "Actual area collected by combine harvester (hectares)",
         "widget-readonly": false,
         "widget-data-path": "collected_by_combiner",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "select",
         "column-key": "water_source",
         "widget-type": "input",
         "column-group": "Water source details",
         "widget-label": "Water Source",
         "widget-readonly": false,
         "widget-data-path": "water_source",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "water_source_method",
         "widget-type": "input",
         "column-group": "Water source details",
         "widget-label": "Water application method",
         "widget-readonly": false,
         "widget-data-path": "water_source_method",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE_METHOD"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "water_source_frequency",
         "widget-type": "input",
         "column-group": "Water source details",
         "widget-label": "Watering frequency",
         "widget-readonly": false,
         "widget-data-path": "water_source_frequency",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE_FREQUENCY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "number",
         "column-key": "number_of_smallholders",
         "widget-type": "input",
         "column-group": "Water source details",
         "widget-label": "Number of Smallholders",
         "widget-readonly": false,
         "widget-data-path": "number_of_smallholders",
         "widget-data-format": {"textAlign": "right", "numericType": "integer", "thousandSeparator": ","}
        },
        {
         "widget": "text",
         "column-key": "da_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent name",
         "widget-readonly": false,
         "widget-data-path": "da_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_da_name"
         }
        },
        {
         "widget": "text",
         "column-key": "da_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent mobile number",
         "widget-readonly": false,
         "widget-data-path": "da_mobile_number"
        },
        {
         "widget": "text",
         "column-key": "supervisor_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Name",
         "widget-readonly": false,
         "widget-data-path": "supervisor_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_supervisor_name"
         }
        },
        {
         "widget": "text",
         "column-key": "supervisor_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Mobile Number",
         "widget-readonly": false,
         "widget-data-path": "supervisor_mobile_number"
        }
       ],
       "widget-data-add-label": "add_cluster_line",
       "widget-data-operations": {"add": true, "edit": true, "remove": true},
       "widget-data-visible-columns": ["land_id", "cluster_name", "season", "cluster_area_hectare"],
       "widget-data-dialog-title-add": "Add cultivation cluster",
       "widget-data-dialog-title-edit": "Edit cultivation cluster"
      }
     ],
     "panel-id": "vertical_panel_cs_cluster_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_cluster_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_cultivation_cluster_details_section_01",
 "section-title": "Cultivation cluster information details",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_cultivation_details_section_01','c9ee1d48-93b5-52d5-a8fc-280266a39c10',FALSE,'cs_cultivation_details','Cultivation / land preparation details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "cs_cultivation_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Cultivation / Land Preparation",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "c9ee1d48-93b5-52d5-a8fc-280266a39c10.records",
       "widget-data-columns": [
        {
         "widget": "select",
         "column-key": "is_planning_record_created",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Is planning record created?",
         "widget-readonly": false,
         "widget-data-path": "is_planning_record_created",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": true}, {"label": "No", "value": false}]}
        },
        {
         "widget": "select",
         "column-key": "is_plot_not_registered",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Is plot registered?",
         "widget-readonly": false,
         "widget-data-path": "is_plot_not_registered",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": false}, {"label": "No", "value": true}]},
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         }
        },
        {
         "widget": "text",
         "column-key": "land_id",
         "oan-plan-pick": {"when": "is_planning_record_created", "farmer": "farmer_id", "fan": "fayda_fan_id", "year": "crop_year", "season": "production_season", "fill": ["land_id", "commodity", "plot_category", "ownership_type", "land_area", "soil_fertility_type", "region", "zone", "woreda", "kebele", "latitude", "longitude", "season", "start_gc", "end_gc", "crop_category", "local_name", "scientific_name", "cropping_system", "crop_latitude", "crop_longitude", "seed_variety", "water_source", "water_source_method", "water_source_frequency"]},
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Land ID",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "land_id",
         "widget-data-validation": {"pattern": "\\S", "patternMessage": "validation_land_id", "maxLength": 50}
        },
        {
         "widget": "select",
         "column-key": "plot_category",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Plot Category",
         "widget-readonly": false,
         "widget-data-path": "plot_category",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "PLOT_CATEGORY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         }
        },
        {
         "widget": "select",
         "column-key": "ownership_type",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Ownership Type",
         "widget-readonly": false,
         "widget-data-path": "ownership_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "LAND_OWNERSHIP_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         }
        },
        {
         "widget": "number",
         "column-key": "land_area",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Total land area (hectares)",
         "widget-readonly": false,
         "widget-data-path": "land_area",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "select",
         "column-key": "soil_fertility_type",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Soil Fertility",
         "widget-readonly": false,
         "widget-data-path": "soil_fertility_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "SOIL_FERTILITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         }
        },
        {
         "widget": "select",
         "column-key": "region",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Region",
         "widget-readonly": false,
         "widget-data-path": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l1"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id"
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         }
        },
        {
         "widget": "select",
         "column-key": "zone",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Zone",
         "widget-readonly": false,
         "widget-data-path": "zone",
         "oan-parent-column": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l2"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         }
        },
        {
         "widget": "select",
         "column-key": "woreda",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Woreda",
         "widget-readonly": false,
         "widget-data-path": "woreda",
         "oan-parent-column": "zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l3"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         }
        },
        {
         "widget": "select",
         "column-key": "kebele",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Kebele",
         "widget-readonly": false,
         "widget-data-path": "kebele",
         "oan-parent-column": "woreda",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l4"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         }
        },
        {
         "widget": "oan-geo-point",
         "column-key": "map_location",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Map location",
         "oan-row-paths": {
          "levels": {"l1": "region", "l2": "zone", "l3": "woreda", "l4": "kebele"},
          "latitude": "latitude",
          "longitude": "longitude"
         },
         "widget-readonly": false,
         "widget-data-format": {
          "bounds": [[-90, -180], [90, 180]],
          "height": 320,
          "minZoom": 5,
          "boundaries": {
           "url": "/api/master-data/geo-boundary?level=woreda",
           "geoSource": {
            "method": "POST",
            "service": "master-data",
            "levelsEndpoint": "get-all-g2p-geo-levels",
            "valuesEndpoint": "geo-level-values"
           }
          }
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         },
         "column-visible-in-table": false
        },
        {
         "widget": "text",
         "column-key": "latitude",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Latitude",
         "widget-readonly": true,
         "widget-data-path": "latitude",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         }
        },
        {
         "widget": "text",
         "column-key": "longitude",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Longitude",
         "widget-readonly": true,
         "widget-data-path": "longitude",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}
         }
        },
        {
         "widget": "select",
         "column-key": "season",
         "widget-type": "input",
         "column-group": "Season details",
         "widget-label": "Season",
         "widget-readonly": false,
         "widget-data-path": "season",
         "oan-season-dates": {"start": "start_gc", "end": "end_gc", "year": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.crop_year"},
         "widget-data-options": {"action": "require", "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}},
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROP_SEASON"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "date",
         "column-key": "start_gc",
         "widget-type": "input",
         "widget-label": "Start date",
         "widget-readonly": false,
         "widget-data-path": "start_gc",
         "widget-data-format": {"calendar": "gregory"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_start_gc_min"}
        },
        {
         "widget": "date",
         "column-key": "end_gc",
         "widget-type": "input",
         "widget-label": "End date",
         "widget-readonly": false,
         "widget-data-path": "end_gc",
         "widget-data-format": {"calendar": "gregory"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_end_gc_min"}
        },
        {
         "widget": "select",
         "column-key": "crop_category",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Crop Category",
         "widget-readonly": false,
         "widget-data-path": "crop_category",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROP_CATEGORY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "commodity",
         "oan-crop-filter": {"category": "crop_category", "fill": {"scientific_name": "scientific_name", "local_name": "local_name"}, "fill_if_defined": {"cropping_system": "cropping_system"}},
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Crop",
         "widget-readonly": false,
         "widget-data-path": "commodity",
         "widget-data-options": {"action": "require", "condition": {"field": "is_planning_record_created", "value": false, "operator": "equals"}},
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 300, "attribute_id": "CROP_COMMODITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "text",
         "column-key": "local_name",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Local Name",
         "widget-readonly": false,
         "widget-data-path": "local_name"
        },
        {
         "widget": "text",
         "column-key": "scientific_name",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Scientific Name",
         "widget-readonly": false,
         "widget-data-path": "scientific_name"
        },
        {
         "widget": "select",
         "column-key": "cropping_system",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Cropping System",
         "widget-readonly": false,
         "widget-data-path": "cropping_system",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROPPING_SYSTEM"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "date",
         "column-key": "actual_cultivation_date",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Actual cultivation date",
         "widget-readonly": false,
         "widget-data-path": "actual_cultivation_date",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_actual_cultivation_date_min"},
         "widget-data-placeholder": "Day/month/year"
        },
        {
         "widget": "number",
         "column-key": "actual_growth_duration_days",
         "widget-type": "input",
         "widget-label": "Actual Growth Duration (days)",
         "widget-readonly": false,
         "widget-data-path": "actual_growth_duration_days",
         "widget-data-format": {"textAlign": "right", "numericType": "integer", "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "actual_crop_area",
         "widget-type": "input",
         "widget-label": "Actual crop area (hectares)",
         "widget-readonly": false,
         "widget-data-path": "actual_crop_area",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "oan-geo-point",
         "column-key": "crop_map_location",
         "widget-type": "input",
         "column-group": "Crop planned inputs",
         "widget-label": "Crop location",
         "oan-row-paths": {"latitude": "crop_latitude", "longitude": "crop_longitude"},
         "widget-readonly": false,
         "widget-data-format": {"bounds": [[-90, -180], [90, 180]], "height": 320, "minZoom": 5},
         "column-visible-in-table": false
        },
        {
         "widget": "text",
         "column-key": "crop_latitude",
         "widget-type": "input",
         "column-group": "Crop planned inputs",
         "widget-label": "Crop latitude",
         "widget-readonly": true,
         "widget-data-path": "crop_latitude"
        },
        {
         "widget": "text",
         "column-key": "crop_longitude",
         "widget-type": "input",
         "column-group": "Crop planned inputs",
         "widget-label": "Crop longitude",
         "widget-readonly": true,
         "widget-data-path": "crop_longitude"
        },
        {
         "widget": "number",
         "column-key": "actual_yield",
         "widget-type": "input",
         "widget-label": "Actual Yield (quintal)",
         "widget-readonly": false,
         "widget-data-path": "actual_yield",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "select",
         "column-key": "cultivation_type",
         "widget-type": "input",
         "widget-label": "Cultivation Type",
         "widget-readonly": false,
         "widget-data-path": "cultivation_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "FARM_MACHINERY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "multi-select",
         "column-key": "land_prep_method",
         "widget-type": "input",
         "widget-label": "Land Preparation Method",
         "widget-readonly": false,
         "widget-data-path": "land_prep_method",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"attribute_id": "LAND_PREPARATION_METHOD"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "actual_seed_class",
         "widget-type": "input",
         "column-group": "Seed details",
         "widget-label": "Seed Type",
         "widget-readonly": false,
         "widget-data-path": "actual_seed_class",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "SEED_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "actual_seed_source",
         "widget-type": "input",
         "column-group": "Seed details",
         "widget-label": "Seed Source",
         "widget-readonly": false,
         "widget-data-path": "actual_seed_source",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "SEED_SOURCE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "seed_variety",
         "widget-type": "input",
         "column-group": "Seed details",
         "widget-label": "Variety",
         "widget-readonly": false,
         "widget-data-path": "seed_variety",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 1000, "attribute_id": "SEED_VARIETY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "number",
         "column-key": "actual_seed_qty",
         "widget-type": "input",
         "column-group": "Seed details",
         "widget-label": "Actual Seed Quantity (kg)",
         "widget-readonly": false,
         "widget-data-path": "actual_seed_qty",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "select",
         "column-key": "actual_fertilizer_type",
         "widget-type": "input",
         "column-group": "Seed details",
         "widget-label": "Actual Fertilizer Type",
         "widget-readonly": false,
         "widget-data-path": "actual_fertilizer_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "FERTILIZER_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "number",
         "column-key": "actual_fertilizer_qty",
         "widget-type": "input",
         "column-group": "Seed details",
         "widget-label": "Actual Fertilizer Quantity (kg)",
         "widget-readonly": false,
         "widget-data-path": "actual_fertilizer_qty",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "select",
         "column-key": "water_source",
         "widget-type": "input",
         "column-group": "Water source details",
         "widget-label": "Water Source",
         "widget-readonly": false,
         "widget-data-path": "water_source",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "water_source_method",
         "widget-type": "input",
         "column-group": "Water source details",
         "widget-label": "Water application method",
         "widget-readonly": false,
         "widget-data-path": "water_source_method",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE_METHOD"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "water_source_frequency",
         "widget-type": "input",
         "column-group": "Water source details",
         "widget-label": "Watering frequency",
         "widget-readonly": false,
         "widget-data-path": "water_source_frequency",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE_FREQUENCY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "text",
         "column-key": "da_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent name",
         "widget-readonly": false,
         "widget-data-path": "da_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_da_name"
         }
        },
        {
         "widget": "text",
         "column-key": "da_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent mobile number",
         "widget-readonly": false,
         "widget-data-path": "da_mobile_number"
        },
        {
         "widget": "text",
         "column-key": "supervisor_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Name",
         "widget-readonly": false,
         "widget-data-path": "supervisor_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_supervisor_name"
         }
        },
        {
         "widget": "text",
         "column-key": "supervisor_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Mobile Number",
         "widget-readonly": false,
         "widget-data-path": "supervisor_mobile_number"
        }
       ],
       "widget-data-add-label": "add_cultivation_line",
       "widget-data-operations": {"add": true, "edit": true, "remove": true},
       "widget-data-visible-columns": ["land_id", "season", "commodity", "actual_crop_area"],
       "widget-data-dialog-title-add": "Add Cultivation",
       "widget-data-dialog-title-edit": "Edit Cultivation"
      }
     ],
     "panel-id": "vertical_panel_cs_cultivation_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_cultivation_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_cultivation_details_section_01",
 "section-title": "Cultivation / Land Preparation Details",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_harvest_details_section_01','c40d0a7c-9f31-5c89-9743-e83d6d6c7683',FALSE,'cs_harvest_details','Harvest details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "cs_harvest_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Harvest",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "c40d0a7c-9f31-5c89-9743-e83d6d6c7683.records",
       "widget-data-columns": [
        {
         "widget": "multi-select",
         "column-key": "cluster_status",
         "widget-type": "input",
         "widget-label": "Cluster / non cluster status",
         "widget-readonly": false,
         "widget-data-path": "cluster_status",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CLUSTER_STATUS"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "is_cluster_land_recorded",
         "widget-type": "input",
         "widget-label": "Is planning record created?",
         "widget-readonly": false,
         "widget-data-path": "is_cluster_land_recorded",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": true}, {"label": "No", "value": false}]},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_land_id",
         "widget-type": "input",
         "widget-label": "Land ID (cluster)",
         "widget-readonly": false,
         "widget-data-path": "cluster_land_id",
         "widget-data-options": {
          "actions": [
           {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}},
           {
            "action": "require",
            "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}
           }
          ]
         },
         "widget-data-validation": {"pattern": "\\S", "patternMessage": "validation_land_id", "maxLength": 50}
        },
        {
         "widget": "select",
         "column-key": "cluster_region",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Region",
         "widget-readonly": false,
         "widget-data-path": "cluster_region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l1"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "cluster_zone",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Zone",
         "widget-readonly": false,
         "widget-data-path": "cluster_zone",
         "oan-parent-column": "cluster_region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l2"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "cluster_woreda",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Woreda",
         "widget-readonly": false,
         "widget-data-path": "cluster_woreda",
         "oan-parent-column": "cluster_zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l3"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "cluster_kebele",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Kebele",
         "widget-readonly": false,
         "widget-data-path": "cluster_kebele",
         "oan-parent-column": "cluster_woreda",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l4"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_sub_kebele",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Sub-kebele",
         "widget-readonly": false,
         "widget-data-path": "cluster_sub_kebele",
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_latitude",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Plot latitude",
         "widget-readonly": false,
         "widget-data-path": "cluster_latitude",
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_longitude",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Plot longitude",
         "widget-readonly": false,
         "widget-data-path": "cluster_longitude",
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_name",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Farmer production cluster name",
         "widget-readonly": false,
         "widget-data-path": "cluster_name",
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "cluster_crop_maturity_status",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Crop Maturity Status",
         "widget-readonly": false,
         "widget-data-path": "cluster_crop_maturity_status",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Ready For Harvest", "value": "READY_FOR_HARVEST"},
           {"label": "Not yet ready for harvest", "value": "NOT_YET_READY_FOR_HARVEST"}
          ]
         },
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "date",
         "column-key": "cluster_harvest_date",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Harvest date (cluster)",
         "widget-readonly": false,
         "widget-data-path": "cluster_harvest_date",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {
          "action": "show",
          "minDate": "1900-01-01",
          "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"},
          "minDateMessage": "validation_cluster_harvest_date_min"
         }
        },
        {
         "widget": "number",
         "column-key": "cluster_area_harvested",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Area harvested, cluster (hectares)",
         "widget-readonly": false,
         "widget-data-path": "cluster_area_harvested",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "cluster_qty_harvested",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Quantity harvested, cluster (quintal)",
         "widget-readonly": false,
         "widget-data-path": "cluster_qty_harvested",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "cluster_post_harvest_loss_pct",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Post-harvest Loss (%)",
         "widget-readonly": false,
         "widget-data-path": "cluster_post_harvest_loss_pct",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "cluster_qty_stored",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Quantity Stored (quintal)",
         "widget-readonly": false,
         "widget-data-path": "cluster_qty_stored",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "cluster_qty_sold",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Quantity Sold (quintal)",
         "widget-readonly": false,
         "widget-data-path": "cluster_qty_sold",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "is_land_recorded",
         "widget-type": "input",
         "widget-label": "Is planning record created?",
         "widget-readonly": false,
         "widget-data-path": "is_land_recorded",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": true}, {"label": "No", "value": false}]},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "land_id",
         "widget-type": "input",
         "widget-label": "Land ID",
         "widget-readonly": false,
         "widget-data-path": "land_id",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}
           },
           {
            "action": "require",
            "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}
           }
          ]
         },
         "widget-data-validation": {"pattern": "\\S", "patternMessage": "validation_land_id", "maxLength": 50}
        },
        {
         "widget": "select",
         "column-key": "is_plot_not_registered",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Is plot registered?",
         "widget-readonly": false,
         "widget-data-path": "is_plot_not_registered",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": false}, {"label": "No", "value": true}]},
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "plot_category",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Plot Category",
         "widget-readonly": false,
         "widget-data-path": "plot_category",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "PLOT_CATEGORY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "ownership_type",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Ownership Type",
         "widget-readonly": false,
         "widget-data-path": "ownership_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "LAND_OWNERSHIP_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "number",
         "column-key": "land_area",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Total land area (hectares)",
         "widget-readonly": false,
         "widget-data-path": "land_area",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "soil_fertility_type",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Soil Fertility",
         "widget-readonly": false,
         "widget-data-path": "soil_fertility_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "SOIL_FERTILITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "region",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Region",
         "widget-readonly": false,
         "widget-data-path": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l1"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "zone",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Zone",
         "widget-readonly": false,
         "widget-data-path": "zone",
         "oan-parent-column": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l2"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "woreda",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Woreda",
         "widget-readonly": false,
         "widget-data-path": "woreda",
         "oan-parent-column": "zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l3"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "kebele",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Kebele",
         "widget-readonly": false,
         "widget-data-path": "kebele",
         "oan-parent-column": "woreda",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l4"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "oan-geo-point",
         "column-key": "map_location",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Map location",
         "oan-row-paths": {
          "levels": {"l1": "region", "l2": "zone", "l3": "woreda", "l4": "kebele"},
          "latitude": "latitude",
          "longitude": "longitude"
         },
         "widget-readonly": false,
         "widget-data-format": {
          "bounds": [[-90, -180], [90, 180]],
          "height": 320,
          "minZoom": 5,
          "boundaries": {
           "url": "/api/master-data/geo-boundary?level=woreda",
           "geoSource": {
            "method": "POST",
            "service": "master-data",
            "levelsEndpoint": "get-all-g2p-geo-levels",
            "valuesEndpoint": "geo-level-values"
           }
          }
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}},
         "column-visible-in-table": false
        },
        {
         "widget": "text",
         "column-key": "latitude",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Latitude",
         "widget-readonly": true,
         "widget-data-path": "latitude",
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "text",
         "column-key": "longitude",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Longitude",
         "widget-readonly": true,
         "widget-data-path": "longitude",
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "commodity",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Actual crop name",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "commodity",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 300, "attribute_id": "CROP_COMMODITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "crop_maturity_status",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Crop Maturity Status",
         "widget-readonly": false,
         "widget-data-path": "crop_maturity_status",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Ready For Harvest", "value": "READY_FOR_HARVEST"},
           {"label": "Not yet ready for harvest", "value": "NOT_YET_READY_FOR_HARVEST"}
          ]
         },
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "date",
         "column-key": "harvest_date",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Harvest Date",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "harvest_date",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {
          "action": "show",
          "minDate": "1900-01-01",
          "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"},
          "minDateMessage": "validation_harvest_date_min"
         },
         "widget-data-placeholder": "Day/month/year"
        },
        {
         "widget": "number",
         "column-key": "area_harvested",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Area harvested (hectares)",
         "widget-readonly": false,
         "widget-data-path": "area_harvested",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "qty_harvested",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Quantity Harvested (quintal)",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "qty_harvested",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "post_harvest_loss_pct",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Post-harvest Loss (%)",
         "widget-readonly": false,
         "widget-data-path": "post_harvest_loss_pct",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "qty_stored",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Quantity Stored (quintal)",
         "widget-readonly": false,
         "widget-data-path": "qty_stored",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "qty_sold",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Quantity Sold (quintal)",
         "widget-readonly": false,
         "widget-data-path": "qty_sold",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "yield_kg_ha",
         "widget-type": "input",
         "column-group": "Production result",
         "widget-label": "Yield (kg per hectare)",
         "widget-readonly": true,
         "widget-data-path": "yield_kg_ha",
         "widget-data-format": {"textAlign": "left", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "yield_performance_pct",
         "widget-type": "input",
         "column-group": "Production result",
         "widget-label": "Yield performance (%)",
         "widget-readonly": true,
         "widget-data-path": "yield_performance_pct",
         "widget-data-format": {"textAlign": "left", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "fertilizer_efficiency",
         "widget-type": "input",
         "column-group": "Production result",
         "widget-label": "Fertilizer Efficiency",
         "widget-readonly": true,
         "widget-data-path": "fertilizer_efficiency",
         "widget-data-format": {"textAlign": "left", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "land_utilization_rate",
         "widget-type": "input",
         "column-group": "Production result",
         "widget-label": "Land utilization rate",
         "widget-readonly": true,
         "widget-data-path": "land_utilization_rate",
         "widget-data-format": {"textAlign": "left", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "seed_productivity",
         "widget-type": "input",
         "column-group": "Production result",
         "widget-label": "Seed Productivity",
         "widget-readonly": true,
         "widget-data-path": "seed_productivity",
         "widget-data-format": {"textAlign": "left", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "da_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent name",
         "widget-readonly": false,
         "widget-data-path": "da_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_da_name"
         }
        },
        {
         "widget": "text",
         "column-key": "da_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent mobile number",
         "widget-readonly": false,
         "widget-data-path": "da_mobile_number"
        },
        {
         "widget": "text",
         "column-key": "supervisor_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Name",
         "widget-readonly": false,
         "widget-data-path": "supervisor_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_supervisor_name"
         }
        },
        {
         "widget": "text",
         "column-key": "supervisor_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Mobile Number",
         "widget-readonly": false,
         "widget-data-path": "supervisor_mobile_number"
        }
       ],
       "widget-data-add-label": "add_harvest_line",
       "widget-data-operations": {"add": true, "edit": true, "remove": true},
       "widget-data-visible-columns": ["land_id", "cluster_land_id", "cluster_name", "harvest_date", "cluster_harvest_date", "area_harvested", "cluster_area_harvested", "qty_harvested", "cluster_qty_harvested"],
       "widget-data-dialog-title-add": "Add Harvest",
       "widget-data-dialog-title-edit": "Edit Harvest"
      }
     ],
     "panel-id": "vertical_panel_cs_harvest_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_harvest_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_harvest_details_section_01",
 "section-title": "Harvest Details",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_infestation_details_section_01','17cab427-590c-5db2-b6dc-5e224de97f65',FALSE,'cs_infestation_details','Infestation incident details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "cs_infestation_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Infestation Incidents",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "17cab427-590c-5db2-b6dc-5e224de97f65.records",
       "widget-data-columns": [
        {
         "widget": "text",
         "column-key": "infestation_id",
         "widget-type": "input",
         "widget-label": "Incident record ID",
         "widget-readonly": true,
         "widget-data-path": "infestation_id"
        },
        {
         "widget": "text",
         "column-key": "land_id",
         "widget-type": "input",
         "widget-label": "Land ID",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "land_id",
         "widget-data-validation": {"pattern": "\\S", "patternMessage": "validation_land_id", "maxLength": 50}
        },
        {
         "widget": "select",
         "column-key": "cluster_status",
         "widget-type": "input",
         "widget-label": "Cluster / non cluster status",
         "widget-readonly": false,
         "widget-data-path": "cluster_status",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CLUSTER_STATUS"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "text",
         "column-key": "cluster_name",
         "widget-type": "input",
         "widget-label": "Farmer production cluster name",
         "widget-readonly": false,
         "widget-data-path": "cluster_name",
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "commodity",
         "widget-type": "input",
         "widget-label": "Crop type affected",
         "widget-readonly": false,
         "widget-data-path": "commodity",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 300, "attribute_id": "CROP_COMMODITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "infestation_type",
         "widget-type": "input",
         "widget-label": "Type of infestation",
         "widget-readonly": false,
         "widget-data-path": "infestation_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "INFESTATION_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "pest_type",
         "widget-type": "input",
         "widget-label": "Pest type",
         "widget-readonly": false,
         "widget-data-path": "pest_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "PEST"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_PEST", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "pest_name",
         "widget-type": "input",
         "widget-label": "Pest name",
         "widget-readonly": false,
         "widget-data-path": "pest_name",
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_PEST", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "pesticide_method",
         "widget-type": "input",
         "widget-label": "Method of control (pest)",
         "widget-readonly": false,
         "widget-data-path": "pesticide_method",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "PEST_CONTROL_ACTION"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_PEST", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "pesticide_type",
         "widget-type": "input",
         "widget-label": "Pesticide type",
         "widget-readonly": false,
         "widget-data-path": "pesticide_type",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Insecticide", "value": "insecticide"},
           {"label": "Fungicide", "value": "fungicide"},
           {"label": "Herbicide", "value": "herbicide"},
           {"label": "Rodenticide", "value": "rodenticide"},
           {"label": "Bactericide", "value": "bactericide"},
           {"label": "Nematicide", "value": "nematicide"},
           {"label": "Acaricide / miticide", "value": "acaricide"},
           {"label": "Molluscicide", "value": "molluscicide"},
           {"label": "Termiticide", "value": "termiticide"},
           {"label": "Avicide", "value": "avicide"},
           {"label": "Piscicide", "value": "piscicide"},
           {"label": "Algicide", "value": "algicide"},
           {"label": "Virucide", "value": "virucide"}
          ]
         },
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_PEST", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "pesticide_name",
         "widget-type": "input",
         "widget-label": "Pesticide name",
         "widget-readonly": false,
         "widget-data-path": "pesticide_name",
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_PEST", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "pesticide_frequency",
         "widget-type": "input",
         "widget-label": "Frequency of application",
         "widget-readonly": false,
         "widget-data-path": "pesticide_frequency",
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_PEST", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "weed_type",
         "widget-type": "input",
         "widget-label": "Weed type",
         "widget-readonly": false,
         "widget-data-path": "weed_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WEED"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_WEED", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "weed_name",
         "widget-type": "input",
         "widget-label": "Weed name",
         "widget-readonly": false,
         "widget-data-path": "weed_name",
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_WEED", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "weed_control_method",
         "widget-type": "input",
         "widget-label": "Method of control (weed)",
         "widget-readonly": false,
         "widget-data-path": "weed_control_method",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Chemical spray", "value": "chemical_spray"},
           {"label": "Hand picking", "value": "hand_picking"},
           {"label": "Early harvesting", "value": "early_harvesting"}
          ]
         },
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_WEED", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "weedicide_type",
         "widget-type": "input",
         "widget-label": "Weedicide type",
         "widget-readonly": false,
         "widget-data-path": "weedicide_type",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Pre-emergent herbicide", "value": "pre_emergent"},
           {"label": "Post-emergent herbicide", "value": "post_emergent"},
           {"label": "Systemic herbicide", "value": "systemic"},
           {"label": "Contact herbicide", "value": "contact"},
           {"label": "Graminicide", "value": "graminicide"},
           {"label": "Broadleaf herbicide", "value": "broadleaf"},
           {"label": "Sedge herbicide", "value": "sedge"},
           {"label": "Aquatic herbicide", "value": "aquatic"},
           {"label": "Foliar herbicide", "value": "foliar"},
           {"label": "Soil herbicide", "value": "soil"}
          ]
         },
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_WEED", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "weedicide_name",
         "widget-type": "input",
         "widget-label": "Weedicide name",
         "widget-readonly": false,
         "widget-data-path": "weedicide_name",
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_WEED", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "weedicide_frequency",
         "widget-type": "input",
         "widget-label": "Frequency of application",
         "widget-readonly": false,
         "widget-data-path": "weedicide_frequency",
         "widget-data-options": {"action": "show", "condition": {"field": "infestation_type", "value": "INFT_WEED", "operator": "contains"}}
        },
        {
         "widget": "multi-select",
         "column-key": "disease_type",
         "widget-type": "input",
         "widget-label": "Disease type",
         "widget-readonly": false,
         "widget-data-path": "disease_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROP_DISEASE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFT_DISEASE", "operator": "contains"}
         }
        },
        {
         "widget": "text",
         "column-key": "disease_name",
         "widget-type": "input",
         "widget-label": "Disease name",
         "widget-readonly": false,
         "widget-data-path": "disease_name",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFT_DISEASE", "operator": "contains"}
         }
        },
        {
         "widget": "select",
         "column-key": "disease_control_method",
         "widget-type": "input",
         "widget-label": "Method of control (disease)",
         "widget-readonly": false,
         "widget-data-path": "disease_control_method",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Chemical spray", "value": "chemical_spray"},
           {"label": "Hand picking", "value": "hand_picking"},
           {"label": "Early harvesting", "value": "early_harvesting"}
          ]
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFT_DISEASE", "operator": "contains"}
         }
        },
        {
         "widget": "select",
         "column-key": "fungicide_type",
         "widget-type": "input",
         "widget-label": "Fungicide/bactericide type",
         "widget-readonly": false,
         "widget-data-path": "fungicide_type",
         "widget-data-source": {
          "type": "static",
          "options": [{"label": "Fungicide", "value": "fungicide"}, {"label": "Bactericide", "value": "bactericide"}]
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFT_DISEASE", "operator": "contains"}
         }
        },
        {
         "widget": "text",
         "column-key": "fungicide_name",
         "widget-type": "input",
         "widget-label": "Fungicide/bactericide name",
         "widget-readonly": false,
         "widget-data-path": "fungicide_name",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFT_DISEASE", "operator": "contains"}
         }
        },
        {
         "widget": "text",
         "column-key": "disease_frequency_of_application",
         "widget-type": "input",
         "widget-label": "Frequency of application",
         "widget-readonly": false,
         "widget-data-path": "disease_frequency_of_application",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFT_DISEASE", "operator": "contains"}
         }
        },
        {
         "widget": "select",
         "column-key": "nutrient_type",
         "widget-type": "input",
         "widget-label": "Nutrient type",
         "widget-readonly": false,
         "widget-data-path": "nutrient_type",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Macronutrient", "value": "macronutrient"},
           {"label": "Secondary nutrient", "value": "secondary_nutrient"},
           {"label": "Micronutrient", "value": "micronutrient"}
          ]
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_NUTRIENT", "operator": "contains"}
         }
        },
        {
         "widget": "text",
         "column-key": "nutrient_name",
         "widget-type": "input",
         "widget-label": "Nutrient name",
         "widget-readonly": false,
         "widget-data-path": "nutrient_name",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_NUTRIENT", "operator": "contains"}
         }
        },
        {
         "widget": "select",
         "column-key": "nutrient_control_method",
         "widget-type": "input",
         "widget-label": "Method of control (nutrient)",
         "widget-readonly": false,
         "widget-data-path": "nutrient_control_method",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Soil application", "value": "soil_application"},
           {"label": "Foliar spray", "value": "foliar_spray"},
           {"label": "Organic amendment", "value": "organic_amendment"},
           {"label": "Cultural (e.g. liming, crop rotation)", "value": "cultural"}
          ]
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_NUTRIENT", "operator": "contains"}
         }
        },
        {
         "widget": "select",
         "column-key": "nutrient_fertilizer_type",
         "widget-type": "input",
         "widget-label": "Fertilizer/amendment type",
         "widget-readonly": false,
         "widget-data-path": "nutrient_fertilizer_type",
         "widget-data-source": {
          "type": "static",
          "options": [{"label": "Organic", "value": "organic"}, {"label": "Inorganic", "value": "inorganic"}]
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_NUTRIENT", "operator": "contains"}
         }
        },
        {
         "widget": "text",
         "column-key": "nutrient_fertilizer_name",
         "widget-type": "input",
         "widget-label": "Fertilizer/amendment name",
         "widget-readonly": false,
         "widget-data-path": "nutrient_fertilizer_name",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_NUTRIENT", "operator": "contains"}
         }
        },
        {
         "widget": "text",
         "column-key": "nutrient_frequency_of_application",
         "widget-type": "input",
         "widget-label": "Frequency of application",
         "widget-readonly": false,
         "widget-data-path": "nutrient_frequency_of_application",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_NUTRIENT", "operator": "contains"}
         }
        },
        {
         "widget": "select",
         "column-key": "shock_type",
         "widget-type": "input",
         "widget-label": "Shock type",
         "widget-readonly": false,
         "widget-data-path": "shock_type",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Frost", "value": "frost"},
           {"label": "Flood", "value": "flood"},
           {"label": "Hail", "value": "hail"},
           {"label": "Drought", "value": "drought"}
          ]
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_CLIMATE", "operator": "contains"}
         }
        },
        {
         "widget": "text",
         "column-key": "shock_event_name",
         "widget-type": "input",
         "widget-label": "Shock event name/description",
         "widget-readonly": false,
         "widget-data-path": "shock_event_name",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_CLIMATE", "operator": "contains"}
         }
        },
        {
         "widget": "select",
         "column-key": "climate_control_method",
         "widget-type": "input",
         "widget-label": "Method of control (climate)",
         "widget-readonly": false,
         "widget-data-path": "climate_control_method",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Drainage", "value": "drainage"},
           {"label": "Irrigation", "value": "irrigation"},
           {"label": "Shelter/covering", "value": "shelter"},
           {"label": "Replanting", "value": "replanting"},
           {"label": "Windbreak", "value": "windbreak"},
           {"label": "None", "value": "none"}
          ]
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_CLIMATE", "operator": "contains"}
         }
        },
        {
         "widget": "select",
         "column-key": "recovery_input_type",
         "widget-type": "input",
         "widget-label": "Recovery input type",
         "widget-readonly": false,
         "widget-data-path": "recovery_input_type",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Soil conditioner", "value": "soil_conditioner"},
           {"label": "Replanting material", "value": "replanting_material"},
           {"label": "Irrigation equipment", "value": "irrigation_equipment"},
           {"label": "None", "value": "none"}
          ]
         },
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_CLIMATE", "operator": "contains"}
         }
        },
        {
         "widget": "text",
         "column-key": "recovery_input_name",
         "widget-type": "input",
         "widget-label": "Recovery input name",
         "widget-readonly": false,
         "widget-data-path": "recovery_input_name",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_CLIMATE", "operator": "contains"}
         }
        },
        {
         "widget": "text",
         "column-key": "climate_frequency_of_application",
         "widget-type": "input",
         "widget-label": "Frequency of application",
         "widget-readonly": false,
         "widget-data-path": "climate_frequency_of_application",
         "widget-data-options": {
          "action": "show",
          "condition": {"field": "infestation_type", "value": "INFESTATION_TYPE_CLIMATE", "operator": "contains"}
         }
        },
        {
         "widget": "select",
         "column-key": "growth_stage",
         "widget-type": "input",
         "widget-label": "Growth Stage",
         "widget-readonly": false,
         "widget-data-path": "growth_stage",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROP_GROWTH_STAGE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "date",
         "column-key": "observation_date",
         "widget-type": "input",
         "widget-label": "Date of observation",
         "widget-readonly": false,
         "widget-data-path": "observation_date",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_observation_date_min"},
         "widget-data-placeholder": "Day/month/year"
        },
        {
         "widget": "select",
         "column-key": "severity_level",
         "widget-type": "input",
         "widget-label": "Severity Level",
         "widget-readonly": false,
         "widget-data-path": "severity_level",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "INFESTATION_SEVERITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "text",
         "column-key": "estimated_damage_pct",
         "widget-type": "input",
         "column-group": "Damage metrics",
         "widget-label": "Estimated Crop Damage (%)",
         "widget-readonly": false,
         "widget-data-path": "estimated_damage_pct",
         "widget-data-placeholder": "A percentage from 0 to 100"
        }
       ],
       "widget-data-add-label": "add_infestation_line",
       "widget-data-operations": {"add": true, "edit": true, "remove": true},
       "widget-data-visible-columns": ["land_id", "commodity", "infestation_type", "severity_level", "estimated_damage_pct"],
       "widget-data-dialog-title-add": "Add Infestation Incident",
       "widget-data-dialog-title-edit": "Edit Infestation Incident"
      }
     ],
     "panel-id": "vertical_panel_cs_infestation_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_infestation_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_infestation_details_section_01",
 "section-title": "Infestation Incident Details",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_intake_record_section_01','6b06a95a-9a6c-5a33-a33d-c1625716c59c',FALSE,'cs_intake_record','Farmer identity',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "farmer_id",
       "widget-type": "input",
       "widget-label": "Farmer ID",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.farmer_id",
       "widget-data-validation": {"pattern": "^\\s*FR-[0-9]{10}\\s*$", "patternMessage": "validation_farmer_id"},
       "widget-data-placeholder": "FR- followed by 10 digits"
      },
      {
       "widget": "text",
       "widget-id": "fayda_fan_id",
       "widget-type": "input",
       "widget-label": "Fayda Alias Number (FAN)",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.fayda_fan_id",
       "widget-data-validation": {"pattern": "^\\s*[0-9](?:\\s*[0-9]){15}\\s*$", "patternMessage": "validation_fayda_fan_id"},
       "widget-data-placeholder": "16-digit FAN"
      }
     ],
     "panel-id": "vertical_panel_cs_intake_record_ids",
     "panel-orientation": "vertical"
    },
    {"widgets": [], "panel-id": "vertical_panel_cs_intake_record_verification", "panel-orientation": "vertical"}
   ],
   "panel-id": "horizontal_panel_cs_intake_record",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_intake_record_section_01",
 "section-title": "Farmer Identity",
 "section-editable": true,
 "section-required-for-submit": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_intake_season_section_01','6b06a95a-9a6c-5a33-a33d-c1625716c59c',FALSE,'cs_intake_season','Production season',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "widgets": [
    {
     "widget": "select",
     "widget-id": "crop_year",
     "widget-type": "input",
     "widget-label": "Crop year",
     "widget-readonly": false,
     "widget-required": true,
     "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.crop_year",
     "widget-data-source": {
      "type": "api",
      "method": "POST",
      "params": {"page_size": 50, "attribute_id": "CROP_YEAR"},
      "service": "attributes",
      "endpoint": "values",
      "labelKey": "value_display",
      "valueKey": "value_code"
     }
    },
    {
     "widget": "select",
     "widget-id": "production_season",
     "widget-type": "input",
     "widget-label": "Production season",
     "widget-readonly": false,
     "widget-required": true,
     "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.production_season",
     "widget-data-source": {
      "type": "api",
      "method": "POST",
      "params": {"page_size": 50, "attribute_id": "CROP_SEASON"},
      "service": "attributes",
      "endpoint": "values",
      "labelKey": "value_display",
      "valueKey": "value_code"
     }
    }
   ],
   "panel-id": "vertical_panel_cs_intake_season",
   "panel-orientation": "vertical"
  }
 ],
 "section-id": "cropsown_intake_season_section_01",
 "section-title": "Production season",
 "section-editable": true,
 "section-required-for-submit": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_planning_details_section_01','0c0343ca-bac1-5c41-ae5d-72476fa21033',FALSE,'cs_planning_details','Crop planning details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "cs_planning_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Crop Planning",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "0c0343ca-bac1-5c41-ae5d-72476fa21033.records",
       "widget-data-columns": [
        {
         "widget": "select",
         "column-key": "is_plot_not_registered",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Is plot registered?",
         "widget-readonly": false,
         "widget-data-path": "is_plot_not_registered",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": false}, {"label": "No", "value": true}]}
        },
        {
         "widget": "text",
         "column-key": "land_id",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Land ID",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "land_id",
         "widget-data-validation": {"pattern": "\\S", "patternMessage": "validation_land_id", "maxLength": 50}
        },
        {
         "widget": "select",
         "column-key": "plot_category",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Plot Category",
         "widget-readonly": false,
         "widget-data-path": "plot_category",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "PLOT_CATEGORY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "ownership_type",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Ownership Type",
         "widget-readonly": false,
         "widget-data-path": "ownership_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "LAND_OWNERSHIP_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "number",
         "column-key": "land_area",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Total land area (hectares)",
         "widget-readonly": false,
         "widget-data-path": "land_area",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "select",
         "column-key": "soil_fertility_type",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Soil Fertility",
         "widget-readonly": false,
         "widget-data-path": "soil_fertility_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "SOIL_FERTILITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "region",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Region",
         "widget-readonly": false,
         "widget-data-path": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l1"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id"
         }
        },
        {
         "widget": "select",
         "column-key": "zone",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Zone",
         "widget-readonly": false,
         "widget-data-path": "zone",
         "oan-parent-column": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l2"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         }
        },
        {
         "widget": "select",
         "column-key": "woreda",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Woreda",
         "widget-readonly": false,
         "widget-data-path": "woreda",
         "oan-parent-column": "zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l3"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         }
        },
        {
         "widget": "select",
         "column-key": "kebele",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Kebele",
         "widget-readonly": false,
         "widget-data-path": "kebele",
         "oan-parent-column": "woreda",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l4"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         }
        },
        {
         "widget": "oan-geo-point",
         "column-key": "map_location",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Map location",
         "oan-row-paths": {
          "levels": {"l1": "region", "l2": "zone", "l3": "woreda", "l4": "kebele"},
          "latitude": "latitude",
          "longitude": "longitude"
         },
         "widget-readonly": false,
         "widget-data-format": {
          "bounds": [[-90, -180], [90, 180]],
          "height": 320,
          "minZoom": 5,
          "boundaries": {
           "url": "/api/master-data/geo-boundary?level=woreda",
           "geoSource": {
            "method": "POST",
            "service": "master-data",
            "levelsEndpoint": "get-all-g2p-geo-levels",
            "valuesEndpoint": "geo-level-values"
           }
          }
         },
         "column-visible-in-table": false
        },
        {
         "widget": "text",
         "column-key": "latitude",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Latitude",
         "widget-readonly": true,
         "widget-data-path": "latitude"
        },
        {
         "widget": "text",
         "column-key": "longitude",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Longitude",
         "widget-readonly": true,
         "widget-data-path": "longitude"
        },
        {
         "widget": "select",
         "column-key": "season",
         "widget-type": "input",
         "column-group": "Season details",
         "widget-label": "Season",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "season",
         "oan-season-dates": {"start": "start_gc", "end": "end_gc", "year": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.crop_year"},
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROP_SEASON"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "date",
         "column-key": "start_gc",
         "widget-type": "input",
         "widget-label": "Start date",
         "widget-readonly": false,
         "widget-data-path": "start_gc",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_start_gc_min"}
        },
        {
         "widget": "date",
         "column-key": "end_gc",
         "widget-type": "input",
         "widget-label": "End date",
         "widget-readonly": false,
         "widget-data-path": "end_gc",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_end_gc_min"}
        },
        {
         "widget": "select",
         "column-key": "crop_category",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Crop Category",
         "widget-readonly": false,
         "widget-data-path": "crop_category",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROP_CATEGORY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "commodity",
         "oan-crop-filter": {"category": "crop_category", "fill": {"scientific_name": "scientific_name", "local_name": "local_name", "growth_duration_days": "growth_duration_days"}, "fill_if_defined": {"cropping_system": "cropping_system"}},
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Crop",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "commodity",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 300, "attribute_id": "CROP_COMMODITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "text",
         "column-key": "local_name",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Local Name",
         "widget-readonly": false,
         "widget-data-path": "local_name"
        },
        {
         "widget": "text",
         "column-key": "scientific_name",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Scientific Name",
         "widget-readonly": false,
         "widget-data-path": "scientific_name"
        },
        {
         "widget": "select",
         "column-key": "cropping_system",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Cropping System",
         "widget-readonly": false,
         "widget-data-path": "cropping_system",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROPPING_SYSTEM"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "date",
         "column-key": "planned_date",
         "widget-type": "input",
         "column-group": "Crop details",
         "widget-label": "Planned date",
         "widget-readonly": false,
         "widget-data-path": "planned_date",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_planned_date_min"},
         "widget-data-placeholder": "Day/month/year"
        },
        {
         "widget": "number",
         "column-key": "growth_duration_days",
         "widget-type": "input",
         "column-group": "Crop planned inputs",
         "widget-label": "Average growth duration (days)",
         "widget-readonly": false,
         "widget-data-path": "growth_duration_days",
         "widget-data-format": {"textAlign": "right", "numericType": "integer", "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "planned_area",
         "widget-type": "input",
         "column-group": "Crop planned inputs",
         "widget-label": "Planned crop area (hectares)",
         "widget-readonly": false,
         "widget-data-path": "planned_area",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "oan-max-column": "land_area",
         "oan-max-message": "Planned crop area ({value} hectares) cannot be greater than Total land area ({max} hectares)."
        },
        {
         "widget": "number",
         "column-key": "expected_yield",
         "widget-type": "input",
         "column-group": "Crop planned inputs",
         "widget-label": "Expected yield (quintals)",
         "widget-readonly": false,
         "widget-data-path": "expected_yield",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "oan-geo-point",
         "column-key": "crop_map_location",
         "widget-type": "input",
         "column-group": "Crop planned inputs",
         "widget-label": "Crop location",
         "oan-row-paths": {"latitude": "crop_latitude", "longitude": "crop_longitude"},
         "widget-readonly": false,
         "widget-data-format": {"bounds": [[-90, -180], [90, 180]], "height": 320, "minZoom": 5},
         "column-visible-in-table": false
        },
        {
         "widget": "text",
         "column-key": "crop_latitude",
         "widget-type": "input",
         "column-group": "Crop planned inputs",
         "widget-label": "Crop latitude",
         "widget-readonly": true,
         "widget-data-path": "crop_latitude"
        },
        {
         "widget": "text",
         "column-key": "crop_longitude",
         "widget-type": "input",
         "column-group": "Crop planned inputs",
         "widget-label": "Crop longitude",
         "widget-readonly": true,
         "widget-data-path": "crop_longitude"
        },
        {
         "widget": "select",
         "column-key": "seed_class",
         "widget-type": "input",
         "column-group": "Seed planned inputs",
         "widget-label": "Seed Type",
         "widget-readonly": false,
         "widget-data-path": "seed_class",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "SEED_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "seed_source",
         "widget-type": "input",
         "column-group": "Seed planned inputs",
         "widget-label": "Seed Source",
         "widget-readonly": false,
         "widget-data-path": "seed_source",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "SEED_SOURCE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "seed_variety",
         "widget-type": "input",
         "column-group": "Seed planned inputs",
         "widget-label": "Variety",
         "widget-readonly": false,
         "widget-data-path": "seed_variety",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 1000, "attribute_id": "SEED_VARIETY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "number",
         "column-key": "planned_seed_qty",
         "widget-type": "input",
         "column-group": "Seed planned inputs",
         "widget-label": "Planned Seed Quantity (kg)",
         "widget-readonly": false,
         "widget-data-path": "planned_seed_qty",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "select",
         "column-key": "planned_fertilizer_type",
         "widget-type": "input",
         "column-group": "Seed planned inputs",
         "widget-label": "Planned Fertilizer Type",
         "widget-readonly": false,
         "widget-data-path": "planned_fertilizer_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "FERTILIZER_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "number",
         "column-key": "planned_fertilizer_qty",
         "widget-type": "input",
         "column-group": "Seed planned inputs",
         "widget-label": "Planned Fertilizer Quantity (kg)",
         "widget-readonly": false,
         "widget-data-path": "planned_fertilizer_qty",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","}
        },
        {
         "widget": "number",
         "column-key": "planned_labor",
         "widget-type": "input",
         "column-group": "Seed planned inputs",
         "widget-label": "Planned Labour",
         "widget-readonly": false,
         "widget-data-path": "planned_labor",
         "widget-data-format": {"textAlign": "right", "numericType": "integer", "thousandSeparator": ","}
        },
        {
         "widget": "select",
         "column-key": "water_source",
         "widget-type": "input",
         "column-group": "Seed planned inputs",
         "widget-label": "Water Source",
         "widget-readonly": false,
         "widget-data-path": "water_source",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "water_source_method",
         "widget-type": "input",
         "column-group": "Seed planned inputs",
         "widget-label": "Water application method",
         "widget-readonly": false,
         "widget-data-path": "water_source_method",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE_METHOD"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "water_source_frequency",
         "widget-type": "input",
         "column-group": "Seed planned inputs",
         "widget-label": "Watering frequency",
         "widget-readonly": false,
         "widget-data-path": "water_source_frequency",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "WATER_SOURCE_FREQUENCY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "text",
         "column-key": "da_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent name",
         "widget-readonly": false,
         "widget-data-path": "da_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_da_name"
         }
        },
        {
         "widget": "text",
         "column-key": "da_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent mobile number",
         "widget-readonly": false,
         "widget-data-path": "da_mobile_number"
        },
        {
         "widget": "text",
         "column-key": "supervisor_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Name",
         "widget-readonly": false,
         "widget-data-path": "supervisor_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_supervisor_name"
         }
        },
        {
         "widget": "text",
         "column-key": "supervisor_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Mobile Number",
         "widget-readonly": false,
         "widget-data-path": "supervisor_mobile_number"
        }
       ],
       "widget-data-add-label": "add_planning_line",
       "widget-data-operations": {"add": true, "edit": true, "remove": true},
       "widget-data-visible-columns": ["land_id", "season", "commodity", "planned_area"],
       "widget-data-dialog-title-add": "Add Crop Planning",
       "widget-data-dialog-title-edit": "Edit Crop Planning"
      }
     ],
     "panel-id": "vertical_panel_cs_planning_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_planning_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_planning_details_section_01",
 "section-title": "Crop Planning Details",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_production_details_section_01','b9beb11f-45a7-5ad0-adde-eace5e1b6b27',FALSE,'cs_production_details','Production summary',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "production_id",
       "widget-type": "input",
       "widget-label": "Production ID",
       "widget-readonly": false,
       "widget-data-path": "b9beb11f-45a7-5ad0-adde-eace5e1b6b27.production_id"
      },
      {
       "widget": "select",
       "widget-id": "production_season",
       "widget-type": "input",
       "widget-label": "Production season",
       "widget-readonly": true,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.production_season",
       "widget-data-source": {
        "type": "api",
        "method": "POST",
        "params": {"page_size": 50, "attribute_id": "CROP_SEASON"},
        "service": "attributes",
        "endpoint": "values",
        "labelKey": "value_display",
        "valueKey": "value_code"
       }
      }
     ],
     "panel-id": "vertical_panel_cs_production_summary_1",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "farmer_id",
       "widget-type": "input",
       "widget-label": "Farmer ID",
       "widget-readonly": true,
       "widget-required": true,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.farmer_id",
       "widget-data-validation": {"pattern": "^\\s*FR-[0-9]{10}\\s*$", "patternMessage": "validation_farmer_id"},
       "widget-data-placeholder": "FR- followed by 10 digits"
      },
      {
       "widget": "text",
       "widget-id": "fayda_fan_id",
       "widget-type": "input",
       "widget-label": "Fayda Alias Number (FAN)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.fayda_fan_id",
       "widget-data-validation": {"pattern": "^\\s*[0-9](?:\\s*[0-9]){15}\\s*$", "patternMessage": "validation_fayda_fan_id"},
       "widget-data-placeholder": "16-digit FAN"
      }
     ],
     "panel-id": "vertical_panel_cs_production_farmer_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_production_summary",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_production_details_section_01",
 "section-title": "Production summary",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_sowing_details_section_01','ee41a5f0-a5b6-5a9c-a853-f5c728e4d4b2',FALSE,'cs_sowing_details','Sowing details',FALSE,0,TRUE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "cs_sowing_details_table",
       "widget-type": "dialog-table",
       "widget-label": "Sowing",
       "widget-readonly": false,
       "widget-required": true,
       "widget-data-path": "ee41a5f0-a5b6-5a9c-a853-f5c728e4d4b2.records",
       "widget-data-columns": [
        {
         "widget": "multi-select",
         "column-key": "cluster_status",
         "widget-type": "input",
         "widget-label": "Cluster / non cluster status",
         "widget-readonly": false,
         "widget-data-path": "cluster_status",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CLUSTER_STATUS"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "is_cluster_land_recorded",
         "widget-type": "input",
         "widget-label": "Is planning record created?",
         "widget-readonly": false,
         "widget-data-path": "is_cluster_land_recorded",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": true}, {"label": "No", "value": false}]},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_land_id",
         "widget-type": "input",
         "widget-label": "Land ID (cluster)",
         "widget-readonly": false,
         "widget-data-path": "cluster_land_id",
         "widget-data-options": {
          "actions": [
           {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}},
           {
            "action": "require",
            "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}
           }
          ]
         },
         "widget-data-validation": {"pattern": "\\S", "patternMessage": "validation_land_id", "maxLength": 50}
        },
        {
         "widget": "select",
         "column-key": "cluster_region",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Region",
         "widget-readonly": false,
         "widget-data-path": "cluster_region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l1"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "cluster_zone",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Zone",
         "widget-readonly": false,
         "widget-data-path": "cluster_zone",
         "oan-parent-column": "cluster_region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l2"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "cluster_woreda",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Woreda",
         "widget-readonly": false,
         "widget-data-path": "cluster_woreda",
         "oan-parent-column": "cluster_zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l3"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "cluster_kebele",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Kebele",
         "widget-readonly": false,
         "widget-data-path": "cluster_kebele",
         "oan-parent-column": "cluster_woreda",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l4"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_sub_kebele",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Sub-kebele",
         "widget-readonly": false,
         "widget-data-path": "cluster_sub_kebele",
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_latitude",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Plot latitude",
         "widget-readonly": false,
         "widget-data-path": "cluster_latitude",
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_longitude",
         "widget-type": "input",
         "column-group": "Location details",
         "widget-label": "Plot longitude",
         "widget-readonly": false,
         "widget-data-path": "cluster_longitude",
         "widget-data-options": {"action": "show", "condition": {"field": "is_cluster_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_id",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Cluster ID",
         "widget-readonly": true,
         "widget-data-path": "cluster_id",
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "cluster_name",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Farmer production cluster name",
         "widget-readonly": false,
         "widget-data-path": "cluster_name",
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "cluster_season",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Season (cluster)",
         "widget-readonly": false,
         "widget-data-path": "cluster_season",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROP_SEASON"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}},
           {
            "action": "require",
            "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}
           }
          ]
         }
        },
        {
         "widget": "select",
         "column-key": "agro_ecological_zone",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Agro-ecological Zone",
         "widget-readonly": false,
         "widget-data-path": "agro_ecological_zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "AGRO_ECOLOGICAL_ZONE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "cluster_area_hectare",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Total cultivated area (hectares)",
         "widget-readonly": false,
         "widget-data-path": "cluster_area_hectare",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "cluster_area_sown",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Area sown, cluster (hectares)",
         "widget-readonly": false,
         "widget-data-path": "cluster_area_sown",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "radio",
         "column-key": "cluster_has_pest_disease",
         "widget-type": "input",
         "column-group": "Cluster details",
         "widget-label": "Pest / Disease Occurrence",
         "widget-readonly": false,
         "widget-data-path": "cluster_has_pest_disease",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": true}, {"label": "No", "value": false}]},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "CLUSTERED", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "is_land_recorded",
         "widget-type": "input",
         "widget-label": "Is planning record created?",
         "widget-readonly": false,
         "widget-data-path": "is_land_recorded",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": true}, {"label": "No", "value": false}]},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "land_id",
         "widget-type": "input",
         "widget-label": "Land ID",
         "widget-readonly": false,
         "widget-data-path": "land_id",
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}
           },
           {
            "action": "require",
            "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}
           }
          ]
         },
         "widget-data-validation": {"pattern": "\\S", "patternMessage": "validation_land_id", "maxLength": 50}
        },
        {
         "widget": "select",
         "column-key": "is_plot_not_registered",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Is plot registered?",
         "widget-readonly": false,
         "widget-data-path": "is_plot_not_registered",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": false}, {"label": "No", "value": true}]},
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "plot_category",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Plot Category",
         "widget-readonly": false,
         "widget-data-path": "plot_category",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "PLOT_CATEGORY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "ownership_type",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Ownership Type",
         "widget-readonly": false,
         "widget-data-path": "ownership_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "LAND_OWNERSHIP_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "number",
         "column-key": "land_area",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Total land area (hectares)",
         "widget-readonly": false,
         "widget-data-path": "land_area",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "soil_fertility_type",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Soil Fertility",
         "widget-readonly": false,
         "widget-data-path": "soil_fertility_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "SOIL_FERTILITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "region",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Region",
         "widget-readonly": false,
         "widget-data-path": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l1"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "zone",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Zone",
         "widget-readonly": false,
         "widget-data-path": "zone",
         "oan-parent-column": "region",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l2"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "woreda",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Woreda",
         "widget-readonly": false,
         "widget-data-path": "woreda",
         "oan-parent-column": "zone",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l3"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "kebele",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Kebele",
         "widget-readonly": false,
         "widget-data-path": "kebele",
         "oan-parent-column": "woreda",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"level_id": "l4"},
          "service": "master-data",
          "endpoint": "geo-level-values",
          "labelKey": "level_value_mnemonic",
          "valueKey": "level_value_id",
          "dependsOn": "oan-parent-cell"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "oan-geo-point",
         "column-key": "map_location",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Map location",
         "oan-row-paths": {
          "levels": {"l1": "region", "l2": "zone", "l3": "woreda", "l4": "kebele"},
          "latitude": "latitude",
          "longitude": "longitude"
         },
         "widget-readonly": false,
         "widget-data-format": {
          "bounds": [[-90, -180], [90, 180]],
          "height": 320,
          "minZoom": 5,
          "boundaries": {
           "url": "/api/master-data/geo-boundary?level=woreda",
           "geoSource": {
            "method": "POST",
            "service": "master-data",
            "levelsEndpoint": "get-all-g2p-geo-levels",
            "valuesEndpoint": "geo-level-values"
           }
          }
         },
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}},
         "column-visible-in-table": false
        },
        {
         "widget": "text",
         "column-key": "latitude",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Latitude",
         "widget-readonly": true,
         "widget-data-path": "latitude",
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "text",
         "column-key": "longitude",
         "widget-type": "input",
         "column-group": "Land details",
         "widget-label": "Longitude",
         "widget-readonly": true,
         "widget-data-path": "longitude",
         "widget-data-options": {"action": "show", "condition": {"field": "is_land_recorded", "value": false, "operator": "equals"}}
        },
        {
         "widget": "select",
         "column-key": "season",
         "widget-type": "input",
         "column-group": "Sowing Details",
         "widget-label": "Season",
         "widget-readonly": false,
         "widget-data-path": "season",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "CROP_SEASON"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {
          "actions": [
           {
            "action": "show",
            "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}
           },
           {
            "action": "require",
            "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}
           }
          ]
         }
        },
        {
         "widget": "number",
         "column-key": "area_sown",
         "widget-type": "input",
         "column-group": "Sowing Details",
         "widget-label": "Area sown (hectares)",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "area_sown",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "select",
         "column-key": "commodity",
         "widget-type": "input",
         "column-group": "Sowing Details",
         "widget-label": "Actual crop name",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "commodity",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 300, "attribute_id": "CROP_COMMODITY"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "date",
         "column-key": "sowing_date",
         "widget-type": "input",
         "column-group": "Sowing Details",
         "widget-label": "Sowing date",
         "widget-readonly": false,
         "widget-required": true,
         "widget-data-path": "sowing_date",
         "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker"},
         "widget-data-options": {
          "action": "show",
          "minDate": "1900-01-01",
          "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"},
          "minDateMessage": "validation_sowing_date_min"
         }
        },
        {
         "widget": "select",
         "column-key": "fertilizer_type",
         "widget-type": "input",
         "column-group": "Sowing Details",
         "widget-label": "Actual Fertilizer Type",
         "widget-readonly": false,
         "widget-data-path": "fertilizer_type",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 200, "attribute_id": "FERTILIZER_TYPE"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         },
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "number",
         "column-key": "fertilizer_qty",
         "widget-type": "input",
         "column-group": "Sowing Details",
         "widget-label": "Actual Fertilizer Quantity (kg)",
         "widget-readonly": false,
         "widget-data-path": "fertilizer_qty",
         "widget-data-format": {"textAlign": "right", "numericType": "decimal", "decimalPlaces": 2, "thousandSeparator": ","},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "radio",
         "column-key": "has_pest_disease",
         "widget-type": "input",
         "column-group": "Sowing Details",
         "widget-label": "Pest / Disease Occurrence",
         "widget-readonly": false,
         "widget-data-path": "has_pest_disease",
         "widget-data-source": {"type": "static", "options": [{"label": "Yes", "value": true}, {"label": "No", "value": false}]},
         "widget-data-options": {"action": "show", "condition": {"field": "cluster_status", "value": "INDEPENDENT", "operator": "contains"}}
        },
        {
         "widget": "text",
         "column-key": "da_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent name",
         "widget-readonly": false,
         "widget-data-path": "da_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_da_name"
         }
        },
        {
         "widget": "text",
         "column-key": "da_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Development agent mobile number",
         "widget-readonly": false,
         "widget-data-path": "da_mobile_number"
        },
        {
         "widget": "text",
         "column-key": "supervisor_name",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Name",
         "widget-readonly": false,
         "widget-data-path": "supervisor_name",
         "widget-data-validation": {
          "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
          "patternMessage": "validation_supervisor_name"
         }
        },
        {
         "widget": "text",
         "column-key": "supervisor_mobile_number",
         "widget-type": "input",
         "column-group": "Survey Personnel",
         "widget-label": "Supervisor Mobile Number",
         "widget-readonly": false,
         "widget-data-path": "supervisor_mobile_number"
        }
       ],
       "widget-data-add-label": "add_sowing_line",
       "widget-data-operations": {"add": true, "edit": true, "remove": true},
       "widget-data-visible-columns": ["land_id", "cluster_land_id", "cluster_name", "commodity", "area_sown", "cluster_area_sown", "sowing_date"],
       "widget-data-dialog-title-add": "Add Sowing",
       "widget-data-dialog-title-edit": "Edit Sowing"
      }
     ],
     "panel-id": "vertical_panel_cs_sowing_details_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_sowing_details",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_sowing_details_section_01",
 "section-title": "Sowing Details",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('6b06a95a-9a6c-5a33-a33d-c1625716c59c','cropsown_survey_personnel_section_02','6b06a95a-9a6c-5a33-a33d-c1625716c59c',FALSE,'cs_survey_personnel','Survey personnel',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {"widgets": [], "panel-id": "vertical_panel_cs_survey_personnel_1", "panel-orientation": "vertical"},
    {"widgets": [], "panel-id": "vertical_panel_cs_survey_personnel_2", "panel-orientation": "vertical"}
   ],
   "panel-id": "horizontal_panel_cs_survey_personnel",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_survey_personnel_section_02",
 "section-title": "Survey Personnel",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('fa120001-0000-4000-8000-000000000001','cropsown_farmer_contact_section_01','fa120001-0000-4000-8000-000000000001',FALSE,'cs_farmer_contact','Farmer contact and address',FALSE,0,FALSE,0,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "display",
       "widget-id": "farmer_reference_mobile_number",
       "widget-type": "display",
       "widget-label": "Primary phone number",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.mobile_number"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_email",
       "widget-type": "display",
       "widget-label": "Email",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.email"
      }
     ],
     "panel-id": "vp_cropsown_farmer_contact_section_01_1",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "display",
       "widget-id": "farmer_reference_address_line_1",
       "widget-type": "display",
       "widget-label": "Address line 1",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.address_line_1"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_address_line_2",
       "widget-type": "display",
       "widget-label": "Address line 2",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.address_line_2"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_postal_code",
       "widget-type": "display",
       "widget-label": "Postal code",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.postal_code"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_country_code",
       "widget-type": "display",
       "widget-label": "Country code",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.country_code"
      }
     ],
     "panel-id": "vp_cropsown_farmer_contact_section_01_2",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "display",
       "widget-id": "farmer_reference_latitude",
       "widget-type": "display",
       "widget-label": "Latitude",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.latitude"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_longitude",
       "widget-type": "display",
       "widget-label": "Longitude",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.longitude"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_altitude",
       "widget-type": "display",
       "widget-label": "Altitude",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.altitude"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_plus_code",
       "widget-type": "display",
       "widget-label": "Plus code",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.plus_code"
      }
     ],
     "panel-id": "vp_cropsown_farmer_contact_section_01_3",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "hp_cropsown_farmer_contact_section_01",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_farmer_contact_section_01",
 "section-title": "Farmer contact and address",
 "section-editable": false
}',FALSE,FALSE,FALSE,FALSE),
('fa120001-0000-4000-8000-000000000001','cropsown_farmer_personal_section_01','fa120001-0000-4000-8000-000000000001',FALSE,'cs_farmer_personal','Farmer personal details',FALSE,0,FALSE,0,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "display",
       "widget-id": "farmer_reference_language_spoken",
       "widget-type": "display",
       "widget-label": "Language",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.language_spoken"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_first_name_amh",
       "widget-type": "display",
       "widget-label": "First name (Amharic)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.first_name_amh"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_middle_name_amh",
       "widget-type": "display",
       "widget-label": "Father''s name (Amharic)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.middle_name_amh"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_last_name_amh",
       "widget-type": "display",
       "widget-label": "Grandfather''s name (Amharic)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.last_name_amh"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_first_name_other",
       "widget-type": "display",
       "widget-label": "First name (own language)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.first_name_other"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_middle_name_other",
       "widget-type": "display",
       "widget-label": "Father''s name (own language)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.middle_name_other"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_last_name_other",
       "widget-type": "display",
       "widget-label": "Grandfather''s name (own language)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.last_name_other"
      }
     ],
     "panel-id": "vp_cropsown_farmer_personal_section_01_1",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "display",
       "widget-id": "farmer_reference_birth_date_ec",
       "widget-type": "display",
       "widget-label": "Date of birth (Ethiopian calendar)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.birth_date_ec"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_estimated_age",
       "widget-type": "display",
       "widget-label": "Estimated age",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.estimated_age"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_marital_status",
       "widget-type": "display",
       "widget-label": "Marital status",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.marital_status"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_education_level",
       "widget-type": "display",
       "widget-label": "Education level",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.education_level"
      }
     ],
     "panel-id": "vp_cropsown_farmer_personal_section_01_2",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "boolean",
       "widget-id": "farmer_reference_has_national_id",
       "widget-type": "input",
       "widget-label": "Has a national ID",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.has_national_id",
       "widget-data-format": {"allowUnset": true, "booleanControlType": "radio", "booleanRepresentation": "yes-no"}
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_rid",
       "widget-type": "display",
       "widget-label": "Fayda registration ID (RID)",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.rid"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_odk_farmer_id",
       "widget-type": "display",
       "widget-label": "ODK Farmer ID",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.odk_farmer_id"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_pula_id",
       "widget-type": "display",
       "widget-label": "Pula ID",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.pula_id"
      }
     ],
     "panel-id": "vp_cropsown_farmer_personal_section_01_3",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "hp_cropsown_farmer_personal_section_01",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_farmer_personal_section_01",
 "section-title": "Farmer personal details",
 "section-editable": false
}',FALSE,FALSE,FALSE,FALSE),
('fa120001-0000-4000-8000-000000000001','cropsown_farmer_record_header','fa120001-0000-4000-8000-000000000001',FALSE,'cs_farmer_record_header','Record status',FALSE,0,FALSE,0,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "header-section",
       "widget-id": "registry-header",
       "widget-type": "group",
       "widget-data-path": {
        "name": "fa120001-0000-4000-8000-000000000001.record_name",
        "image": "fa120001-0000-4000-8000-000000000001.record_image_document_id",
        "status": "fa120001-0000-4000-8000-000000000001.record_status",
        "imageUrl": "fa120001-0000-4000-8000-000000000001.record_image_url",
        "createdAt": "fa120001-0000-4000-8000-000000000001.created_at",
        "createdBy": "fa120001-0000-4000-8000-000000000001.created_by",
        "functionalId": "fa120001-0000-4000-8000-000000000001.functional_record_id",
        "statusReason": "fa120001-0000-4000-8000-000000000001.record_status_reason",
        "lastApprovedAt": "fa120001-0000-4000-8000-000000000001.last_approved_at",
        "lastApprovedBy": "fa120001-0000-4000-8000-000000000001.last_approved_by"
       },
       "widget-data-format": {"nameColor": "#ED7C22", "statusColors": {"ACTIVE": "#16A34A", "ARCHIVED": "#6B7280", "INACTIVE": "#D97706"}},
       "widget-field-config": {
        "status": {
         "data-source": {
          "type": "static",
          "options": [
           {"label": "Active", "value": "ACTIVE"},
           {"label": "Inactive", "value": "INACTIVE"},
           {"label": "Archived", "value": "ARCHIVED"}
          ]
         }
        }
       }
      }
     ],
     "panel-id": "cropsown_farmer_record_header_inside_panel",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "cropsown_farmer_record_header_outside_panel",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_farmer_record_header",
 "section-title": "",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('fa120001-0000-4000-8000-000000000001','cropsown_farmer_socio_economic_section_01','fa120001-0000-4000-8000-000000000001',FALSE,'cs_farmer_socio_economic','Farmer socio-economic and health',FALSE,0,FALSE,0,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "boolean",
       "widget-id": "farmer_reference_disabled",
       "widget-type": "input",
       "widget-label": "Has a disability",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.disabled",
       "widget-data-format": {"allowUnset": true, "booleanControlType": "radio", "booleanRepresentation": "yes-no"}
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_disability_type",
       "widget-type": "display",
       "widget-label": "Disability type",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.disability_type"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_disability_severity",
       "widget-type": "display",
       "widget-label": "Disability severity",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.disability_severity"
      }
     ],
     "panel-id": "vp_cropsown_farmer_socio_economic_section_01_1",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "display",
       "widget-id": "farmer_reference_income_sources",
       "widget-type": "display",
       "widget-label": "Sources of income",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.income_sources"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_source_of_income",
       "widget-type": "display",
       "widget-label": "Source of income",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.source_of_income"
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_source_of_income_other",
       "widget-type": "display",
       "widget-label": "Other source of income",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.source_of_income_other"
      },
      {
       "widget": "boolean",
       "widget-id": "farmer_reference_is_psnp_user",
       "widget-type": "input",
       "widget-label": "PSNP beneficiary",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.is_psnp_user",
       "widget-data-format": {"allowUnset": true, "booleanControlType": "radio", "booleanRepresentation": "yes-no"}
      }
     ],
     "panel-id": "vp_cropsown_farmer_socio_economic_section_01_2",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "boolean",
       "widget-id": "farmer_reference_is_farmer",
       "widget-type": "input",
       "widget-label": "Is a farmer",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.is_farmer",
       "widget-data-format": {"allowUnset": true, "booleanControlType": "radio", "booleanRepresentation": "yes-no"}
      },
      {
       "widget": "display",
       "widget-id": "farmer_reference_farming_type",
       "widget-type": "display",
       "widget-label": "Farming type",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.farming_type"
      }
     ],
     "panel-id": "vp_cropsown_farmer_socio_economic_section_01_3",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "hp_cropsown_farmer_socio_economic_section_01",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_farmer_socio_economic_section_01",
 "section-title": "Farmer socio-economic and health",
 "section-editable": false
}',FALSE,FALSE,FALSE,FALSE),
('fa120001-0000-4000-8000-000000000001','cropsown_farmer_identity_section_01','fa120001-0000-4000-8000-000000000001',FALSE,'cs_farmer_identity','Farmer identity',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "farmer_id",
       "widget-type": "input",
       "widget-label": "Farmer ID",
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.farmer_id",
       "widget-data-validation": {"pattern": "^\\s*FR-[0-9]{10}\\s*$", "patternMessage": "validation_farmer_id"}
      },
      {
       "widget": "text",
       "widget-id": "fayda_fan_id",
       "widget-type": "input",
       "widget-label": "Fayda Alias Number (FAN)",
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.fayda_fan_id",
       "widget-data-validation": {"pattern": "^\\s*[0-9](?:\\s*[0-9]){15}\\s*$", "patternMessage": "validation_fayda_fan_id"}
      }
     ],
     "panel-id": "vp_cs_farmer_1",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "text",
       "widget-id": "first_name",
       "widget-type": "input",
       "widget-label": "First name",
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.first_name",
       "widget-data-validation": {
        "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
        "patternMessage": "validation_first_name"
       }
      },
      {
       "widget": "text",
       "widget-id": "middle_name",
       "widget-type": "input",
       "widget-label": "Middle name",
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.middle_name",
       "widget-data-validation": {
        "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
        "patternMessage": "validation_middle_name"
       }
      },
      {
       "widget": "text",
       "widget-id": "last_name",
       "widget-type": "input",
       "widget-label": "Last name",
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.last_name",
       "widget-data-validation": {
        "pattern": "^(?=.{1,100}$)(?=.*[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0370-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u048a-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0620-\\u064a\\u066e-\\u066f\\u0671-\\u06d3\\u06d5\\u06e5-\\u06e6\\u06ee-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710\\u0712-\\u072f\\u074d-\\u07a5\\u07b1\\u07ca-\\u07ea\\u07f4-\\u07f5\\u07fa\\u0800-\\u0815\\u081a\\u0824\\u0828\\u0840-\\u0858\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u08a0-\\u08c9\\u0904-\\u0939\\u093d\\u0950\\u0958-\\u0961\\u0971-\\u0980\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bd\\u09ce\\u09dc-\\u09dd\\u09df-\\u09e1\\u09f0-\\u09f1\\u09fc\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a59-\\u0a5c\\u0a5e\\u0a72-\\u0a74\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abd\\u0ad0\\u0ae0-\\u0ae1\\u0af9\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3d\\u0b5c-\\u0b5d\\u0b5f-\\u0b61\\u0b71\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bd0\\u0c05-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3d\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c61\\u0c80\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbd\\u0cdd-\\u0cde\\u0ce0-\\u0ce1\\u0cf1-\\u0cf2\\u0d04-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d3a\\u0d3d\\u0d4e\\u0d54-\\u0d56\\u0d5f-\\u0d61\\u0d7a-\\u0d7f\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0e01-\\u0e30\\u0e32-\\u0e33\\u0e40-\\u0e46\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0eb0\\u0eb2-\\u0eb3\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0edc-\\u0edf\\u0f00\\u0f40-\\u0f47\\u0f49-\\u0f6c\\u0f88-\\u0f8c\\u1000-\\u102a\\u103f\\u1050-\\u1055\\u105a-\\u105d\\u1061\\u1065-\\u1066\\u106e-\\u1070\\u1075-\\u1081\\u108e\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1711\\u171f-\\u1731\\u1740-\\u1751\\u1760-\\u176c\\u176e-\\u1770\\u1780-\\u17b3\\u17d7\\u17dc\\u1820-\\u1878\\u1880-\\u1884\\u1887-\\u18a8\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a16\\u1a20-\\u1a54\\u1aa7\\u1b05-\\u1b33\\u1b45-\\u1b4c\\u1b83-\\u1ba0\\u1bae-\\u1baf\\u1bba-\\u1be5\\u1c00-\\u1c23\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1ce9-\\u1cec\\u1cee-\\u1cf3\\u1cf5-\\u1cf6\\u1cfa\\u1d00-\\u1dbf\\u1e00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cee\\u2cf2-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d80-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2e2f\\u3005-\\u3006\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua66e\\ua67f-\\ua69d\\ua6a0-\\ua6e5\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua801\\ua803-\\ua805\\ua807-\\ua80a\\ua80c-\\ua822\\ua840-\\ua873\\ua882-\\ua8b3\\ua8f2-\\ua8f7\\ua8fb\\ua8fd-\\ua8fe\\ua90a-\\ua925\\ua930-\\ua946\\ua960-\\ua97c\\ua984-\\ua9b2\\ua9cf\\ua9e0-\\ua9e4\\ua9e6-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa28\\uaa40-\\uaa42\\uaa44-\\uaa4b\\uaa60-\\uaa76\\uaa7a\\uaa7e-\\uaaaf\\uaab1\\uaab5-\\uaab6\\uaab9-\\uaabd\\uaac0\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaea\\uaaf2-\\uaaf4\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabe2\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d\\ufb1f-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc])[\\u0041-\\u005a\\u0061-\\u007a\\u00aa\\u00b5\\u00ba\\u00c0-\\u00d6\\u00d8-\\u00f6\\u00f8-\\u02c1\\u02c6-\\u02d1\\u02e0-\\u02e4\\u02ec\\u02ee\\u0300-\\u0374\\u0376-\\u0377\\u037a-\\u037d\\u037f\\u0386\\u0388-\\u038a\\u038c\\u038e-\\u03a1\\u03a3-\\u03f5\\u03f7-\\u0481\\u0483-\\u052f\\u0531-\\u0556\\u0559\\u0560-\\u0588\\u0591-\\u05bd\\u05bf\\u05c1-\\u05c2\\u05c4-\\u05c5\\u05c7\\u05d0-\\u05ea\\u05ef-\\u05f2\\u0610-\\u061a\\u0620-\\u065f\\u066e-\\u06d3\\u06d5-\\u06dc\\u06df-\\u06e8\\u06ea-\\u06ef\\u06fa-\\u06fc\\u06ff\\u0710-\\u074a\\u074d-\\u07b1\\u07ca-\\u07f5\\u07fa\\u07fd\\u0800-\\u082d\\u0840-\\u085b\\u0860-\\u086a\\u0870-\\u0887\\u0889-\\u088e\\u0898-\\u08e1\\u08e3-\\u0963\\u0971-\\u0983\\u0985-\\u098c\\u098f-\\u0990\\u0993-\\u09a8\\u09aa-\\u09b0\\u09b2\\u09b6-\\u09b9\\u09bc-\\u09c4\\u09c7-\\u09c8\\u09cb-\\u09ce\\u09d7\\u09dc-\\u09dd\\u09df-\\u09e3\\u09f0-\\u09f1\\u09fc\\u09fe\\u0a01-\\u0a03\\u0a05-\\u0a0a\\u0a0f-\\u0a10\\u0a13-\\u0a28\\u0a2a-\\u0a30\\u0a32-\\u0a33\\u0a35-\\u0a36\\u0a38-\\u0a39\\u0a3c\\u0a3e-\\u0a42\\u0a47-\\u0a48\\u0a4b-\\u0a4d\\u0a51\\u0a59-\\u0a5c\\u0a5e\\u0a70-\\u0a75\\u0a81-\\u0a83\\u0a85-\\u0a8d\\u0a8f-\\u0a91\\u0a93-\\u0aa8\\u0aaa-\\u0ab0\\u0ab2-\\u0ab3\\u0ab5-\\u0ab9\\u0abc-\\u0ac5\\u0ac7-\\u0ac9\\u0acb-\\u0acd\\u0ad0\\u0ae0-\\u0ae3\\u0af9-\\u0aff\\u0b01-\\u0b03\\u0b05-\\u0b0c\\u0b0f-\\u0b10\\u0b13-\\u0b28\\u0b2a-\\u0b30\\u0b32-\\u0b33\\u0b35-\\u0b39\\u0b3c-\\u0b44\\u0b47-\\u0b48\\u0b4b-\\u0b4d\\u0b55-\\u0b57\\u0b5c-\\u0b5d\\u0b5f-\\u0b63\\u0b71\\u0b82-\\u0b83\\u0b85-\\u0b8a\\u0b8e-\\u0b90\\u0b92-\\u0b95\\u0b99-\\u0b9a\\u0b9c\\u0b9e-\\u0b9f\\u0ba3-\\u0ba4\\u0ba8-\\u0baa\\u0bae-\\u0bb9\\u0bbe-\\u0bc2\\u0bc6-\\u0bc8\\u0bca-\\u0bcd\\u0bd0\\u0bd7\\u0c00-\\u0c0c\\u0c0e-\\u0c10\\u0c12-\\u0c28\\u0c2a-\\u0c39\\u0c3c-\\u0c44\\u0c46-\\u0c48\\u0c4a-\\u0c4d\\u0c55-\\u0c56\\u0c58-\\u0c5a\\u0c5d\\u0c60-\\u0c63\\u0c80-\\u0c83\\u0c85-\\u0c8c\\u0c8e-\\u0c90\\u0c92-\\u0ca8\\u0caa-\\u0cb3\\u0cb5-\\u0cb9\\u0cbc-\\u0cc4\\u0cc6-\\u0cc8\\u0cca-\\u0ccd\\u0cd5-\\u0cd6\\u0cdd-\\u0cde\\u0ce0-\\u0ce3\\u0cf1-\\u0cf3\\u0d00-\\u0d0c\\u0d0e-\\u0d10\\u0d12-\\u0d44\\u0d46-\\u0d48\\u0d4a-\\u0d4e\\u0d54-\\u0d57\\u0d5f-\\u0d63\\u0d7a-\\u0d7f\\u0d81-\\u0d83\\u0d85-\\u0d96\\u0d9a-\\u0db1\\u0db3-\\u0dbb\\u0dbd\\u0dc0-\\u0dc6\\u0dca\\u0dcf-\\u0dd4\\u0dd6\\u0dd8-\\u0ddf\\u0df2-\\u0df3\\u0e01-\\u0e3a\\u0e40-\\u0e4e\\u0e81-\\u0e82\\u0e84\\u0e86-\\u0e8a\\u0e8c-\\u0ea3\\u0ea5\\u0ea7-\\u0ebd\\u0ec0-\\u0ec4\\u0ec6\\u0ec8-\\u0ece\\u0edc-\\u0edf\\u0f00\\u0f18-\\u0f19\\u0f35\\u0f37\\u0f39\\u0f3e-\\u0f47\\u0f49-\\u0f6c\\u0f71-\\u0f84\\u0f86-\\u0f97\\u0f99-\\u0fbc\\u0fc6\\u1000-\\u103f\\u1050-\\u108f\\u109a-\\u109d\\u10a0-\\u10c5\\u10c7\\u10cd\\u10d0-\\u10fa\\u10fc-\\u1248\\u124a-\\u124d\\u1250-\\u1256\\u1258\\u125a-\\u125d\\u1260-\\u1288\\u128a-\\u128d\\u1290-\\u12b0\\u12b2-\\u12b5\\u12b8-\\u12be\\u12c0\\u12c2-\\u12c5\\u12c8-\\u12d6\\u12d8-\\u1310\\u1312-\\u1315\\u1318-\\u135a\\u135d-\\u135f\\u1380-\\u138f\\u13a0-\\u13f5\\u13f8-\\u13fd\\u1401-\\u166c\\u166f-\\u167f\\u1681-\\u169a\\u16a0-\\u16ea\\u16f1-\\u16f8\\u1700-\\u1715\\u171f-\\u1734\\u1740-\\u1753\\u1760-\\u176c\\u176e-\\u1770\\u1772-\\u1773\\u1780-\\u17d3\\u17d7\\u17dc-\\u17dd\\u180b-\\u180d\\u180f\\u1820-\\u1878\\u1880-\\u18aa\\u18b0-\\u18f5\\u1900-\\u191e\\u1920-\\u192b\\u1930-\\u193b\\u1950-\\u196d\\u1970-\\u1974\\u1980-\\u19ab\\u19b0-\\u19c9\\u1a00-\\u1a1b\\u1a20-\\u1a5e\\u1a60-\\u1a7c\\u1a7f\\u1aa7\\u1ab0-\\u1ace\\u1b00-\\u1b4c\\u1b6b-\\u1b73\\u1b80-\\u1baf\\u1bba-\\u1bf3\\u1c00-\\u1c37\\u1c4d-\\u1c4f\\u1c5a-\\u1c7d\\u1c80-\\u1c88\\u1c90-\\u1cba\\u1cbd-\\u1cbf\\u1cd0-\\u1cd2\\u1cd4-\\u1cfa\\u1d00-\\u1f15\\u1f18-\\u1f1d\\u1f20-\\u1f45\\u1f48-\\u1f4d\\u1f50-\\u1f57\\u1f59\\u1f5b\\u1f5d\\u1f5f-\\u1f7d\\u1f80-\\u1fb4\\u1fb6-\\u1fbc\\u1fbe\\u1fc2-\\u1fc4\\u1fc6-\\u1fcc\\u1fd0-\\u1fd3\\u1fd6-\\u1fdb\\u1fe0-\\u1fec\\u1ff2-\\u1ff4\\u1ff6-\\u1ffc\\u2071\\u207f\\u2090-\\u209c\\u20d0-\\u20f0\\u2102\\u2107\\u210a-\\u2113\\u2115\\u2119-\\u211d\\u2124\\u2126\\u2128\\u212a-\\u212d\\u212f-\\u2139\\u213c-\\u213f\\u2145-\\u2149\\u214e\\u2183-\\u2184\\u2c00-\\u2ce4\\u2ceb-\\u2cf3\\u2d00-\\u2d25\\u2d27\\u2d2d\\u2d30-\\u2d67\\u2d6f\\u2d7f-\\u2d96\\u2da0-\\u2da6\\u2da8-\\u2dae\\u2db0-\\u2db6\\u2db8-\\u2dbe\\u2dc0-\\u2dc6\\u2dc8-\\u2dce\\u2dd0-\\u2dd6\\u2dd8-\\u2dde\\u2de0-\\u2dff\\u2e2f\\u3005-\\u3006\\u302a-\\u302f\\u3031-\\u3035\\u303b-\\u303c\\u3041-\\u3096\\u3099-\\u309a\\u309d-\\u309f\\u30a1-\\u30fa\\u30fc-\\u30ff\\u3105-\\u312f\\u3131-\\u318e\\u31a0-\\u31bf\\u31f0-\\u31ff\\u3400-\\u4dbf\\u4e00-\\ua48c\\ua4d0-\\ua4fd\\ua500-\\ua60c\\ua610-\\ua61f\\ua62a-\\ua62b\\ua640-\\ua672\\ua674-\\ua67d\\ua67f-\\ua6e5\\ua6f0-\\ua6f1\\ua717-\\ua71f\\ua722-\\ua788\\ua78b-\\ua7ca\\ua7d0-\\ua7d1\\ua7d3\\ua7d5-\\ua7d9\\ua7f2-\\ua827\\ua82c\\ua840-\\ua873\\ua880-\\ua8c5\\ua8e0-\\ua8f7\\ua8fb\\ua8fd-\\ua8ff\\ua90a-\\ua92d\\ua930-\\ua953\\ua960-\\ua97c\\ua980-\\ua9c0\\ua9cf\\ua9e0-\\ua9ef\\ua9fa-\\ua9fe\\uaa00-\\uaa36\\uaa40-\\uaa4d\\uaa60-\\uaa76\\uaa7a-\\uaac2\\uaadb-\\uaadd\\uaae0-\\uaaef\\uaaf2-\\uaaf6\\uab01-\\uab06\\uab09-\\uab0e\\uab11-\\uab16\\uab20-\\uab26\\uab28-\\uab2e\\uab30-\\uab5a\\uab5c-\\uab69\\uab70-\\uabea\\uabec-\\uabed\\uac00-\\ud7a3\\ud7b0-\\ud7c6\\ud7cb-\\ud7fb\\uf900-\\ufa6d\\ufa70-\\ufad9\\ufb00-\\ufb06\\ufb13-\\ufb17\\ufb1d-\\ufb28\\ufb2a-\\ufb36\\ufb38-\\ufb3c\\ufb3e\\ufb40-\\ufb41\\ufb43-\\ufb44\\ufb46-\\ufbb1\\ufbd3-\\ufd3d\\ufd50-\\ufd8f\\ufd92-\\ufdc7\\ufdf0-\\ufdfb\\ufe00-\\ufe0f\\ufe20-\\ufe2f\\ufe70-\\ufe74\\ufe76-\\ufefc\\uff21-\\uff3a\\uff41-\\uff5a\\uff66-\\uffbe\\uffc2-\\uffc7\\uffca-\\uffcf\\uffd2-\\uffd7\\uffda-\\uffdc ''\\u2019\\-]+$",
        "patternMessage": "validation_last_name"
       }
      }
     ],
     "panel-id": "vp_cs_farmer_2",
     "panel-orientation": "vertical"
    },
    {
     "widgets": [
      {
       "widget": "select",
       "widget-id": "gender",
       "widget-type": "input",
       "widget-label": "Gender",
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.gender",
       "widget-data-source": {
        "type": "static",
        "options": [
         {"label": "Male", "value": "Male"},
         {"label": "Female", "value": "Female"},
         {"label": "Other", "value": "OTHER"}
        ]
       }
      },
      {
       "widget": "date",
       "widget-id": "date_of_birth",
       "widget-type": "input",
       "widget-label": "Date of birth",
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.date_of_birth",
       "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker", "dateConstraint": "past-only"},
       "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_date_of_birth_min"}
      },
      {
       "widget": "text",
       "widget-id": "mobile_number",
       "widget-type": "input",
       "widget-label": "Mobile number",
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.mobile_number"
      },
      {
       "widget": "select",
       "widget-id": "marital_status",
       "widget-type": "input",
       "widget-label": "Marital status",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.marital_status",
       "widget-data-source": {
        "type": "static",
        "options": [
         {"label": "Single", "value": "SINGLE"},
         {"label": "Married", "value": "MARRIED"},
         {"label": "Widowed", "value": "WIDOWED"},
         {"label": "Divorced", "value": "DIVORCED"},
         {"label": "Separated", "value": "SEPARATED"},
         {"label": "Unknown", "value": "UNKNOWN"}
        ]
       }
      },
      {
       "widget": "date",
       "widget-id": "registration_date",
       "widget-type": "input",
       "widget-label": "Registration date",
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.registration_date",
       "widget-data-format": {"calendar": "gregory", "dateFormat": "DD/MM/YYYY", "inputMethod": "picker", "dateConstraint": "past-only"},
       "widget-data-options": {"minDate": "1900-01-01", "minDateMessage": "validation_registration_date_min"}
      },
      {
       "widget": "display",
       "widget-id": "farmer_name",
       "widget-type": "display",
       "widget-label": "Farmer name",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.farmer_name"
      }
     ],
     "panel-id": "vp_cs_farmer_3",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "hp_cs_farmer",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_farmer_identity_section_01",
 "section-title": "Farmer",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('fa120001-0000-4000-8000-000000000001','cropsown_farmer_intake_status_section','fa120001-0000-4000-8000-000000000001',FALSE,'cs_farmer_intake_status','Status of a Farmer added from the Farmer Registry',FALSE,0,FALSE,0,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "select",
       "widget-id": "record_status",
       "widget-type": "input",
       "widget-label": "Record status",
       "widget-readonly": true,
       "widget-required": false,
       "widget-data-path": "fa120001-0000-4000-8000-000000000001.record_status",
       "widget-data-source": {
        "type": "static",
        "options": [
         {"label": "Active", "value": "ACTIVE"},
         {"label": "Inactive", "value": "INACTIVE"}
        ]
       }
      }
     ],
     "panel-id": "vp_cs_farmer_intake_status",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "hp_cs_farmer_intake_status",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_farmer_intake_status_section",
 "section-title": "Record status",
 "section-editable": false
}',FALSE,FALSE,FALSE,FALSE),
('fa120001-0000-4000-8000-000000000001','cropsown_farmer_location_section_02','fa120001-0000-4000-8000-000000000001',FALSE,'cs_farmer_location','Farmer location',FALSE,0,FALSE,10,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "geo-hierarchy",
       "widget-id": "farmer_geo_hierarchy",
       "widget-type": "input",
       "widget-label": "Administrative hierarchy",
       "widget-readonly": false,
       "widget-required": false,
       "widget-data-path": {
        "value": "fa120001-0000-4000-8000-000000000001.geo_lowest_level_value_id",
        "hierarchy": "fa120001-0000-4000-8000-000000000001.geo_code_hierarchy_json"
       },
       "widget-geo-layout": {"columnSpan": 1},
       "widget-data-source": {
        "type": "api",
        "method": "POST",
        "service": "master-data",
        "levelsEndpoint": "get-all-g2p-geo-levels",
        "valuesEndpoint": "geo-level-values"
       }
      }
     ],
     "panel-id": "vp_cs_farmer_location_1",
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "hp_cs_farmer_location",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_farmer_location_section_02",
 "section-title": "Farmer location",
 "section-editable": true
}',FALSE,FALSE,FALSE,FALSE),
('fa120001-0000-4000-8000-000000000001','cropsown_farmer_crop_records_section_01','6b06a95a-9a6c-5a33-a33d-c1625716c59c',FALSE,'cs_farmer_crop_records','Crop records',FALSE,0,TRUE,0,'{
 "panels": [
  {
   "panels": [
    {
     "widgets": [
      {
       "widget": "dialog-table",
       "widget-id": "farmer_crop_records_table",
       "widget-type": "dialog-table",
       "widget-label": "Crop records",
       "widget-readonly": true,
       "widget-data-path": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.records",
       "widget-data-columns": [
        {
         "widget": "select",
         "column-key": "crop_year",
         "widget-type": "input",
         "widget-label": "Crop year",
         "widget-readonly": true,
         "widget-data-path": "crop_year",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 50, "attribute_id": "CROP_YEAR"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "select",
         "column-key": "production_season",
         "widget-type": "input",
         "widget-label": "Production season",
         "widget-readonly": true,
         "widget-data-path": "production_season",
         "widget-data-source": {
          "type": "api",
          "method": "POST",
          "params": {"page_size": 50, "attribute_id": "CROP_SEASON"},
          "service": "attributes",
          "endpoint": "values",
          "labelKey": "value_display",
          "valueKey": "value_code"
         }
        },
        {
         "widget": "parent-lookup",
         "column-key": "functional_record_id",
         "widget-type": "input",
         "widget-label": "Record number",
         "widget-readonly": true,
         "widget-data-path": "functional_record_id",
         "oan-record-register": "cropsown",
         "oan-record-rows": "6b06a95a-9a6c-5a33-a33d-c1625716c59c.records"
        },
        {
         "widget": "select",
         "column-key": "record_status",
         "widget-type": "input",
         "widget-label": "Record status",
         "widget-readonly": true,
         "widget-data-path": "record_status",
         "widget-data-source": {
          "type": "static",
          "options": [
           {"label": "Active", "value": "ACTIVE"},
           {"label": "Inactive", "value": "INACTIVE"},
           {"label": "Archived", "value": "ARCHIVED"}
          ]
         }
        }
       ],
       "widget-data-operations": {"add": false, "edit": false, "remove": false}
      }
     ],
     "panel-id": "vertical_panel_cs_farmer_crop_records",
     "panel-column-span": 3,
     "panel-orientation": "vertical"
    }
   ],
   "panel-id": "horizontal_panel_cs_farmer_crop_records",
   "panel-orientation": "horizontal"
  }
 ],
 "section-id": "cropsown_farmer_crop_records_section_01",
 "section-title": "Crop records",
 "section-editable": false
}',FALSE,FALSE,FALSE,FALSE)
ON CONFLICT ("section_id") DO UPDATE SET "register_id" = EXCLUDED."register_id", "section_register_id" = EXCLUDED."section_register_id", "is_core_section" = EXCLUDED."is_core_section", "section_mnemonic" = EXCLUDED."section_mnemonic", "section_description" = EXCLUDED."section_description", "documents_required" = EXCLUDED."documents_required", "no_of_verifications_required" = EXCLUDED."no_of_verifications_required", "is_list" = EXCLUDED."is_list", "section_weightage" = EXCLUDED."section_weightage", "section_ui_schema" = EXCLUDED."section_ui_schema", "cr_auto_approve_for_bene_portal" = EXCLUDED."cr_auto_approve_for_bene_portal", "cr_auto_approve_for_agent_portal" = EXCLUDED."cr_auto_approve_for_agent_portal", "cr_auto_approve_for_staff_portal" = EXCLUDED."cr_auto_approve_for_staff_portal", "cr_auto_approve_for_partner" = EXCLUDED."cr_auto_approve_for_partner";
