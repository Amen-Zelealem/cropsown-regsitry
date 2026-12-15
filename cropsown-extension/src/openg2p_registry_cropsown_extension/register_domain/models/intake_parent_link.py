from sqlalchemy import select


class IntakeParentLinkMixin:
    """Links a child intake row to the crop sown row of the same submission.

    List it before G2PIntakeForm, so it takes the place of the platform method.
    """

    async def get_link_internal_record_id(self, session):
        from .crop_sown import G2PIntakeFormCropSown
        result = await session.execute(
            select(G2PIntakeFormCropSown).where(
                G2PIntakeFormCropSown.submission_id == self.submission_id
            )
        )
        parent = result.scalars().first()
        if parent:
            self.link_internal_record_id = parent.internal_record_id
