# Copyright (C) 2026 Andy Lobjois (Andy Hellgrim)
# https://x.com/andyhellgrim
# Created by Andy Hellgrim

# This file is part of Anime Outline.
# Anime Outline is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License
# as published by the Free Software Foundation; either version 3 of the License, or (at your option) any later version.

# This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

# You should have received a copy of the GNU General Public License along with this program; if not, see https://www.gnu.org/licenses.

import bpy, bmesh
from . import langs

class AnimeOutlineData(bpy.types.PropertyGroup):
	bl_idname = "ANIMEOUTLINE_PG_data"
	bl_label = ""
	# applied: bpy.props.BoolProperty(default=False)
	max: bpy.props.IntProperty(name="Max", default=0)
	# outline = None


def GetShapekeys(parent):
	# Check
	if not parent:
		return
	
	# Lists
	shapekeys = parent.data.shape_keys.key_blocks
	shapekeys_applied = []
	
	# Get "Source" Objects
	source = []
	source.append(parent)
	for obj in parent.children:
		if obj.data.animeoutline.state == 'OUTLINE':
			source.append(obj)
	
	# Duplicate/Apply/Rename each Shapekey
	for i in range(1, len(parent.data.shape_keys.key_blocks)): # Skip 'Basis'
		# Set All Shapekeys to 0
		for shapekey in shapekeys:
			shapekey.value = 0
		
		# Duplicate Source
		duplicate = []
		for obj in source:
			obj_duplicate = obj.copy()
			obj_duplicate.data = obj.data.copy()
			obj_duplicate.name = "TEMP~ " + obj.name
			obj_duplicate.data.name = "TEMP~ " + obj.name
			obj_duplicate.parent = None
			obj_duplicate.data.animeoutline.state = "NONE"
			bpy.context.collection.objects.link(obj_duplicate)
			duplicate.append(obj_duplicate)
	
		# Shapekey Value
		parent.data.shape_keys.key_blocks[i].value = 1
		duplicate[0].data.shape_keys.key_blocks[i].value = 1
		
		# Apply
		for k in range(len(duplicate)):
			if k == 0: # Apply Reference
				bpy.context.view_layer.objects.active = duplicate[0]
				bpy.ops.object.shape_key_lock(action='UNLOCK') # Just in case a shapekey is locked
				bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
			else: # Apply Outlines Modifiers
				for mod in duplicate[k].modifiers:
					bpy.context.view_layer.objects.active = duplicate[k]
					bpy.ops.object.modifier_apply(modifier=mod.name)
		
		# Merge
		for obj in bpy.data.objects: obj.select_set(False)
		for obj in duplicate: obj.select_set(True)
		bpy.context.view_layer.objects.active = duplicate[0]
		bpy.ops.object.join()
		
		# Rename
		bpy.context.active_object.name = shapekeys[i].name
		bpy.context.active_object.data.name = shapekeys[i].name
		
		# Store Shapekey
		shapekeys_applied.append(bpy.context.active_object)
		# bpy.context.collection.objects.unlink(bpy.context.active_object)
		
		# Set back shapekey value to 0
		parent.data.shape_keys.key_blocks[i].value = 0

	# Cleaning
	for temp in bpy.data.meshes:
		if "TEMP~" in temp.name:
			bpy.data.meshes.remove(temp)
	
	return shapekeys_applied

