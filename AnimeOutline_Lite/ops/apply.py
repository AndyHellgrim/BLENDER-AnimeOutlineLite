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
from . import langs, misc

class AnimeOutlineData(bpy.types.PropertyGroup):
	bl_idname = "ANIMEOUTLINE_PG_data"
	bl_label = ""
	max: bpy.props.IntProperty(name="Max", default=0)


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
	stored["Parent"] = parent.name
	report = False
	duplicate_list = []

	# Unselect All
	for obj in bpy.context.selectable_objects:
		obj.select_set(False)

	for child in parent.children:
		if child.data.animeoutline.state == 'OUTLINE':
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
			for collection in list(child.users_collection):
				collection.objects.unlink(child)
				collection.objects.link(duplicate)

			# Avoid Hidden Outline to be applied
			if duplicate.data.animeoutline.show == False:
				duplicate.modifiers.clear()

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

def CheckState(target):
	have_outlines = False

	for child in target.children:
		if child.type == 'MESH' and child.data.animeoutline.state == 'OUTLINE':
			have_outlines = True

	if not have_outlines:
		target.data.animeoutline.state = 'NONE'

class Apply(bpy.types.Operator):
	"""Apply"""
	bl_idname = "animeoutline.apply"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}
	
	def execute(self, context):
		# Clean Selection
		for obj in context.selected_objects:
			if obj.data.animeoutline.state == 'OUTLINE':
				obj.parent.select_set(True)
				obj.select_set(False)

		# Apply
		for parent in context.selected_objects:
			CheckState(parent) # Check if it's a duplicated REF, if yes, set to NONE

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
				parent.data.attributes.remove(parent.data.attributes["AnimeOutlineFlip"])

				# Set State
				parent.data.animeoutline.state = "APPLIED"
		
		# Total
		misc.CheckTotal()

		return {'FINISHED'}

class Restore(bpy.types.Operator):
	"""Restore"""
	bl_idname = "animeoutline.restore"
	bl_label = ""
	bl_options = {'REGISTER','UNDO'}

	def execute(self, context):
		for parent in context.selected_objects:
			if parent.data.animeoutline.state == 'APPLIED':
				# Check if it's duplicated "applied" mesh, if yes, it convert it to a regular mesh
				if parent.animeoutline[0]["Parent"] != parent.name:
					# Clear
					parent.data.animeoutline.state = 'NONE'
					parent.animeoutline.clear()

					# Report
					self.report({"WARNING"}, f"'{parent.name}' can't be restored because it's a duplicate of another applied object.")
				

				else:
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
						else:
							self.report({'WARNING'}, "'AnimeOutlineRestore' attribute is missing. Restore incomplete.")
					bpy.ops.object.mode_set(mode='OBJECT') # Object Mode

					# Link Outline(s) and Append Materials
					mat_list = []
					for i in range(parent.animeoutline[0].max):
						# Link Stored Outline in the collection
						for collection in list(parent.users_collection):
							collection.objects.link(parent.animeoutline[0][str(i)])

						# Parent it
						bpy.data.objects[parent.animeoutline[0][str(i)].name].parent = parent

						# # Append material in a list for cleaning while we are here :)
						# mat = misc.GetSocket(parent.animeoutline[0][str(i)].modifiers['Base'], 17)
						# if mat not in mat_list:
						# 	mat_list.append(mat)

					####### WIP - I have to study better how material management works and find the best way
					# # Clean Outline Material(s)
					# for i in range(len(parent.data.materials) - 1):
					# 	for mat in mat_list:
					# 		if parent.data.materials[i] and parent.data.materials[i] == mat:
					# 			context.active_object.active_material_index = i
					# 			bpy.ops.object.material_slot_remove()

					# Clear
					parent.animeoutline.clear()

					# Set State
					parent.data.animeoutline.state = "REF"

		return {'FINISHED'}

# REGISTER ------------------------------------------------------------------
classes = [Apply, Restore, AnimeOutlineData]

def register():
	for cls in classes:
		bpy.utils.register_class(cls)

	# Properties
	bpy.types.Object.animeoutline = bpy.props.CollectionProperty(name="Anime Outline (Applied)", type=AnimeOutlineData)

def unregister():
	for cls in reversed(classes):
		bpy.utils.unregister_class(cls)

	# Properties
	del bpy.types.Object.animeoutline