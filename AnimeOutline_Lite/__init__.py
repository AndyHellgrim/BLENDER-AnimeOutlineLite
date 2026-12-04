# Copyright (C) 2026 Andy Lobjois (Andy Hellgrim)
# https://x.com/andyhellgrim
# Created by Andy Hellgrim

# This file is part of Anime Outline.
# Anime Outline is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License
# as published by the Free Software Foundation; either version 3 of the License, or (at your option) any later version.

# This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

# You should have received a copy of the GNU General Public License along with this program; if not, see https://www.gnu.org/licenses.

bl_info = {
    "name"  :  "Anime Outline (Lite)",
	"author" : "Andy Hellgrim",
	"description" : "Real-Time Outline Rendering made effortless !",
	"version" : (2, 0, 1),
	"blender" : (3, 6, 23),
	"location" : "View3D > Anime Outline",
	"category" : "Mesh",
}

LITE = True

import bpy, importlib, addon_utils
from .ops import add, apply, misc, langs, ui
if not LITE: from .ops import edit, export, mods


# RELOADS
if "bpy" in locals():
	for mod in [add, apply, misc, langs, ui]:
		importlib.reload(mod)

	if not LITE:
		for mod in [edit, export, mods]:
			importlib.reload(mod)


class AnimeOutlineScene(bpy.types.PropertyGroup): # Plugged on Scene
	bl_idname = "ANIMEOUTLINE_PG_scene"
	# version: bpy.props.VectorProperty(name="Version", size=3)
	lite_lock: bpy.props.BoolProperty(name="Lite Mode Locked", default=False)
	show_all: bpy.props.BoolProperty(name="Show All", default=True)
	lock_all: bpy.props.BoolProperty(name="Lock All", default=False)
	show_reference: bpy.props.BoolProperty(name="Show Reference", default=False)
	export_wrapper: bpy.props.StringProperty(name="Automatic Export (Wrapper)")
	export_wrapper_backup: bpy.props.StringProperty(name="Automatic Export (Wrapper) [Backup]")
	export_wrapper_success: bpy.props.BoolProperty(name="Automatic Export (Wrapper) [Success]", default = False)
	default_thickness_mode: bpy.props.EnumProperty(name="Default Thickness Mode", description="Mode", items=[('LENGTH', "Length", ""), ('PERCENT', "Percentage", "")], default='LENGTH')
	default_thickness_percent: bpy.props.FloatProperty(name="Default Thickness Value in Percentage", default=2, subtype="PERCENTAGE", min=0, max=100)
	default_thickness_length: bpy.props.FloatProperty(name="Default Thickness Value in Length", default=0.005, subtype="DISTANCE")
	total_outlines: bpy.props.FloatProperty(default=0)
	total_applied: bpy.props.FloatProperty(default=0)

	# UI Values
	thickness_attribute: bpy.props.StringProperty(name="Thickness Attribute", default="AnimeOutlineThickness")
	thickness_value: bpy.props.FloatProperty(name="Thickness Value", default=0.333, soft_min=0.0, soft_max=1.0)
	delete_attribute: bpy.props.StringProperty(name="Delete Attribute", default="AnimeOutlineDelete")
	color_attribute: bpy.props.StringProperty(name="Color Attribute", default="AnimeOutlineColor")
	color_value: bpy.props.FloatVectorProperty(name="Color Value", subtype="COLOR", size=4, default=(0.6, 0.03, 0.03, 1.0), min=0.0, max=1.0)
	color_shelf_1: bpy.props.FloatVectorProperty(name="Color Shelf 1", subtype="COLOR", size=4, default=(1.0, 1.0, 1.0, 1.0), min=0.0, max=1.0)
	color_shelf_2: bpy.props.FloatVectorProperty(name="Color Shelf 2", subtype="COLOR", size=4, default=(1.0, 1.0, 1.0, 1.0), min=0.0, max=1.0)
	color_shelf_3: bpy.props.FloatVectorProperty(name="Color Shelf 3", subtype="COLOR", size=4, default=(1.0, 1.0, 1.0, 1.0), min=0.0, max=1.0)
	color_shelf_4: bpy.props.FloatVectorProperty(name="Color Shelf 4", subtype="COLOR", size=4, default=(1.0, 1.0, 1.0, 1.0), min=0.0, max=1.0)
	color_shelf_5: bpy.props.FloatVectorProperty(name="Color Shelf 5", subtype="COLOR", size=4, default=(0.0, 0.0, 0.0, 1.0), min=0.0, max=1.0)
	color_shelf_6: bpy.props.FloatVectorProperty(name="Color Shelf 6", subtype="COLOR", size=4, default=(0.0, 0.0, 0.0, 1.0), min=0.0, max=1.0)
	color_shelf_7: bpy.props.FloatVectorProperty(name="Color Shelf 7", subtype="COLOR", size=4, default=(0.0, 0.0, 0.0, 1.0), min=0.0, max=1.0)
	color_shelf_8: bpy.props.FloatVectorProperty(name="Color Shelf 8", subtype="COLOR", size=4, default=(0.0, 0.0, 0.0, 1.0), min=0.0, max=1.0)
	color_missing: bpy.props.FloatVectorProperty(name="Color Missing", subtype="COLOR", size=4, default=(1.0, 0.0, 1.0, 1.0), min=0.0, max=1.0)