def ApplyAndStore(parent, self):
	# Store Outline(s)
	parent.animeoutline.clear()
	stored = parent.animeoutline.add()
	stored.name = "Outlines"
	report = False
	duplicate_list = []

	# Unselect All
	for obj in bpy.context.selectable_objects:
		obj.select_set(False)

	for child in parent.children:
		# Store, Fake User & Unparent
		stored[str(stored.max)] = child
		stored.max += 1
		child.use_fake_user = True
		child.parent = None

		# Duplicate (Object/Data for independant copy)
		duplicate = child.copy()
		duplicate.data = child.data.copy()
		# mesh_name = duplicate.data.name
		duplicate.name = duplicate.data.name = f"DUPLICATE - {child.name}"
		duplicate.hide_select = False
		duplicate_list.append(duplicate.name)

		# Remove Original and Add Duplicate
		bpy.context.scene.collection.objects.unlink(child)
		bpy.context.scene.collection.objects.link(duplicate)

		# Apply Duplicate's Modifiers
		for mod in duplicate.modifiers:
			 # Warning
			if mod.type != 'SUBSURF':
				if any(s in mod.node_group.name for s in ["Noise", "Camera", "Depth", "Strokes"]):
					report = True

			# Apply
			bpy.context.view_layer.objects.active = duplicate # Avoid Context Error
			bpy.ops.object.modifier_apply(modifier=mod.name)

	# Merge
	parent.select_set(True)
	for dup in duplicate_list: bpy.data.objects[dup].select_set(True)
	bpy.context.view_layer.objects.active = parent
	bpy.ops.object.join()

	# Clean
	for dup in duplicate_list:
		bpy.data.meshes.remove(bpy.data.meshes[dup])
	
	# Report
	if report:
		sentence = "Some properties can't be applied (Ex: Noise, Camera, Effects)"
		try: sentence = langs.langs[bpy.app.translations.locale]['*', sentence]
		except: pass
		self.report({'WARNING'}, sentence)

def SetShapekeys(parent, shapekey_list):
	# Select Shapekeys
	for shapekey in shapekey_list:
		shapekey.select_set(True)
	
	# Update Shapekeys
	bpy.ops.object.update_shapes()

	# Remove Shapekeys
	for shapekey in shapekey_list:
		bpy.context.collection.objects.unlink(shapekey)
		bpy.data.meshes.remove(shapekey.data)

class Apply(bpy.types.Operator):
	"""Apply"""
	bl_idname = "animeoutline.apply"
	bl_label = ""
	
	def execute(self, context):
		# Clean Selection
		for obj in context.selected_objects:
			if obj.data.animeoutline.state == 'OUTLINE':
				obj.parent.select_set(True)
				obj.select_set(False)

		# Apply
		for parent in context.selected_objects:
			if parent.data.animeoutline.state == 'REF':
				# Get Shapekeys
				if parent.data.shape_keys:
					shapekey_list = GetShapekeys(parent)
				
				# Apply, store parent & outlines
				ApplyAndStore(parent, self)

				# Set shapekeys onto parent
				if parent.data.shape_keys:
					SetShapekeys(parent, shapekey_list)

				# Clean Attributes
				parent.data.attributes.remove(parent.data.attributes["AnimeOutlineNormal"])
				parent.data.attributes.remove(parent.data.attributes["AnimeOutlineColorBase"])

				# Set State
				parent.data.animeoutline.state = "APPLIED"

		return {'FINISHED'}

class Restore(bpy.types.Operator):
	"""Restore"""
	bl_idname = "animeoutline.restore"
	bl_label = ""

	def execute(self, context):
		for parent in context.selected_objects:
			if parent.data.animeoutline.state == 'APPLIED':
				# Remove Outline(s) from Parent Mesh
				bpy.ops.object.mode_set(mode='EDIT') # Edit Mode
				if parent and parent.type == 'MESH':
					# Get active BMesh from Edit Mode
					bm = bmesh.from_edit_mesh(parent.data)
					layer = bm.verts.layers.int.get("AnimeOutlineRestore")
					
					if layer != None:
						verts_to_delete = [v for v in bm.verts if v[layer] != 0]
						bmesh.ops.delete(bm, geom=verts_to_delete, context='VERTS')
						bmesh.update_edit_mesh(parent.data)
				bpy.ops.object.mode_set(mode='OBJECT') # Object Mode

				# Link Outline(s)
				for i in range(parent.animeoutline[0].max):
					context.collection.objects.link(parent.animeoutline[0][str(i)])
					bpy.data.objects[parent.animeoutline[0][str(i)].name].parent = parent

				# Clear
				parent.animeoutline.clear()

				# Set State
				parent.data.animeoutline.state = "REF"

		return {'FINISHED'}

# REGISTER ------------------------------------------------------------------
def register():
	bpy.utils.register_class(Apply)
	bpy.utils.register_class(Restore)
	bpy.utils.register_class(AnimeOutlineData)

	# Properties
	bpy.types.Object.animeoutline = bpy.props.CollectionProperty(name="Anime Outline (Applied)", type=AnimeOutlineData)

