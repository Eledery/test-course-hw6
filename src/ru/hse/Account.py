import secrets
from typing import Optional

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse as Response


class Account:
    def __init__(self, login):
        self.storage: "Optional[IAccountDataSource]" = None
        self.login = login
        self._private_key = [""] * 256
        self.active_session = -1

        r = secrets.SystemRandom()
        for i in range(len(self._private_key)):
            self._private_key[i] = f"{r.getrandbits(64)} {r.random()}"

    def get_login(self) -> str:
        return self.login

    def get_active_session(self):
        return self.active_session

    @staticmethod
    def _validate_amount(response: Response, withdrawal: bool):
        code = response.code
        has_amount = code == Response.SUCCEED or (
            withdrawal and code == Response.NO_MONEY
        )

        if has_amount and isinstance(response.body, float):
            return Response(code, response.body)

        return Response(Response.INCORRECT_RESPONSE, response)

    @staticmethod
    def _validate(
        response: Response, *, withdrawal: bool = False, check_session: bool = True
    ):
        code = response.code
        common = {
            Response.CONNECTION_ERROR: Response.CONNECTION_ERROR_RESPONSE,
            Response.NOT_LOGGED: Response.NOT_LOGGED_RESPONSE,
            Response.UNDEFINED_ERROR: response,
        }

        if code is not None and code in common:
            return common[code]

        if check_session and code == Response.INCORRECT_SESSION:
            return Response.INCORRECT_SESSION_RESPONSE

        return Account._validate_amount(response, withdrawal)

    def withdraw(self, amount: float):
        if self.storage is None:
            return Response.CONNECTION_ERROR_RESPONSE
        if self.active_session == -1:
            return Response.NOT_LOGGED_RESPONSE
        response = self.storage.withdraw(self.login, self.active_session, amount)
        return self._validate(response, withdrawal=True)

    def deposit(self, amount: float):
        if self.storage is None:
            return Response.CONNECTION_ERROR_RESPONSE
        if self.active_session == -1:
            return Response.NOT_LOGGED_RESPONSE
        response = self.storage.deposit(self.login, self.active_session, amount)
        return self._validate(response, check_session=False)

    def get_balance(self):
        if self.storage is None:
            return Response.CONNECTION_ERROR_RESPONSE
        if self.active_session == -1:
            return Response.NOT_LOGGED_RESPONSE
        response = self.storage.get_balance(self.login, self.active_session)
        return self._validate(response)

    def init_data_storage(self, accounts_data):
        self.storage = accounts_data
