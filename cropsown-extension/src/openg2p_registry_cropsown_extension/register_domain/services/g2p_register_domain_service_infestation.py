import logging

from openg2p_registry_core.services import G2PRegisterDomainService

from .domain_validation_utils import validation_error

_logger = logging.getLogger("g2p-register-domain-service")


class G2PRegisterDomainServiceInfestation(G2PRegisterDomainService):
    async def pre_approve(self, change_request, session) -> None:
        rec_id = change_request.internal_record_id
        from openg2p_registry_core.services.g2p_register_change_request_service import G2PRegisterChangeRequestService
        cr_service = G2PRegisterChangeRequestService.get_component() or G2PRegisterChangeRequestService()
        payload_obj = await cr_service._get_change_request_payload(change_request.change_request_id, session)
        if payload_obj and payload_obj.change_payload:
            i_records = []
            for item in payload_obj.change_payload:
                if isinstance(item, dict):
                    rec = dict(item)
                    if rec_id and not rec.get("link_internal_record_id"):
                        rec["link_internal_record_id"] = rec_id
                    i_records.append(rec)
            if i_records:
                await self.validate_domain_attributes(i_records, session=session)

    async def validate_domain_attributes(self, records: list[dict], session=None, **kwargs):
        from .field_rules import validate_record_fields
        await validate_record_fields(records, table=True)
        from .domain_validation_utils import is_record_deleted
        active_records = [r for r in records if not is_record_deleted(r)]
        for record in active_records:
            inf_type = record.get("infestation_type")
            if isinstance(inf_type, list):
                record["infestation_type"] = inf_type[0] if inf_type else None
            elif isinstance(inf_type, str) and (inf_type.startswith("[") or inf_type.startswith('["')):
                import json
                try:
                    parsed = json.loads(inf_type)
                    if isinstance(parsed, list):
                        record["infestation_type"] = parsed[0] if parsed else None
                except Exception:
                    record["infestation_type"] = inf_type.replace("[", "").replace("]", "").replace('"', "").replace("'", "").strip()

            from .domain_validation_utils import validate_alphabetical_name, validate_mobile_number
            validate_alphabetical_name(record.get("farmer_name"), "Farmer name")
            self._validate_estimated_damage(record)

    def _validate_estimated_damage(self, record: dict) -> None:
        """Validate Estimated Crop Damage and store it as the number the column holds.

        The column is Numeric(5, 2), so "50%" is stored as 50 (and a blank as no value);
        writing the text itself failed the save with SYS-ERR-001."""
        raw_val = record.get("estimated_damage_pct")
        if raw_val is None or str(raw_val).strip() == "":
            record["estimated_damage_pct"] = None
            return

        val_str = str(raw_val).strip()

        # Reject any alphabetic characters
        if any(c.isalpha() for c in val_str):
            validation_error("Estimated crop damage cannot contain letters. Enter a percentage with the % sign (for example 50%) or a number of hectares (for example 10.5)")

        if "%" in val_str:
            num_part = val_str.replace("%", "").strip()
            try:
                num = float(num_part)
                if not (0 <= num <= 100):
                    validation_error("Estimated crop damage as a percentage must be between 0% and 100%")
            except ValueError:
                validation_error("Estimated crop damage: enter a percentage such as 50%")
        else:
            try:
                num = float(val_str)
                if num < 0:
                    validation_error("Estimated crop damage must not be negative")
                if num > 999.99:
                    validation_error("Estimated crop damage must be 999.99 or less")
            except ValueError:
                validation_error("Estimated crop damage must be a number, such as 10.5 hectares, or a percentage such as 50%")
        record["estimated_damage_pct"] = num

    def construct_search_text(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing search text for infestation")

        keys = [
            "functional_record_id",
            "land_id",
            "commodity",
            "growth_stage",
            "infestation_type",
            "pest_name",
            "weed_name",
            "disease_name",
            "chemical_used",
            "severity_level",
            "observation_date",
        ]
        search_text = []
        if extra:
            search_text.extend(str(item).strip() for item in extra if str(item).strip())
        search_text.extend(
            str(payload.get(key) or "").strip()
            for key in keys
            if str(payload.get(key) or "").strip()
        )

        return " ".join(search_text).strip()

    def construct_record_name(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing record name for infestation")

        keys = ["infestation_type", "severity_level", "observation_date"]
        record_name = []
        if extra:
            record_name.extend(str(item).strip() for item in extra if str(item).strip())
        record_name.extend(
            str(payload.get(key) or "").strip()
            for key in keys
            if str(payload.get(key) or "").strip()
        )

        return " ".join(record_name).strip()