def unregister():
	bpy.utils.unregister_class(Apply)
	bpy.utils.unregister_class(Restore)
	bpy.utils.unregister_class(AnimeOutlineData)

	# Properties
	del bpy.types.Object.animeoutline





# save_active = None
# save_selection = []
# obj_list = []

# def Setup(obj):
# 	# Save Selection
# 	global save_active, save_selection
# 	save_active = bpy.context.active_object
# 	save_selection = bpy.context.selected_objects

# 	# Disable Instance
# 	for mod in obj.modifiers:
# 		if mod.type == 'NODES':
# 			if mod.node_group == bpy.data.node_groups['Anime Outline']:
# 				mod["Socket_94"] = False

# 	# Set All Shapekeys to Zero
# 	for key in obj.data.shape_keys.key_blocks:
# 		key.lock_shape = False
# 		key.mute = False
# 		key.value = 0

# def Copy(obj):
# 	global obj_list
# 	obj_list = [obj]
# 	obj_base = bpy.data.objects[obj.name]
# 	blocks = obj.data.shape_keys.key_blocks

# 	# Populate List
# 	for i in range(1, len(blocks)):
# 		# Copy
# 		copy = obj_base.copy()
# 		copy.data = copy.data.copy()
# 		bpy.context.collection.objects.link(copy)

# 		# Edits
# 		copy.name = blocks[i].name
# 		copy.data.shape_keys.key_blocks[i].value = 1

# 		# Apply Shapekey
# 		bpy.context.view_layer.objects.active = copy
# 		bpy.ops.object.shape_key_remove(all=True, apply_mix=True)

# 		# Apply Modifier(s)
# 		for mod in obj.modifiers:
# 			if mod.type == 'NODES':
# 				if mod.node_group == bpy.data.node_groups['Anime Outline']:
# 					bpy.ops.object.modifier_apply(modifier=mod.name)

# 		# List
# 		obj_list.append(copy)

# 	# Apply First Original Object
# 	bpy.context.view_layer.objects.active = obj_list[0]
# 	bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
# 	# Apply First Original Object Modifier(s)
# 	for mod in obj.modifiers:
# 		if mod.type == 'NODES':
# 			if mod.node_group == bpy.data.node_groups['Anime Outline']:
# 				bpy.ops.object.modifier_apply(modifier=mod.name)
			
# def Merge():
# 	for i in range(1, len(obj_list)):
# 		# Deselect All
# 		bpy.ops.object.select_all(action='DESELECT')

# 		# Make Selection and Join for New Shapekeys
# 		bpy.context.view_layer.objects.active = obj_list[0]
# 		obj_list[0].select_set(True)

# 		# Merge
# 		obj_list[i].select_set(True)
# 		bpy.ops.object.join_shapes()

# def Clean():
# 	# Remove All Temporary Objects
# 	for a in range(1, len(obj_list)):
# 		bpy.data.objects.remove(obj_list[a])
	
# 	# Set Back Selection
# 	for b in bpy.data.objects:
# 		b.select_set(False)
	
# 	for c in save_selection:
# 		c.select_set(True)

# 	bpy.context.view_layer.objects.active = save_active

# class ApplyOutline(bpy.types.Operator):
	# """Apply (only) Anime Outline Modifier"""
	# bl_idname = "animeoutline.apply_outline"
	# bl_label = "Apply"

	# def execute(self, context):
	# 	for obj in context.selected_objects:
	# 		if obj.type == 'MESH':
	# 			# Mesh DOESN'T HAVE Shapekeys ------------
	# 			if obj.data.shape_keys != None:
	# 				Setup(obj)
	# 				Copy(obj)
	# 				Merge()
	# 				Clean()

	# 			# Mesh HAVE Shapekeys --------------------
	# 			else:
	# 				for mod in obj.modifiers:
	# 					if mod.type == "NODES" and mod.node_group == bpy.data.node_groups['Anime Outline']:
	# 						# # Disable Instance Mode
	# 						# mod["Socket_94"] = False
							
	# 						# Apply
	# 						bpy.ops.object.modifier_apply(modifier=mod.name)
		
	# 	return{'FINISHED'}