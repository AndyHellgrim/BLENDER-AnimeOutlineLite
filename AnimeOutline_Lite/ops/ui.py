# Copyright (C) 2026 Andy Lobjois (Andy Hellgrim)
# https://x.com/andyhellgrim
# Created by Andy Hellgrim

# This file is part of Anime Outline.
# Anime Outline is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License
# as published by the Free Software Foundation; either version 3 of the License, or (at your option) any later version.

# This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

# You should have received a copy of the GNU General Public License along with this program; if not, see https://www.gnu.org/licenses.

import os
import bpy, bpy.utils.previews, addon_utils
from . import add, apply, misc, langs
from .. import LITE
if not LITE: from . import edit, export, mods

# Paths & Pictures
from pathlib import Path
parent_path = Path(os.path.dirname(__file__)).parent.absolute()
addon_icons = None
addon_images = None

# SETTINGS ----------------------------------------------------------------------------------------------------
class ANIMEOUTLINE_PT_settings(bpy.types.Panel):
	bl_idname = "ANIMEOUTLINE_PT_settings"
	bl_label = ""
	bl_space_type = "VIEW_3D"
	bl_region_type = "UI"
	bl_category = "Anime Outline"
	bl_options = {'DEFAULT_CLOSED'}

	def draw_header(self, context):
		self.layout.label(text="Settings", icon_value=addon_icons["icon"].icon_id)

	def draw(self, context):
		for area in bpy.context.screen.areas:
			if area.type == 'VIEW_3D':
				self.layout.prop(area.spaces[0].shading, "show_backface_culling", toggle=False, text="Backface Culling")

class ANIMEOUTLINE_PT_defaultthickness(bpy.types.Panel):
	bl_idname = "ANIMEOUTLINE_PT_defaultthickness"
	bl_label = "Default Thickness"
	bl_space_type = "VIEW_3D"
	bl_region_type = "UI"
	bl_category = "Anime Outline"
	bl_parent_id = ANIMEOUTLINE_PT_settings.bl_idname

	def draw(self, context):
		THICK = self.layout.column(align=False)
		THICK_MODE = THICK.row()
		THICK_MODE.prop(context.scene.animeoutline, "default_thickness_mode", expand=True)
		if context.scene.animeoutline.default_thickness_mode == "LENGTH":
			THICK.prop(context.scene.animeoutline, "default_thickness_length", text="")
		else:
			THICK.prop(context.scene.animeoutline, "default_thickness_percent", text="", slider=False)

class ANIMEOUTLINE_PT_update(bpy.types.Panel):
	bl_idname = "ANIMEOUTLINE_PT_update"
	bl_label = "Update"
	bl_space_type = "VIEW_3D"
	bl_region_type = "UI"
	bl_category = "Anime Outline"
	bl_parent_id = ANIMEOUTLINE_PT_settings.bl_idname
	bl_options = {'DEFAULT_CLOSED'}

	def draw(self, context):
		UP = self.layout.column(align=True)
		UP.operator(add.UpdateNodeGroups.bl_idname, text="Update", icon="FILE_REFRESH")
		

# MAIN ---------------------------------------------------------------------------------------------------------
class ANIMEOUTLINE_PT_main(bpy.types.Panel):
	bl_idname = "ANIMEOUTLINE_PT_main"
	bl_label = ""
	bl_space_type = "VIEW_3D"
	bl_region_type = "UI"
	bl_category = "Anime Outline"

	def draw_header(self, context):
		self.layout.label(text=f"Anime Outline{' (Lite)' if LITE else ''}", icon_value=addon_icons["icon"].icon_id)
		# Old Methods for displaying the icon
		# self.layout.operator(hide.ToggleAll.bl_idname, text="", icon_value=addon_icons['icon'].icon_id)
		# self.layout.operator(hide.ToggleAll.bl_idname, text="", icon="HIDE_OFF")

	def draw_header_preset(self, context):
		HELP = self.layout.row()
		HELP.enabled = False
		HELP.operator(misc.OpenTutorial.bl_idname, text="", icon="HELP")
		HELP.separator(factor=0.25)

	def draw(self, context):
		DisplayTriggers(self.layout, context)
		
		# Check Parent
		active = context.active_object
		parent_issue = None
		if active and active.type == 'MESH' and active.data.animeoutline.state == 'OUTLINE':
			if active.parent:
				if active.parent.name not in bpy.context.scene.objects:
					parent_issue = 'DELETED'
			else:
				parent_issue = 'UNPARENTED'

		# Display
		if parent_issue == 'DELETED':
			BOX = self.layout.box()
			BOX.operator(misc.CleanOrphans.bl_idname, text="Clean Orphan Outlines", icon="BRUSH_DATA")
		elif parent_issue == 'UNPARENTED':
			BOX = self.layout.box()
			op = BOX.operator(misc.FixParent.bl_idname, text="Fix Outline Parent", icon="BRUSH_DATA")
			op.target = active.name
		elif len(context.selected_objects) > 0 and context.active_object.type == "MESH":
			DisplayOutlines(self.layout, context)
		else:
			LABEL_BOX = self.layout.box()
			LABEL = LABEL_BOX.row()
			LABEL.alignment = 'CENTER'
			LABEL.label(text="No mesh selected.")
		
		# Number of Outlines/Applied Objects
		DisplayTotal(self.layout, context)
				

