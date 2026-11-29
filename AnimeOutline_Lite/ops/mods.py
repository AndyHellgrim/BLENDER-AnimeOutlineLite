# Copyright (C) 2026 Andy Lobjois (Andy Hellgrim)
# https://x.com/andyhellgrim
# Created by Andy Hellgrim

# This file is part of Anime Outline.
# Anime Outline is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License
# as published by the Free Software Foundation; either version 3 of the License, or (at your option) any later version.

# This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

# You should have received a copy of the GNU General Public License along with this program; if not, see https://www.gnu.org/licenses.

import bpy
from . import add, langs

def AddModifier(target, node_group, return_enable=False):
	# Add
	if node_group == "Subdivision":
		mod = target.modifiers.new(name="Subdivision", type='SUBSURF')
	else:
		mod = target.modifiers.new(name=node_group.replace("Anime Outline - ", ""), type='NODES')
		if bpy.app.version >= (4, 0, 0): mod.show_group_selector = False
		if bpy.app.version >= (5, 2, 0): mod.show_manage_panel = False
		mod.node_group = bpy.data.node_groups[node_group]

	# Before Blender 4.2, there is no "Pin To Last"
	if bpy.app.version < (4, 2, 0):
		# Remove it
		for mod in target.modifiers:
			if mod.type == "NODES":
				if mod.node_group.name == "Anime Outline - Render":
					target.modifiers.remove(mod)
		
		# And add it back
		mod_render = target.modifiers.new(name="Render", type='NODES')
		mod_render.node_group = bpy.data.node_groups['Anime Outline - Render']
		mod_render.show_expanded = False
	
	# Translate
	try:
		mod.name = langs.langs[bpy.app.translations.locale]['Operator', mod.name]
		mod_render.name = langs.langs[bpy.app.translations.locale]['Operator', mod_render.name]
	except: pass
	
	# Return
	if return_enable:
		return mod

class ThicknessByAttribute(bpy.types.Operator):
	"""Add this modifier"""
	# """Thickness by Attribute"""
	bl_idname = "animeoutline.add_thickness_by_attribute"
	bl_label = ""

	def execute(self, context):
		AddModifier(context.active_object, "Anime Outline - Thickness by Attribute")
		return{'FINISHED'}

class ThicknessByTexture(bpy.types.Operator):
	"""Add this modifier"""
	bl_idname = "animeoutline.add_thickness_by_texture"
	bl_label = ""

	def execute(self, context):
		AddModifier(context.active_object, "Anime Outline - Thickness by Texture")
		return{'FINISHED'}

class ThicknessByCamera(bpy.types.Operator):
	"""Add this modifier"""
	bl_idname = "animeoutline.add_thickness_by_camera"
	bl_label = ""

	def execute(self, context):
		AddModifier(context.active_object, "Anime Outline - Thickness by Camera")
		return{'FINISHED'}

class ThicknessByNoise(bpy.types.Operator):
	"""Add this modifier"""
	bl_idname = "animeoutline.add_thickness_by_noise"
	bl_label = ""

	def execute(self, context):
		AddModifier(context.active_object, "Anime Outline - Thickness by Noise")
		return{'FINISHED'}

class ColorByAttribute(bpy.types.Operator):
	"""Add this modifier"""
	bl_idname = "animeoutline.add_color_by_attribute"
	bl_label = ""

	def execute(self, context):
		AddModifier(context.active_object, "Anime Outline - Color by Attribute")
		return{'FINISHED'}

class DeleteGeometry(bpy.types.Operator):
	"""Add this modifier"""
	bl_idname = "animeoutline.add_delete_geometry"
	bl_label = ""

	def execute(self, context):
		AddModifier(context.active_object, "Anime Outline - Delete Geometry")
		return{'FINISHED'}

class Subdivision(bpy.types.Operator):
	"""Add this modifier"""
	bl_idname = "animeoutline.add_subdivision"
	bl_label = ""

	def execute(self, context):
		AddModifier(context.active_object, "Subdivision")
		return{'FINISHED'}

class EffectDepth(bpy.types.Operator):
	"""Add this modifier"""
	bl_idname = "animeoutline.add_effect_depth"
	bl_label = ""

	def execute(self, context):
		AddModifier(context.active_object, "Anime Outline - Effect : Depth")
		return{'FINISHED'}

class EffectStrokes(bpy.types.Operator):
	"""Add this modifier"""
	bl_idname = "animeoutline.add_effect_strokes"
	bl_label = ""

	def execute(self, context):
		AddModifier(context.active_object, "Anime Outline - Effect : Strokes")
		return{'FINISHED'}


# REGISTER --------------------------------------------------------------------------
classes = [
	ThicknessByAttribute, ThicknessByTexture, ThicknessByCamera, ThicknessByNoise,
	ColorByAttribute, DeleteGeometry, Subdivision,
	EffectDepth, EffectStrokes,
]

def register():
	for cls in classes:
		bpy.utils.register_class(cls)

def unregister():
	for cls in classes:
		bpy.utils.unregister_class(cls)
