import logging

from .domain_validation_utils import validation_error

_logger = logging.getLogger("g2p-register-domain-service")


class ClusterRecordMixin:
    """What the two cluster registers do alike."""

    def construct_search_text(self, payload: dict, extra: list[str] = None) -> str:
        _logger.info("Constructing search text for cluster")

        keys = [
            "functional_record_id",
            "cluster_name",
            "reference",
            "primary_commodity",
            "secondary_commodity",
            "fpc_type",
            "leader",
            "co_leader",
            "coordinator",
            "secretary",
            "agro_ecological_zone",
            "season",
            "cluster_area_hectare",
            "water_source",
            "water_source_method",
            "water_source_frequency",
            "latitude",
            "longitude",
            "region",
            "zone",
            "woreda",
            "kebele",
            "sub_kebele",
            "address_line_1",
            "address_line_2",
            "country_code",
            "da_name",
            "da_mobile_number",
            "supervisor_name",
            "supervisor_mobile_number",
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
        _logger.info("Constructing record name for cluster")

        keys = ["cluster_name", "season"]
        record_name = []
        if extra:
            record_name.extend(str(item).strip() for item in extra if str(item).strip())
        record_name.extend(
            str(payload.get(key) or "").strip()
            for key in keys
            if str(payload.get(key) or "").strip()
        )

        return " ".join(record_name).strip()

    def _validate_no_duplicate_cluster(self, records: list[dict]) -> None:
        seen: set[tuple[str, str, str]] = set()
        for record in records:
            cluster_name = str(
                record.get("cluster_name")
                or record.get("cluster_id")
                or record.get("primary_commodity")
                or record.get("commodity")
                or ""
            ).strip()
            season = str(record.get("season") or record.get("production_season") or "").strip()
            land_id = str(record.get("land_id") or "").strip()
            if not cluster_name and not land_id:
                continue
            key = (cluster_name, season, land_id)
            if key in seen:
                validation_error(
                    "Duplicate cluster entries for the same season and land are not allowed"
                )
            seen.add(key)

    _validate_no_duplicate_commodity_season = _validate_no_duplicate_cluster
