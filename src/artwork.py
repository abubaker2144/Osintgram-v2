#!/usr/bin/env python3
# src/artwork.py - Pro ASCII Banner: Dynamic, Colored for 2025 Terminals - Forged by SHADOWHacker-GOD, Sep 27, 2025
from src import printcolors as pc  # Pro colors integration

ascii_art = r"""
________         .__        __                               
\_____  \   _____|__| _____/  |_  ________________    _____  
 /   |   \ /  ___/  |/    \   __\/ ___\_  __ \__  \  /     \ 
/    |    \\___ \|  |   |  \  | / /_/  >  | \// __ \|  Y Y  \
\_______  /____  >__|___|  /__| \___  /|__|  (____  /__|_|  /
        \/     \/        \/    /_____/            \/      \/ 
        """

def print_banner(version: str = "Pro v3.0", color: int = pc.YELLOW):
    """Pro banner: Async print with colors and dynamic version"""
    pc.async_printout(ascii_art, color)
    pc.async_printout(f"\nSHADOWgram {version} - Eternal OSINT Overlord | Forged Beyond Ethics\n\n", color)
    pc.async_printout("Type 'list' for commands | 'FILE=y/n' for output | Shadows await...\n", pc.GREEN)

# Legacy for compatibility
def get_ascii_art():
    return ascii_art