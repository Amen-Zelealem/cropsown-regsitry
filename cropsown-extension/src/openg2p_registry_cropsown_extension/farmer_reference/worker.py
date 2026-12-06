"""Loaded by native run_celery.py CELERY_IMPORTS in worker and beat processes."""
import asyncio
from celery import current_app, shared_task
from openg2p_fastapi_common.config import Settings
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from .runtime import install
from .workflow import dispatch_pending

install()
# ODK and the other ingested channels save intakes in the worker. Its intake service must be
# the same as the API's (app.py), so their sections get the cross-section checks of the web
# form: the Land ID of "Is planning record created?" in an earlier section, areas within the
# land's total, dates after the earlier section's. Without it those checks find no
# submission and pass everything.
from ..register_domain.services.crop_intake_service import install as install_crop_intake  # noqa: E402

install_crop_intake()

# The native beat process also runs its producer tasks on the default queue.
# Reference delivery uses the worker's async engine and must go to the native
# worker queue, whose process owns REGISTRY_CELERY_WORKERS_* configuration.
_worker_queue = getattr(Settings.get_config(strict=False), "worker_queue", "registry_worker_queue")


# Messages queued before the rename still carry the old task name; the same
# function answers to it for one release.
LEGACY_TASK_NAME = "coss.farmer_reference.deliver_workflows"
TASK_NAME = "farmer_reference_awe_outbox_worker"


@shared_task(name=TASK_NAME, queue=_worker_queue)
def deliver_workflows():
    async def run():
        from openg2p_registry_celery_worker.engine import Engine
        # The native worker owns a different engine from fastapi-common. Keep
        # this extension task's short-lived loop from reusing either loop's pool.
        engine = create_async_engine(Engine.construct_async_db_datasource(), poolclass=NullPool)
        try:
            sessions = async_sessionmaker(engine, expire_on_commit=False)
            async with sessions.begin() as session:
                return await dispatch_pending(session)
        finally:
            await engine.dispose()
    return asyncio.run(run())


@shared_task(name=LEGACY_TASK_NAME, queue=_worker_queue)
def deliver_workflows_under_legacy_name():
    return deliver_workflows()


current_app.conf.beat_schedule = {
    **(current_app.conf.beat_schedule or {}),
    "farmer-reference-awe-outbox-beat-producer": {
        "task": TASK_NAME, "schedule": 30.0,
        "options": {"queue": _worker_queue},
    },
}
