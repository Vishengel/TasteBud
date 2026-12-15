from pydantic import BaseModel


class AuthorizeUrlResponse(BaseModel):
    url: str  # Spotify's consent page, which sends the user back to /auth/spotify/callback


class ProfileResponse(BaseModel):
    user_id: str
    display_name: str