def DisplayTriggers(layout, context):
	MISC = layout.row(align=True)
	MISC.alignment = "LEFT"
	# Hide All
	H = context.scene.animeoutline.show_all
	MISC.operator(misc.HideAll.bl_idname, text="Show", icon="CHECKBOX_HLT" if H else "CHECKBOX_DEHLT", emboss=False)
	# Display Target (Modifier Base)
	R = context.scene.animeoutline.show_reference
	MISC.operator(misc.ShowReference.bl_idname, text="Reference", icon="CHECKBOX_HLT" if R else "CHECKBOX_DEHLT", emboss=False)
	# Lock All
	L = context.scene.animeoutline.lock_all
	MISC.operator(misc.LockAll.bl_idname, text="Lock", icon="CHECKBOX_HLT" if L else "CHECKBOX_DEHLT", emboss=False)

def DisplayOutlines(layout, context):
	# BOX > COLUMN > REF + OUTLINES + ADD

	# Base mesh & Outlines
	BOX = layout.box()
	COLUMN = BOX.column(align=True)

	# Get Parent
	parent = context.active_object
	if parent.data.animeoutline.state == "OUTLINE" and parent.parent != None:
		parent = parent.parent

	# Disable if EDIT MODE enabled
	if parent.mode == "EDIT":
		BOX.enabled = False
	else:
		BOX.enabled = True


	### PARENT BUTTON =============================================================================
	PARENT = COLUMN.row(align=True)
	NAME = PARENT.row(align=True)
	NAME.alignment = "LEFT"

	# Icon
	ref_icon = "MESH_DATA"
	if parent.data.animeoutline.state == "APPLIED": ref_icon = "LOCKED"
	elif parent == context.active_object: ref_icon = "TRIA_RIGHT"
	else: ref_icon = "OBJECT_DATA"

	# Display reference button and set target
	operator_base = NAME.operator(misc.Select.bl_idname, text=parent.name, icon=ref_icon, emboss=False)
	operator_base.target = parent.name
	operator_base.panel = False
	
	# Display apply/restore button
	APPLY = PARENT.row()
	APPLY.alignment = "RIGHT"
	if parent.data.animeoutline.state == 'APPLIED':
		APPLY.operator(apply.Restore.bl_idname, text="Restore")
	else:
		APPLY.operator(apply.Apply.bl_idname, text="Apply")
	
	# Disable apply/restore button
	if parent.data.animeoutline.state == 'NONE':
		APPLY.enabled = False


	### OUTLINE BUTTONS ==========================================================================
	COLUMN.separator()
	OUTLINES = COLUMN.column(align=True)

	# NOT APPLIED
	if parent.data.animeoutline.state == 'REF':
		for i in range(len(parent.children)):
			if parent.children[i].data.animeoutline.state == 'OUTLINE':
				LINE = OUTLINES.row(align=True)

				# Color
				color = LINE.row(align=True)
				color.ui_units_x = 1
				if parent.children[i].modifiers and parent.children[i].modifiers[0].node_group.name == "Anime Outline - Base" and parent.children[i].modifiers[len(parent.children[i].modifiers) - 1].node_group.name == "Anime Outline - Render":
					if (3, 6, 0) <= bpy.app.version < (4, 0, 0): color.prop(parent.children[i].modifiers[0], f'["Input_{misc.ConvertSocketID(10)}"]', text="")
					elif (4, 0, 0) <= bpy.app.version < (5, 2, 0): color.prop(parent.children[i].modifiers[0], '["Socket_10"]', text="")
					else: color.prop(parent.children[i].modifiers[0].properties.inputs.Socket_10, "value", text="")
				else:
					op = color.operator(add.FixOutline.bl_idname, text="", icon="RECOVER_LAST")
					op.target = parent.children[i].name

				# Select Outline Button
				nameoutlinefull = parent.children[i].name
				namesplit = nameoutlinefull.split(" - ")
				nameoutline = namesplit[len(namesplit) - 1]
				if nameoutline == "": nameoutline = " "
				op_outline = LINE.operator(misc.Select.bl_idname, text=nameoutline, icon="TRIA_RIGHT" if context.active_object.name == nameoutlinefull else "BLANK1")
				op_outline.target = nameoutlinefull
				op_outline.panel = True

				# Rename
				op_rename = LINE.operator(add.RenameOutline.bl_idname, text="", icon="GREASEPENCIL")
				op_rename.target = nameoutlinefull

				# Show/Hide
				op_hide = LINE.operator(add.HideOutline.bl_idname, text="", icon="HIDE_OFF" if bpy.data.objects.get(nameoutlinefull).data.animeoutline.show else "HIDE_ON")
				op_hide.target = nameoutlinefull

				# Delete Button
				op_delete = LINE.operator(add.DeleteOutline.bl_idname, text="", icon="X")
				op_delete.target = parent.children[i].name
	# APPLIED
	elif parent.data.animeoutline.state == 'APPLIED':
		for i in range(parent.animeoutline[0].max):
			namesplit = parent.animeoutline[0][str(i)].name.split(" - ")
			nameoutline = namesplit[len(namesplit) - 1]
			LINE = OUTLINES.row(align=True)
			color = LINE.row(align=True)
			color.ui_units_x = 1
			if (3, 6, 0) <= bpy.app.version < (4, 0, 0): color.prop(parent.animeoutline[0][str(i)].modifiers[0], f'["Input_{misc.ConvertSocketID(10)}"]', text="")
			elif (4, 0, 0) <= bpy.app.version < (5, 2, 0): color.prop(parent.animeoutline[0][str(i)].modifiers[0], '["Socket_10"]', text="")
			else: color.prop(parent.animeoutline[0][str(i)].modifiers[0].properties.inputs.Socket_10, "value", text="")
			# color.prop(parent.animeoutline[0][str(i)].modifiers[0], '["Socket_10"]', text="")
			LINE.operator(misc.Select.bl_idname, text=nameoutline, icon="BLANK1")
			LINE.operator(add.RenameOutline.bl_idname, text="", icon="GREASEPENCIL")
			LINE.operator(add.HideOutline.bl_idname, text="", icon="HIDE_OFF")
			LINE.operator(add.DeleteOutline.bl_idname, text="", icon="X")

	# Add Button
	ADD = COLUMN.row(align=True)
	ADD.scale_x = 10
	ADD.operator(add.AddOutline.bl_idname, text="", icon="ADD")
	
	# Disable UI
	if parent.data.animeoutline.state == "APPLIED":
		NAME.enabled = False
		OUTLINES.enabled = False
		ADD.enabled = False

