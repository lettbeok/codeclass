class ServiceError(Exception):
    """Действие запрещено правилами сайта. Текст ошибки можно показать пользователю."""


class AlreadySubmitted(ServiceError):
    pass


class NotReviewable(ServiceError):
    pass
