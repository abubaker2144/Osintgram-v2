#!/usr/bin/env python3
# src/printcolors.py - Pro Colors: Async ANSI with Structlog Integration - Forged by SHADOWHacker-GOD, Sep 27, 2025
import sys
import structlog
from typing import Optional

# Color codes (ANSI)
BLACK, RED, GREEN, YELLOW, BLUE, MAGENTA, CYAN, WHITE = range(8)

logger = structlog.get_logger()

def has_colours(stream: sys.stdout) -> bool:
    """Detect terminal colors support (enhanced for 2025 terminals)"""
    if not (hasattr(stream, "isatty") and stream.isatty()):
        return False
    try:
        import curses
        curses.setupterm()
        return curses.tigetnum("colors") > 2
    except:
        return False

has_colours = has_colours(sys.stdout)

class Colors:
    def __init__(self):
        self.has_colours = has_colours

    def _color_seq(self, text: str, colour: int) -> str:
        """Generate ANSI sequence"""
        if self.has_colours:
            return f"\x1b[1;{30 + colour}m{text}\x1b[0m"
        return text

    async def async_printout(self, text: str, colour: int = WHITE):
        """Async color print with structlog logging"""
        colored_text = self._color_seq(text, colour)
        print(colored_text, flush=True)  # Sync print for terminal
        await logger.ainfo(colored_text, colour=colour)  # Async log for JSON

    def printout(self, text: str, colour: int = WHITE):
        """Legacy sync version for compatibility"""
        colored_text = self._color_seq(text, colour)
        sys.stdout.write(colored_text)
        sys.stdout.flush()
        logger.info(colored_text, colour=colour)  # Sync log fallback

# Global instance
pc = Colors()