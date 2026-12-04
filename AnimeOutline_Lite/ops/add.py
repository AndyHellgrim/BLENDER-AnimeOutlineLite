# Copyright (C) 2026 Andy Lobjois (Andy Hellgrim)
# https://x.com/andyhellgrim
# Created by Andy Hellgrim

# This file is part of Anime Outline.
# Anime Outline is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License
# as published by the Free Software Foundation; either version 3 of the License, or (at your option) any later version.

# This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

# You should have received a copy of the GNU General Public License along with this program; if not, see https://www.gnu.org/licenses.

import bpy, addon_utils, math
from .. import LITE
from . import ui, misc
from pathlib import Path

def ImportMissingAssets():
	# Check Lite Lock (prevent accidental importation of others node groups inside lite files)
	if bpy.context.scene.animeoutline.lite_lock:
		print("[Anime Outline] Lite Version Locked !")
		return None

	# Get Blend File
	file = "No Path"
	mod_name = "Anime Outline"
	if LITE: mod_name = "Anime Outline (Lite)"

	for mod in addon_utils.modules():
		if mod.bl_info['name'] == mod_name:
			file = Path(mod.__file__).parent / "misc"
			version = bpy.app.version
			version_tag = " 5.3"
			lite_tag = " (Lite)" if LITE else ""

			if (3, 6, 23) <= version < (4, 2, 19): version_tag = " 3.6"
			elif (4, 2, 19) <= version < (4, 5, 8): version_tag = " 4.2"

			file /= f"AnimeOutline{version_tag}{lite_tag}.blend"

	# Load Modifiers
	NODES_NAME = []
	with bpy.data.libraries.load(str(file), link=False) as (FROM, TO):
		# Get All Modifiers
		NODES_NAME = list(FROM.node_groups)
		
		# Missing Modifiers
		NODES_MISSING = []
		for node in NODES_NAME:
			if not node in bpy.data.node_groups:
				# Append Missing Nodes
				NODES_MISSING.append(node)
		
		# Append Missing Nodes
		TO.node_groups = NODES_MISSING
	
	# Fake Users
	for node in bpy.data.node_groups:
		if "Anime Outline" in node.name:
			node.use_fake_user = True
	
	# Clean Library Link(s)
	for lib in bpy.data.libraries:
		if "AnimeOutline" in lib.name:
			bpy.data.libraries.remove(lib)

def SetActiveCollection(): # Set the Correct Collection before adding new Outline
	def FindCollectionLayer(name, layer): # Recursive Method
		# Check Scene Collection (Root)
		if layer.name == name: return layer

		# Check Other Collections
		found = None	
		for child in layer.children:
			found = FindCollectionLayer(name, child)
			if found: return found
		
	# Set Active Collection
	target = bpy.context.active_object.users_collection[0].name
	layer = bpy.context.view_layer.layer_collection
	bpy.context.view_layer.active_layer_collection = FindCollectionLayer(target, layer)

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