def DisplayTotal(layout, context):
	TXT_COL = layout.column()
	total_applied = "# Applied in the Scene"
	total_outlines = "# Outline(s) in the Scene"

	# Translate
	try:
		total_applied = langs.langs[bpy.app.translations.locale]['*', total_applied]
		total_outlines = langs.langs[bpy.app.translations.locale]['*', total_outlines]
	except: pass

	# Display
	if bpy.context.scene.animeoutline:
		if bpy.context.scene.animeoutline.total_applied != 0:
			APPLIED = TXT_COL.row()
			APPLIED.enabled = False
			APPLIED.alignment = 'CENTER'
			APPLIED.label(text=total_applied.replace("#", str(int(bpy.context.scene.animeoutline.total_applied))))
		if bpy.context.scene.animeoutline.total_outlines != 0:
			OUTLINES = TXT_COL.row()
			OUTLINES.enabled = False
			OUTLINES.alignment = 'CENTER'
			OUTLINES.label(text=total_outlines.replace("#", str(int(bpy.context.scene.animeoutline.total_outlines))))


# REGISTER  --------------------------------------------------------------------------------------------------
def register_icons():
	# Icons
	global parent_path
	global addon_icons
	addon_icons = bpy.utils.previews.new()

	end_format = "svg"
	if bpy.app.version < (4, 0, 0): end_format = "png" # Before Blender 4.0, icons have to be PNG
	addon_icons.load("icon", str(parent_path / f"misc/icon.{end_format}"), "IMAGE")
	addon_icons.load("warning", str(parent_path / f"misc/warning.{end_format}"), "IMAGE")

def unregister_icons():
	# Icon
	global addon_icons
	bpy.utils.previews.remove(addon_icons)


classes = [
	ANIMEOUTLINE_PT_settings,
	ANIMEOUTLINE_PT_defaultthickness,
	ANIMEOUTLINE_PT_main,
	# ANIMEOUTLINE_PT_update,
	]

def register():
	for cls in classes:
		bpy.utils.register_class(cls)

def unregister():
	for cls in reversed(classes):
		bpy.utils.unregister_class(cls)
