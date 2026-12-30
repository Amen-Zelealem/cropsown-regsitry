"""Loaded by the Celery worker's CELERY_IMPORTS.

ODK and the other ingested channels save intakes in the worker. Its intake service must
be the same as the API's (app.py), so their sections get the cross-section checks of the
web form: the Land ID of "Is planning record created?" in an earlier section, areas
within the land's total, dates after the earlier section's. Without it those checks find
no submission and pass everything.
"""
from .register_domain.services.attribute_messages import install_attribute_messages
from .register_domain.services.crop_intake_service import install

install()
install_attribute_messages()
# A change request raised by ingestion needs this in every worker process, including one that
# has not transformed a message yet.
from .pipeline_change_request import install as install_pipeline_change_request

install_pipeline_change_request()
from .personal_data_masking import install_exports

install_exports()
