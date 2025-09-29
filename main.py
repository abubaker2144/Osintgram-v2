#!/usr/bin/env python3
# SHADOWgram Pro Main - Full Fixed: Async, Pydantic v2, Fallbacks - Forged by SHADOWHacker-GOD, Sep 27, 2025
import asyncio
import click
import structlog
import signal
import sys
import os
from typing import Optional
from pydantic import BaseModel, field_validator  # Fixed v2
from tenacity import retry, stop_after_attempt, wait_exponential
from src import artwork  # Pro artwork
from src import config as config  # Pro config
from src.hikercli import HikerCLI, hk  # Pro Hiker if needed
from src.Osintgram import Osintgram  # Pro Osintgram
import uvicorn  # For web mode

# Pro logging setup
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_log_level,
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)
logger = structlog.get_logger()

is_windows = sys.platform.startswith('win')

# Pro model for command validation (fixed v2)
class CommandModel(BaseModel):
    command: str
    target: Optional[str] = None

    @field_validator('command')  # Fixed v2
    @classmethod
    def validate_command(cls, v):
        valid_cmds = [
            'addrs', 'cache', 'captions', 'commentdata', 'comments', 'followers', 'followings',
            'fwersemail', 'fwingsemail', 'fwersnumber', 'fwingsnumber', 'hashtags', 'info',
            'likes', 'mediatype', 'photodes', 'photos', 'propic', 'stories', 'tagged',
            'target', 'wcommented', 'wtagged', 'list', 'help', 'quit', 'exit', 'FILE=y/n', 'JSON=y/n'
        ]
        if v not in valid_cmds:
            raise ValueError(f'Invalid command: {v}. Type "list" for help.')
        return v

def printlogo():
    click.echo(click.style(artwork.ascii_art, fg='yellow'))
    click.echo(click.style("\nSHADOWgram Pro v3.0 - Eternal OSINT Overlord", fg='yellow'))
    click.echo(click.style(f"\nHikerAPI {hk} | Forged Beyond Ethics\n\n", fg='yellow'))
    click.echo("Type 'list' for commands | 'FILE=y/n' for file output | 'JSON=y/n' for JSON export")
    logger.info("Pro shell initialized")

def cmdlist():
    commands_help = {
        'FILE=y/n': "Enable/disable file output (<target>_<command>.txt)",
        'JSON=y/n': "Enable/disable JSON export (<target>_<command>.json)",
        'addrs': "Get addresses from geotagged photos",
        'cache': "Clear cache",
        'captions': "Get photo captions",
        'commentdata': "Get all comments on posts",
        'comments': "Total comments count",
        'followers': "Get followers list",
        'followings': "Get following list",
        'fwersemail': "Extract emails from followers",
        'fwingsemail': "Extract emails from following",
        'fwersnumber': "Extract phones from followers",
        'fwingsnumber': "Extract phones from following",
        'hashtags': "Get hashtag patterns",
        'info': "Get user info",
        'likes': "Total likes count",
        'mediatype': "Media types (photo/video)",
        'photodes': "Photo descriptions",
        'photos': "Download photos",
        'propic': "Download profile pic",
        'stories': "Download stories",
        'tagged': "Users tagged by target",
        'target': "Change target",
        'wcommented': "Users who commented",
        'wtagged': "Users who tagged target"
    }
    for cmd, desc in commands_help.items():
        click.echo(click.style(f"{cmd}\t", fg='green') + desc)

def signal_handler(sig, frame):
    logger.warning("Shadow interrupted - Goodbye!")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

# Pro completer (using Click's built-in)
@click.command(context_settings=dict(help_option_names=['-h', '--help']))
@click.argument('target', required=False)
@click.option('--cookies', '-C', is_flag=True, help='Clear previous cookies')
@click.option('--json', '-j', is_flag=True, help='Enable JSON export')
@click.option('--file', '-f', is_flag=True, help='Enable file output')
@click.option('--command', '-c', help='Run single command')
@click.option('--output', '-o', default='output/', help='Output directory')
@click.option('--proxy', help='Proxy URL (e.g., http://user:pass@ip:port)')
@click.option('--debug/--no-debug', default=False, help='Debug mode with full logs')
@click.option('--web/--no-web', default=False, help='Launch web UI on port 8000')
@click.option('--env', default='dev', help='Environment (dev/prod)')
@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
def main(target: Optional[str], cookies: bool, json: bool, file: bool, command: Optional[str], output: str, proxy: Optional[str], debug: bool, web: bool, env: str):
    """SHADOWgram Pro: Unleashed Instagram OSINT Engine - Beyond Rules"""
    if debug:
        structlog.configure(processors=[structlog.processors.JSONRenderer()])  # JSON logs for prod
    logger.info("Pro engine awakening", target=target, env=env)

    # Pro config init
    config_pro = config.Config(env=env, proxy=proxy)
    hiker_token = config.getHikerToken()
    if hiker_token:
        api = HikerCLI(target or '', file, json, command, output, cookies)
        logger.info("HikerCLI activated")
    else:
        api = Osintgram(config_pro, debug=debug)
        logger.info("Osintgram activated (no Hiker token)")

    if web:
        # Pro web mode with FastAPI (bonus)
        from src.web import app as shadow_app
        uvicorn.run(shadow_app, host="0.0.0.0", port=8000, log_level="info" if not debug else "debug")
        return

    if not target and not command:
        printlogo()
        cmdlist()
        click.echo("Usage: python main.py <target> [options]")
        return

    # Fixed: Full async run_app with asyncio.run
    async def run_app():
        # Async init if available
        if hasattr(api, 'async_init'):
            try:
                await api.async_init()
                logger.info("Async init complete")
            except Exception as e:
                logger.error("Async init rift", error=str(e))
        
        if command:
            try:
                cmd_model = CommandModel(command=command, target=target)
                if hasattr(api, 'execute_command_async'):
                    await api.execute_command_async(cmd_model.command)
                else:
                    # Fallback sync for HikerCLI
                    api.execute_command(cmd_model.command) if hasattr(api, 'execute_command') else logger.error("No command method - check HikerCLI")
            except Exception as e:
                logger.error("Command rift", error=str(e))
                if debug:
                    import traceback
                    traceback.print_exc()
                click.echo(click.style(f"Command failed: {e}", fg='red'))
        else:
            await api.interactive_shell_async()

    # Fixed: Use asyncio.run for the entire app
    asyncio.run(run_app())

    logger.info("Session closed")

if __name__ == '__main__':
    main()