from common.config import BaseConfig


class GeolocationConfig(BaseConfig):
    geonames_username: str


CONFIG = GeolocationConfig()
