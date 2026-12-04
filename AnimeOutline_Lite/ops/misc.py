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
from . import add

class Select(bpy.types.Operator):
	"""Select"""
	bl_idname = "animeoutline.select"
	bl_label = ""
	target: bpy.props.StringProperty(default="")
	panel: bpy.props.BoolProperty(default=True)

	def execute(self, context):
		# Get & Select
		context.selected_objects.clear()
		context.view_layer.objects.active = bpy.data.objects.get(self.target)
		bpy.data.objects.get(self.target).select_set(True)

		# Select "Modifier" Tab in Properties
		if self.panel:
			screen = bpy.data.screens[bpy.context.screen.name]
			for i in range(len(screen.areas)):
				if screen.areas[i].type == 'PROPERTIES':
					screen.areas[i].spaces[0].context = 'MODIFIER'

		# Checks
		CheckTotal()
		CheckName()

		return{'FINISHED'}

class HideAll(bpy.types.Operator):
	"""Show"""
	bl_idname = "animeoutline.hide_all"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}

	def execute(self, context):
		# Toggle
		context.scene.animeoutline.show_all = not context.scene.animeoutline.show_all

		# Apply toggle for each outline
		for obj in bpy.data.objects:
			if obj.type == 'MESH':
				if obj.data.animeoutline.state == 'OUTLINE':
					for mod in obj.modifiers:
						mod.show_viewport = context.scene.animeoutline.show_all
						mod.show_render = context.scene.animeoutline.show_all

		return{'FINISHED'}

class LockAll(bpy.types.Operator):
	"""Lock"""
	bl_idname = "animeoutline.lock_all"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}

	def execute(self, context):
		# Toggle
		context.scene.animeoutline.lock_all = not context.scene.animeoutline.lock_all

		# Apply toggle for each outline
		for obj in bpy.data.objects:
			if hasattr(obj.data, "animeoutline"):
				if obj.data.animeoutline.state == "OUTLINE":
					obj.hide_select = context.scene.animeoutline.lock_all
		
		return{'FINISHED'}

class ShowReference(bpy.types.Operator):
	"""Reference"""
	bl_idname = "animeoutline.show_reference"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}

	def execute(self, context):
		context.scene.animeoutline.show_reference = not context.scene.animeoutline.show_reference

		if (3, 6, 0) <= bpy.app.version < (4, 0, 0):
			bpy.data.node_groups["Anime Outline - Base"].inputs[1].hide_in_modifier = not context.scene.animeoutline.show_reference
		else:
			bpy.data.node_groups["Anime Outline - Base"].interface.items_tree[2].hide_in_modifier = not context.scene.animeoutline.show_reference

		return{'FINISHED'}

class OpenTutorial(bpy.types.Operator):
	"""Not available yet.\nOpen the tutorial in a web browser (Youtube)"""
	bl_idname = "animeoutline.open_tutorial"
	bl_label = ""

	def execute(self, context):
		bpy.ops.wm.url_open(url="https://www.youtube.com/")
		return {'FINISHED'}

class CleanOrphans(bpy.types.Operator):
	""" """
	bl_idname = "animeoutline.clean_orphans"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}

	def execute(self, context):
		for obj in bpy.data.objects:
			if obj.type == 'MESH':
				if obj.data.animeoutline.state == 'OUTLINE':
					if obj.parent:
						# Since obj.parent isn't "None" after parent deletion (Base modifier "save" it)
						# I have to check if the parent is inside the scene instead
						if obj.parent.name not in bpy.context.scene.objects:
							bpy.data.objects.remove(obj)

		# Total
		CheckTotal()

		return {'FINISHED'}

class FixParent(bpy.types.Operator):
	""" """
	bl_idname = "animeoutline.fix_parent"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}
	target: bpy.props.StringProperty()

	def execute(self, context):
		# Get Parent
		outline = bpy.data.objects[self.target]
		parent = GetSocket(outline.modifiers["Base"], 15)

		# Parent
		outline.parent = parent
		
		return {'FINISHED'}

def CheckTotal():
	total_outlines = 0
	total_applied = 0

	scene = bpy.context.scene
	if scene.animeoutline:
		for obj in scene.objects:
			if obj.type == 'MESH':
				if obj.data.animeoutline.state == 'OUTLINE':
					total_outlines += 1
				if obj.data.animeoutline.state == 'APPLIED':
					total_applied += 1
	
	scene.animeoutline.total_outlines = total_outlines
	scene.animeoutline.total_applied = total_applied

def CheckName():
	for obj in bpy.data.objects:
		for child in obj.children:
			if child.data.animeoutline.state == "OUTLINE":
				if obj.name not in child.name:
					split_bracket = child.name.split("]")
					split_hyphen = split_bracket[1].split(" - ")
					child.name = f"{split_bracket[0]}] {obj.name} - {split_hyphen[1]}"


# MODIFIER SOCKET ----------------------------------------------------------
def ConvertSocketID(id):
	if id == 15: return 2 # Reference
	if id == 17: return 3 # Material
	if id == 10: return 4 # Color
	if id == 6: return 5  # Thickness

def GetSocket(mod, id):
	if (3, 6, 0) <= bpy.app.version < (4, 0, 0):
		return mod[f"Input_{ConvertSocketID(id)}"]
	elif (4, 0, 0) <= bpy.app.version < (5, 2, 0):
		return mod[f"Socket_{id}"]
	else:
		return mod.properties.inputs[f"Socket_{id}"].get("value")

def SetSocket(mod, id, value):
	if (3, 6, 0) <= bpy.app.version < (4, 0, 0):
		mod[f"Input_{ConvertSocketID(id)}"] = value
	elif (4, 0, 0) <= bpy.app.version < (5, 2, 0):
		mod[f"Socket_{id}"] = value
	else:
		if id == 6: mod.properties.inputs.Socket_6.value = value
		elif id == 10: mod.properties.inputs.Socket_10.value = value
		elif id == 15: mod.properties.inputs.Socket_15.value = value
		elif id == 17: mod.properties.inputs.Socket_17.value = value
		else: print(f"[Anime Outline] ERROR : Socket_{id} can't be found !")


# REGISTER ------------------------------------------------------------------
classes = [Select, HideAll, LockAll, ShowReference, OpenTutorial, CleanOrphans, FixParent]

def register():
	for cls in classes:
		bpy.utils.register_class(cls)

def unregister():
	for cls in reversed(classes):
		bpy.utils.unregister_class(cls)