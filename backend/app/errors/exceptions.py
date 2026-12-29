class AppError(Exception):
    """Base for errors returned to clients as {"error": {"code", "message"}}."""

    status_code = 400
    code = "bad_request"
    message = "That request couldn't be completed."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or type(self).message
        super().__init__(self.message)


class EmailTakenError(AppError):
    status_code = 409
    code = "email_taken"
    message = "An account with that email already exists."


class InvalidCredentialsError(AppError):
    status_code = 401
    code = "invalid_credentials"
    message = "Wrong email or password."


class NotAuthenticatedError(AppError):
    status_code = 401
    code = "not_authenticated"
    message = "Please log in."


class TooManyAttemptsError(AppError):
    status_code = 429
    code = "too_many_attempts"
    message = "Too many failed logins. Try again in a few minutes."


class RateLimitedError(AppError):
    status_code = 429
    code = "rate_limited"
    message = "That's a lot at once. Wait a minute and try again."


class SignupsFullError(AppError):
    status_code = 429
    code = "signups_full"
    message = "Zeno has taken all the new accounts it can today. Please try again tomorrow."


class CsrfError(AppError):
    status_code = 403
    code = "csrf_failed"
    message = "The request was blocked. Reload the page and try again."


class AlreadyOnboardedError(AppError):
    status_code = 409
    code = "already_onboarded"
    message = "Onboarding is already complete."


class UndoBlockedError(AppError):
    status_code = 409
    code = "undo_blocked"
    message = "Can't undo; that item changed since."


class BadAudioError(AppError):
    status_code = 422
    code = "bad_audio"
    message = "That recording couldn't be used. Try a shorter one."


class WrongPasswordError(AppError):
    status_code = 403
    code = "wrong_password"
    message = "That password isn't right."


class BadRangeError(AppError):
    status_code = 422
    code = "bad_range"
    message = "The day has to end after it starts."


class WeatherUnavailableError(AppError):
    status_code = 502
    code = "weather_unavailable"
    message = "The weather service didn't answer."


class NothingToSayError(AppError):
    status_code = 404
    code = "not_found"
    message = "There's no reply to read out."


class PasswordRequiredError(AppError):
    status_code = 409
    code = "password_required"
    message = "Set a password first."


class GoogleUnavailableError(AppError):
    status_code = 503
    code = "google_unavailable"
    message = "Sign in with Google isn't available right now."


class GoogleFlowExpiredError(AppError):
    status_code = 410
    code = "google_expired"
    message = "That Google sign-in has expired. Start again."


class GoogleConfirmRequiredError(AppError):
    status_code = 403
    code = "google_confirm_required"
    message = "Confirm with Google first, then set your password within 5 minutes."


class GoogleCalendarError(AppError):
    status_code = 502
    code = "google_calendar_failed"
    message = "Google Calendar didn't answer. Try again in a while."


class NotConnectedError(AppError):
    status_code = 404
    code = "not_connected"
    message = "Google Calendar isn't connected."
