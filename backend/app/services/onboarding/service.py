from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.countries import COUNTRIES
from app.custom_types.onboarding import OnboardingRequest
from app.errors.exceptions import AlreadyOnboardedError
from app.orm import auth_queries as queries
from app.orm.models import Book, User, UserSettings, utcnow
from app.services.telemetry import service as telemetry


async def complete(db: AsyncSession, user: User, data: OnboardingRequest) -> UserSettings:
    if user.onboarded:
        raise AlreadyOnboardedError
    settings = await queries.get_settings_row(db, user.id)

    user.display_name = data.display_name
    user.timezone = data.timezone
    if data.country:  # nothing with a currency has been entered yet
        region = COUNTRIES[data.country]
        user.country = data.country
        user.currency, user.locale = region.currency, region.locale
    user.telemetry_consent = data.telemetry_consent
    user.onboarded_at = utcnow()
    settings.close_day_time = data.close_day_time
    settings.quiet_start = data.quiet_start
    settings.quiet_end = data.quiet_end
    settings.wake_word_enabled = data.wake_word_enabled
    settings.targets_json = {
        "water_glasses": data.water_glasses,
        "steps": data.steps,
        "daily_budget_minor": data.daily_budget_minor,
    }
    if data.book:
        db.add(Book(user_id=user.id, **data.book.model_dump()))
    if not data.telemetry_consent:
        await telemetry.forget(db, user.id)
    await db.commit()
    await telemetry.emit(db, user, "onboarding_completed", {"wake_enabled": data.wake_word_enabled})
    return settings
