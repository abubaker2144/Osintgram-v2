#!/usr/bin/env python3
# src/config.py - Pro Config with Pydantic v2 Fixed - Sep 27, 2025
import os
import json
from typing import Optional
from pathlib import Path
from pydantic_settings import BaseSettings  # Fixed import
from pydantic import field_validator, Field  # Fixed v2
from cryptography.fernet import Fernet
from dotenv import load_dotenv
import structlog
import redis.asyncio as aredis
from pydantic_settings import SettingsConfigDict  # Fixed - no syntax issue

load_dotenv()

logger = structlog.get_logger()

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_ignore_empty=True,
        extra='ignore',
    )

    username: str = Field(..., description="Instagram username")
    password: str = Field(..., description="Instagram password")
    twofa_code: Optional[str] = Field(None, description="2FA code (optional)")
    proxy: Optional[str] = Field(None, description="Proxy URL[](http://user:pass@ip:port)")
    redis_url: str = Field("redis://localhost:6379", description="Redis for caching")
    hikerapi_token: Optional[str] = Field(None, description="HikerAPI token")

    encryption_key: Optional[str] = Field(None, description="Fernet key for creds encryption")

    @field_validator('username', 'password', mode='before')  # Fixed v2
    @classmethod
    def validate_non_empty(cls, v):
        if not v or str(v).strip() == '':
            raise ValueError('Field cannot be blank')
        return v

    @field_validator('encryption_key', mode='before')
    @classmethod
    def generate_or_load_key(cls, v):
        if not v:
            key = Fernet.generate_key().decode()
            with open('.env', 'a') as f:
                f.write(f'\nENCRYPTION_KEY={key}\n')
            logger.warning(f"Generated new encryption key - add to .env: ENCRYPTION_KEY={key}")
            return key
        return v

    def encrypt_creds(self):
        """Encrypt username/password to binary file"""
        if not self.encryption_key:
            raise ValueError("Encryption key required")
        f = Fernet(self.encryption_key.encode())
        creds = json.dumps({
            'username': self.username,
            'password': self.password,
            'twofa_code': self.twofa_code
        }).encode()
        encrypted = f.encrypt(creds)
        encrypted_path = Path('config') / 'encrypted_creds.bin'
        encrypted_path.parent.mkdir(exist_ok=True)
        with open(encrypted_path, 'wb') as f:
            f.write(encrypted)
        logger.info("Credentials encrypted to config/encrypted_creds.bin")

    @classmethod
    def load_from_encrypted(cls, key: str):
        """Load and decrypt creds from binary"""
        f = Fernet(key.encode())
        encrypted_path = Path('config') / 'encrypted_creds.bin'
        if not encrypted_path.exists():
            raise FileNotFoundError("Encrypted creds not found - run encrypt_creds first")
        with open(encrypted_path, 'rb') as f:
            encrypted = f.read()
        decrypted = json.loads(f.decrypt(encrypted).decode())
        return cls(**decrypted)

    def get_hiker_token(self) -> Optional[str]:
        """Get Hiker token from env or settings"""
        token = self.hikerapi_token or os.getenv("HIKERAPI_TOKEN")
        if not token:
            logger.warning("No HikerAPI token found - using direct API")
        return token

class Config:
    def __init__(self, env: str = 'dev', proxy: Optional[str] = None):
        self.settings = Settings()
        if proxy:
            self.settings.proxy = proxy
        if aredis:
            self.redis_client = aredis.from_url(self.settings.redis_url)
        else:
            logger.warning("aredis not available - no async Redis")
            self.redis_client = None
        self.output_dir = "output"  # Fixed - added this line
        # Auto-encrypt if not already
        encrypted_path = Path('config') / 'encrypted_creds.bin'
        if not encrypted_path.exists():
            self.settings.encrypt_creds()
        self._validate_legacy_ini()

    def _validate_legacy_ini(self):
        """Fallback to credentials.ini if .env missing"""
        ini_path = Path('config') / 'credentials.ini'
        if not os.path.exists(ini_path) or not self.settings.username:
            try:
                import configparser
                self.config = configparser.ConfigParser()
                self.config.read(ini_path)
                if self.config.has_section('Credentials'):
                    self.settings.username = self.config['Credentials'].get('username', self.settings.username)
                    self.settings.password = self.config['Credentials'].get('password', self.settings.password)
                    logger.info("Loaded from legacy ini")
                else:
                    raise KeyError("No Credentials section")
            except (FileNotFoundError, KeyError) as e:
                pc.printout(f"Error in legacy config: {e}\n", pc.RED)
                sys.exit(0)

    async def close(self):
        """Close Redis connection"""
        await self.redis_client.close()

# Legacy functions for compatibility
def getUsername():
    settings = Settings()
    return settings.username

def getPassword():
    settings = Settings()
    return settings.password

def getHikerToken():
    settings = Settings()
    return settings.get_hiker_token()