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
	"version" : (2, 0, 0),
	"blender" : (3, 6, 23),
	"location" : "View3D > Anime Outline",
	"category" : "Mesh",
}

import bpy, importlib
from . import mode
from .ops import add, apply, misc, langs, mods, ui
if mode.lite == False: from .ops import export, edit
from bpy.app.handlers import persistent

@persistent
def CheckDepsgraph(scene, depsgraph):
	if not depsgraph.id_type_updated('OBJECT'): return # Only process when selection changes
	# if not bpy.context.selected_objects: return # At least 1 object is selected

	# Enable Backface Culling
	for area in bpy.context.screen.areas:
		if area.type == 'VIEW_3D':
			area.spaces[0].shading.show_backface_culling = True

	# Delete Orphan Outlines
	for obj in bpy.data.objects:
		if obj.type == 'MESH':
			if obj.data.animeoutline.state == 'OUTLINE':
				if obj.parent:
					# Since obj.parent isn't "None" after parent deletion (Base modifier "save" it)
					# I have to check if the parent is inside the scene instead
					if obj.parent.name not in bpy.context.scene.objects:
						bpy.data.objects.remove(obj)

	# Check Total
	if scene.animeoutline:
		scene.animeoutline.total_outlines = 0
		scene.animeoutline.total_applied = 0
		for obj in scene.objects:
			if obj.type == 'MESH':
				if obj.data.animeoutline.state == 'APPLIED':
					scene.animeoutline.total_applied += 1
				if obj.data.animeoutline.state == 'OUTLINE':
					scene.animeoutline.total_outlines += 1

	# Check Names (especially for duplicates)
	for obj in bpy.data.objects:
		for child in obj.children:
			if child.data.animeoutline.state == "OUTLINE":
				if obj.name not in child.name:
					split_bracket = child.name.split("]")
					split_hyphen = split_bracket[1].split(" - ")
					child.name = f"{split_bracket[0]}] {obj.name} - {split_hyphen[1]}"

	# Select childs if parent is a base for outlines
	# if bpy.context.active_object.type == "MESH" and not bpy.context.active_object.animeoutline:
	# 	if bpy.context.active_object.data.animeoutline.state == 'REF':
	# 		for child in bpy.context.active_object.children:
	# 			if child.data.animeoutline.state == 'OUTLINE':
	# 				child.select_set(True)


class AnimeOutlineParent(bpy.types.PropertyGroup): # Class used for listing all parents with outlines (Track Deletion)
	bl_idname = "ANIMEOUTLINE_PG_parent"
	parent: bpy.props.PointerProperty(name="Parent", type=bpy.types.Object)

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
	# is_applied: bpy.props.BoolProperty(default=False)
	# items: bpy.props.CollectionProperty(name="Items", type=AnimeOutlineItem)


# REGISTER --------------------------------------------------------------------------------------------------
def register():
	# Classes
	bpy.utils.register_class(AnimeOutlineParent)
	bpy.utils.register_class(AnimeOutlineScene)
	bpy.utils.register_class(AnimeOutlineMesh)
	ui.register_icons()
	mods.register()
	apply.register()
	misc.register()
	add.register()
	if mode.lite == False: edit.register()
	if mode.lite == False: export.register()
	ui.register()

	# Properties
	bpy.types.Scene.animeoutline = bpy.props.PointerProperty(name="Anime Outline", type=AnimeOutlineScene)
	bpy.types.Mesh.animeoutline = bpy.props.PointerProperty(name="Anime Outline", type=AnimeOutlineMesh)

	# Handlers
	if CheckDepsgraph not in bpy.app.handlers.depsgraph_update_post:
		bpy.app.handlers.depsgraph_update_post.append(CheckDepsgraph)

	# Translation
	bpy.app.translations.register(__name__, langs.langs)

def unregister():
	# Classes
	bpy.utils.unregister_class(AnimeOutlineParent)
	bpy.utils.unregister_class(AnimeOutlineScene)
	bpy.utils.unregister_class(AnimeOutlineMesh)
	ui.unregister_icons()
	mods.unregister()
	apply.unregister()
	misc.unregister()
	add.unregister()
	if mode.lite == False: edit.unregister()
	if mode.lite == False: export.unregister()
	ui.unregister()

	# Properties
	del bpy.types.Scene.animeoutline
	del bpy.types.Mesh.animeoutline

	# Handlers
	if CheckDepsgraph in bpy.app.handlers.depsgraph_update_post:
		bpy.app.handlers.depsgraph_update_post.remove(CheckDepsgraph)

	# Translation
	bpy.app.translations.unregister(__name__)

# RELOAD
importlib.reload(mode)
importlib.reload(add)
importlib.reload(apply)
importlib.reload(misc)
importlib.reload(mods)
if mode.lite == False: importlib.reload(export)
if mode.lite == False: importlib.reload(edit)
importlib.reload(langs)
importlib.reload(ui)

if __name__ == "__main__":
	register()