class AddOutline(bpy.types.Operator):
	"""Add"""
	bl_idname = "animeoutline.add_outline"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}

	def execute(self, context):
		# Import Modifiers if not done already
		ImportMissingAssets()

		for child in context.selected_objects:
			# Cancel if it's an outline
			if child.data.animeoutline.state != "OUTLINE":
				# Name, Index & State
				parent = child
				parent.data.animeoutline.state = "REF"
				index = 0
				for child in parent.children:
					if child.data.animeoutline.state == 'OUTLINE':
						index += 1
				prefix = ""
				if index < 10: prefix = "0"
				name = f"[{prefix}{index}] {parent.name} - Outline {index + 1}"

				# Object/Mesh + Parent
				OBJ = bpy.data.objects.new(name="Outline", object_data=bpy.data.meshes.new(name=name))
				SetActiveCollection()
				bpy.context.collection.objects.link(OBJ)
				OBJ.name = name
				OBJ.parent = parent

				# Locks
				OBJ.lock_location[0] = OBJ.lock_location[1] = OBJ.lock_location[2] = True
				OBJ.lock_rotation[0] = OBJ.lock_rotation[1] = OBJ.lock_rotation[2] = True
				OBJ.lock_scale[0] = OBJ.lock_scale[1] = OBJ.lock_scale[2] = True

				# Misc.
				OBJ.data.animeoutline.state = 'OUTLINE'

				# Modifier - Base
				mod_base = AddModifier(OBJ, "Anime Outline - Base", return_enable=True)
				if bpy.app.version >= (4, 0, 0): mod_base.show_group_selector = False
				if bpy.app.version >= (5, 2, 0): mod_base.show_manage_panel = False

				# Modifier - Reference
				misc.SetSocket(mod_base, 15, parent)
				
				# Modifier - Thickness
				# Get Thickness
				thickness = 0
				if context.scene.animeoutline.default_thickness_mode == 'PERCENT':
					average_dimension = (parent.dimensions.x + parent.dimensions.y + parent.dimensions.z) * 0.33
					thickness = math.ceil((average_dimension * context.scene.animeoutline.default_thickness_percent * 0.01) * 1000) * 0.001
				else:
					thickness = context.scene.animeoutline.default_thickness_length

				# Apply Thickness
				if index > 0: # Others Outlines
					# Find Biggest Thickness
					max_thickness = 0.0
					for child in parent.children:
						if child.data.animeoutline.state == 'OUTLINE':
							if misc.GetSocket(child.modifiers[0], 6) > max_thickness:
								max_thickness = misc.GetSocket(child.modifiers[0], 6)
					misc.SetSocket(mod_base, 6, max_thickness + thickness)
				else: # First Outline
					misc.SetSocket(mod_base, 6, thickness)
				
				# Modifier - Material & Color
				misc.SetSocket(mod_base, 17, bpy.data.materials['.AnimeOutline - Unlit'])
				if index % 2 == 0: misc.SetSocket(mod_base, 10, (0.0, 0.0, 0.0, 1.0))
				else: misc.SetSocket(mod_base, 10, (1.0, 1.0, 1.0, 1.0))
				mod_base.node_group.interface_update(context)

				# Modifier - Render
				mod_render = AddModifier(OBJ, "Anime Outline - Render", return_enable=True)
				if bpy.app.version >= (4, 0, 0): mod_render.show_expanded = False
				if bpy.app.version >= (4, 0, 0): mod_render.show_group_selector = False
				if bpy.app.version >= (5, 2, 0): mod_render.show_manage_panel = False
				if bpy.app.version >= (4, 2, 0): mod_render.use_pin_to_last = True

				# Select
				bpy.ops.object.modifier_set_active(modifier=OBJ.modifiers[0].name)
				bpy.ops.animeoutline.select(target=OBJ.name)

		# Check Total + Outline Names
		misc.CheckTotal()
		misc.CheckName()
		return{'FINISHED'}

class DeleteOutline(bpy.types.Operator):
	"""Delete"""
	bl_idname = "animeoutline.delete_outline"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}
	target: bpy.props.StringProperty(default="")

	def execute(self, context):
		# References
		parent = context.active_object
		if parent.data.animeoutline.state == 'OUTLINE':
			parent = parent.parent
		index = int(self.target.split("]")[0].replace("[", ""))
		delete_list = []

		# Select Parent(s)
		for child in context.selected_objects:
			if child.data.animeoutline.state == 'OUTLINE':
				child.parent.select_set(True)

		# Get Delete List
		for child in context.selected_objects:
			if child != None and child.data != None:
				# Check Parent (REF) with Outlines only
				if child.data.animeoutline.state == 'REF':
					# Check all outlines
					for outline in child.children:
						if outline.data.animeoutline.state == 'OUTLINE':
							# Check Index
							if index == int(outline.name.split("]")[0].replace("[", "")):
								delete_list.append(outline)		

		# Delete from List
		for item in delete_list:
			bpy.data.meshes.remove(item.data, do_unlink=True) # data.meshes.remove() with unlink delete also the object

		# Check if no outline, then set parent to NONE
		outlines = 0
		for parent in context.selected_objects:
			for child in parent.children:
				if child.data.animeoutline.state == 'OUTLINE': outlines += 1
				
			if outlines == 0:
				parent.data.animeoutline.state = 'NONE'
		
		# Select back current object
		bpy.context.view_layer.objects.active = parent

		# Total
		misc.CheckTotal()
		
		return{'FINISHED'}

