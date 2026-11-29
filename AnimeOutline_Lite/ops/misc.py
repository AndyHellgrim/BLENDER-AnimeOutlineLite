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

# COMMON --------------------------------------------------------------------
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
		
		return{'FINISHED'}

class Empty(bpy.types.Operator):
	"""..."""
	bl_idname = "animeoutline.empty"
	bl_label = ""

	def execute(self, context):
		print("...")
		return{'FINISHED'}

def ConvertID(id):
	if id == 15: return 2 # Reference
	if id == 17: return 3 # Material
	if id == 10: return 4 # Color
	if id == 6: return 5  # Thickness

def GetSocket(mod, id):
	if (3, 6, 0) <= bpy.app.version < (4, 0, 0):
		return mod[f"Input_{ConvertID(id)}"]
	elif (4, 0, 0) <= bpy.app.version < (5, 2, 0):
		return mod[f"Socket_{id}"]
	else:
		return mod.properties.inputs[f"Socket_{id}"].get("value")

def SetSocket(mod, id, value):
	if (3, 6, 0) <= bpy.app.version < (4, 0, 0):
		mod[f"Input_{ConvertID(id)}"] = value
	elif (4, 0, 0) <= bpy.app.version < (5, 2, 0):
		mod[f"Socket_{id}"] = value
	else:
		if id == 6: mod.properties.inputs.Socket_6.value = value
		elif id == 10: mod.properties.inputs.Socket_10.value = value
		elif id == 15: mod.properties.inputs.Socket_15.value = value
		elif id == 17: mod.properties.inputs.Socket_17.value = value
		else: print(f"[Anime Outline] ERROR : Socket_{id} can't be found !")

# SETTINGS ------------------------------------------------------------------
class HideAll(bpy.types.Operator):
	"""Show"""
	bl_idname = "animeoutline.hide_all"
	bl_label = ""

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

	def execute(self, context):
		# Toggle
		context.scene.animeoutline.show_reference = not context.scene.animeoutline.show_reference

		# Apply Toggle
		bpy.data.node_groups["Anime Outline - Base"].interface.items_tree[2].hide_in_modifier = not context.scene.animeoutline.show_reference
		return{'FINISHED'}

class OpenTutorial(bpy.types.Operator):
	"""Not available yet.\nOpen the tutorial in a web browser (Youtube)"""
	bl_idname = "animeoutline.open_tutorial"
	bl_label = ""

	def execute(self, context):
		bpy.ops.wm.url_open(url="https://www.youtube.com/")
		return {'FINISHED'}

# FIX -----------------------------------------------------------------------
class FixBaseRender(bpy.types.Operator): # Not used anymore
	"""Fix modifier stack"""
	bl_idname = "animeoutline.fix_baserender"
	bl_label = ""
	outline: bpy.props.StringProperty(default="")

	def execute(self, context):
		outline = bpy.data.objects.get(self.outline)

		# Check if Node Groups are imported
		add.ImportAssets()

		# Check Modifiers
		if not "Base" in outline.modifiers:
			# Modifier - Base
			mod_base = outline.modifiers.new(name="Base", type='NODES')
			mod_base.node_group = bpy.data.node_groups['Anime Outline - Base']
			if bpy.app.version >= (4, 0, 0): mod_base.show_group_selector = False
			if bpy.app.version >= (5, 2, 0): mod_base.show_manage_panel = False

			# Modifier - Reference
			SetSocket(mod_base, 15, outline.parent)
			
			# Modifier - Material
			SetSocket(mod_base, 17, bpy.data.materials['.AnimeOutline - Unlit'])
			SetSocket(mod_base, 10, (0, 0, 0, 1))
		
		if not "Render" in outline.modifiers:
			# Modifier - Render
			mod_render = outline.modifiers.new(name="Render", type='NODES')
			mod_render.node_group = bpy.data.node_groups['Anime Outline - Render']
			mod_render.show_expanded = False
			if bpy.app.version >= (4, 0, 0): mod_render.show_group_selector = False
			if bpy.app.version >= (5, 2, 0): mod_render.show_manage_panel = False
			if bpy.app.version >= (4, 2, 0): mod_render.use_pin_to_last = True
		return{'FINISHED'}

# REGISTER ------------------------------------------------------------------
def register():
	bpy.utils.register_class(Select)
	bpy.utils.register_class(Empty)
	bpy.utils.register_class(HideAll)
	bpy.utils.register_class(LockAll)
	bpy.utils.register_class(ShowReference)
	bpy.utils.register_class(FixBaseRender)
	bpy.utils.register_class(OpenTutorial)

def unregister():
	bpy.utils.unregister_class(Select)
	bpy.utils.unregister_class(Empty)
	bpy.utils.unregister_class(HideAll)
	bpy.utils.unregister_class(LockAll)
	bpy.utils.unregister_class(ShowReference)
	bpy.utils.unregister_class(FixBaseRender)
	bpy.utils.unregister_class(OpenTutorial)