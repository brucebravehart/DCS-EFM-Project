"""Repository paths shared by every tool script.

Pure Python (no third-party imports), so it also works inside Blender. Scripts make it importable with

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
    from common import paths
"""
import os

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # <repo>/tools
ROOT = os.path.dirname(TOOLS)                                          # <repo>
MOD = os.path.join(ROOT, "SU57")                                       # the DCS mod folder (copied to Saved Games)

SHAPES_SRC = os.path.join(MOD, "Shapes", "Source")                  # exterior .obj / .blend / menu render layers
LIVERY = os.path.join(MOD, "Liveries", "Su-57", "default")          # exterior textures (.dds)
LIVERY_PREVIEW = os.path.join(MOD, "Liveries", "Su-57", "preview")  # .png previews of the livery textures
MOD_TEXTURES = os.path.join(MOD, "Textures")                        # gear, lights, glass dirt
COCKPIT_SRC = os.path.join(MOD, "Cockpit", "Shape", "Source")       # cockpit .blend
COCKPIT_TEX = os.path.join(MOD, "Cockpit", "Textures")              # cockpit textures
SKIN = os.path.join(MOD, "Skins", "1")                              # module tile + main-menu art
CAMPAIGN = os.path.join(MOD, "Missions", "Campaigns")               # campaign (.cmp + missions)
TRAINING = os.path.join(MOD, "Missions", "Training")                # Training menu lessons
QUICKSTART = os.path.join(MOD, "Missions", "QuickStart")            # Instant Action missions
WEAPONS = os.path.join(MOD, "Weapons")                              # generated weapon declarations
