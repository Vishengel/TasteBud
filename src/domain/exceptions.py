class AccountNotConnectedError(Exception):
    def __init__(self, user_id: str):
        self.user_id = user_id
        super().__init__(f"No streaming account connected for user {user_id}. They need to connect via /login first")