class HideOutline(bpy.types.Operator):
	"""Hide"""
	bl_idname = "animeoutline.hide_outline"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}
	target: bpy.props.StringProperty(default="")

	def execute(self, context):
		# Get Target
		obj = bpy.data.objects.get(self.target)

		# Hide/Show
		result = not obj.data.animeoutline.show
		obj.data.animeoutline.show = result
		for mod in obj.modifiers:
			mod.show_viewport = result
			mod.show_render = result
		
		return{'FINISHED'}

class RenameOutline(bpy.types.Operator):
	"""Rename"""
	bl_idname = "animeoutline.rename_outline"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}
	target: bpy.props.StringProperty(default="")
	new_name: bpy.props.StringProperty(name="", description="Type the new name for the object", default="")
	prev_name = ""

	def draw(self, context):
		self.layout.prop(self, "new_name")

	def invoke(self, context, event):
		# Get Name
		obj = bpy.data.objects.get(self.target)
		split = obj.name.split(" - ")
		self.prev_name = split[0]
		self.new_name = split[-1]
		
		# Open Dialog
		return context.window_manager.invoke_props_dialog(self, width=200)

	def execute(self, context):
		obj = bpy.data.objects.get(self.target)
		obj.name = self.prev_name + " - " + self.new_name
		return {'FINISHED'}

class FixOutline(bpy.types.Operator):
	"""Fix"""
	bl_idname = "animeoutline.fix_outline"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}
	target: bpy.props.StringProperty(default="")

	def execute(self, context):
		# Reference
		obj = bpy.data.objects.get(self.target)

		# Check if Node Groups are imported
		ImportMissingAssets()

		# Check BASE
		if not any(modifier.type == 'NODES' and modifier.node_group.name == 'Anime Outline - Base' for modifier in obj.modifiers):
			# Modifier - Base
			mod_base = AddModifier(obj, "Anime Outline - Base", return_enable=True)
			if bpy.app.version >= (4, 0, 0): mod_base.show_group_selector = False
			if bpy.app.version >= (5, 2, 0): mod_base.show_manage_panel = False

			# Modifier - Move
			bpy.ops.object.modifier_move_to_index(modifier="Base", index=0)

			# Modifier - Reference
			misc.SetSocket(mod_base, 15, obj.parent)

			# Modifier - Thickness
			misc.SetSocket(mod_base, 6, context.scene.animeoutline.default_thickness_length)
			
			# Modifier - Material
			misc.SetSocket(mod_base, 17, bpy.data.materials['.AnimeOutline - Unlit'])
			misc.SetSocket(mod_base, 10, (0.0, 0.0, 0.0, 1.0))
			mod_base.node_group.interface_update(context)
		
		# Check RENDER
		if not any(modifier.type == 'NODES' and modifier.node_group.name == 'Anime Outline - Render' for modifier in obj.modifiers):
			mod_render = AddModifier(obj, "Anime Outline - Render", return_enable=True)
			bpy.ops.object.modifier_move_to_index(modifier="Render", index=len(obj.modifiers) - 1)
			if bpy.app.version >= (4, 0, 0): mod_render.show_expanded = False
			if bpy.app.version >= (4, 0, 0): mod_render.show_group_selector = False
			if bpy.app.version >= (5, 2, 0): mod_render.show_manage_panel = False
			if bpy.app.version >= (4, 2, 0): mod_render.use_pin_to_last = True

		return{'FINISHED'}

# REGISTER ----------------------------------------------------------------------------------------
classes = [AddOutline, DeleteOutline, HideOutline, RenameOutline, FixOutline]

def register():
	for cls in classes:
		bpy.utils.register_class(cls)

def unregister():
	for cls in reversed(classes):
		bpy.utils.unregister_class(cls)