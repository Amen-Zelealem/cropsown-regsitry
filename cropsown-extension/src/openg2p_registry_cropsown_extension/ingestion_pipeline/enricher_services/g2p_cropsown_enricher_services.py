import logging
from typing import Dict

from openg2p_registry_core.interfaces import G2PPayloadEnricherInterface
from sqlalchemy.orm import Session

_logger = logging.getLogger('g2p-payload-enricher-service')


class G2PPassThroughEnricherService(G2PPayloadEnricherInterface):
    """Returns the payload unchanged; the data model's template does the mapping.

    OpenG2P requires every semantic pattern to name an enricher class."""

    def enrich(self, data: Dict, session: Session) -> Dict:
        _logger.info("Processing G2PPassThroughEnricherService")
        return data
