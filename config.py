from pydantic_settings import BaseSettings, SettingsConfigDict


class Credentials(BaseSettings):
    chat_gpt_token: str
    telegram_token: str

    model_config = SettingsConfigDict(env_file=".env")


credentials = Credentials()