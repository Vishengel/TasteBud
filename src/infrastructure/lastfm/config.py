from pydantic import SecretStr

from common.config import BaseConfig


class LastFMConfig(BaseConfig):
    lastfm_api_key: str
    lastfm_shared_secret: SecretStr
    lastfm_username: str
    lastfm_password: SecretStr


CONFIG = LastFMConfig()