class AnimeOutlineMesh(bpy.types.PropertyGroup): # Plugged on All Meshes
	bl_idname = "ANIMEOUTLINE_PG_mesh"
	state: bpy.props.StringProperty(name="State", default="NONE") # NONE, BASE, OUTLINE
	show: bpy.props.BoolProperty(name="Show", default=True)


# REGISTER --------------------------------------------------------------------------------------------------
def message(msg):
    bpy.context.window_manager.popup_menu(
        lambda self, ctx: self.layout.label(text=msg, icon="ERROR"),
        title="Anime Outline Conflict",
    )

def register():
	# Check for potential addon conflict
	try:
		if LITE and "bl_ext.user_default.anime_outline" in bpy.context.preferences.addons:
			raise RuntimeError("You already have Anime Outline. Please, remove Anime Outline (Lite)")
		if not LITE and "bl_ext.user_default.anime_outline_lite" in bpy.context.preferences.addons:
			raise RuntimeError("Please, remove Anime Outline (Lite) before installing Anime Outline")
	except RuntimeError as e:
		msg = str(e)
		print(msg)
		bpy.app.timers.register(lambda: (message(msg), None)[1], first_interval=0.1)
		return

	# Classes
	bpy.utils.register_class(AnimeOutlineScene)
	bpy.utils.register_class(AnimeOutlineMesh)

	# Modules
	ui.register_icons()
	apply.register()
	misc.register()
	add.register()
	ui.register()
	if not LITE:
		edit.register()
		export.register()
		mods.register()

	# Properties
	bpy.types.Scene.animeoutline = bpy.props.PointerProperty(name="Anime Outline", type=AnimeOutlineScene)
	bpy.types.Mesh.animeoutline = bpy.props.PointerProperty(name="Anime Outline", type=AnimeOutlineMesh)

	# Translation
	bpy.app.translations.register(__package__, langs.langs)
	
def unregister():
	# Classes
	bpy.utils.unregister_class(AnimeOutlineMesh)
	bpy.utils.unregister_class(AnimeOutlineScene)
	
	# Modules
	ui.unregister()
	add.unregister()
	misc.unregister()
	apply.unregister()
	ui.unregister_icons()
	if not LITE:
		mods.unregister()
		export.unregister()
		edit.unregister()

	# Properties
	del bpy.types.Scene.animeoutline
	del bpy.types.Mesh.animeoutline

	# Translation
	bpy.app.translations.unregister(__package__)

if __name__ == "__main__":
	register()
