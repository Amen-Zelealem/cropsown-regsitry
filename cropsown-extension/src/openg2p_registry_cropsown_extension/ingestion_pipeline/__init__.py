from .enricher_services import G2PDciCropSownCreateEnricherService, G2PPassThroughEnricherService

# The Celery worker loads this package on its first ingested message, after the application has started and
# before any change request is created; complete the pipeline's change request worker here.
from ..pipeline_change_request import install as _install_pipeline_change_request

_install_pipeline_change_request()
