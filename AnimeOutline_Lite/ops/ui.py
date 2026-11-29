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
import bpy, bpy.utils.previews
from .. import mode
from . import add, apply, misc, mods, langs
if mode.lite == False: from . import export, edit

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
		pass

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

class ANIMEOUTLINE_PT_exportwrapper(bpy.types.Panel):
	bl_idname = "ANIMEOUTLINE_PT_exportwrapper"
	bl_label = "Automatic Export (Wrapper)"
	bl_space_type = "VIEW_3D"
	bl_region_type = "UI"
	bl_category = "Anime Outline"
	bl_parent_id = ANIMEOUTLINE_PT_settings.bl_idname
	bl_options = {'DEFAULT_CLOSED'}

	def draw(self, context):
		WRAP = self.layout.column(align=True)
		WRAP.enabled = not mode.lite
		# WRAP.label(text="Automatic Export [Experimental]")
		wrap_icon = "SCRIPT"
		if context.scene.animeoutline.export_wrapper != context.scene.animeoutline.export_wrapper_backup or context.scene.animeoutline.export_wrapper == "":
			wrap_icon = "SCRIPT"
		elif context.scene.animeoutline.export_wrapper_success:
			wrap_icon = "CHECKMARK"
		else:
			wrap_icon = "NOT_FOUND"
		WRAP.prop(context.scene.animeoutline, "export_wrapper", text="", placeholder="Python Command", icon=wrap_icon)

		if context.scene.animeoutline.export_wrapper != context.scene.animeoutline.export_wrapper_backup:
			WRAP.label(text="A restart of Blender is required.", icon_value=addon_icons["warning"].icon_id)

		if "bpy.ops.wm" in context.scene.animeoutline.export_wrapper:
			WRAP.label(text="Native Class can't be wrapped yet.", icon_value=addon_icons["warning"].icon_id)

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
		self.layout.label(text=f"Anime Outline{' (Lite)' if mode.lite else ''}", icon_value=addon_icons["icon"].icon_id)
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
		
		if len(context.selected_objects) > 0 and context.active_object.type == "MESH":
			DisplayOutlines(self.layout, context)
		else:
			LABEL_BOX = self.layout.box()
			LABEL = LABEL_BOX.row()
			LABEL.alignment = 'CENTER'
			LABEL.label(text="No mesh selected.")
		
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

	### REFERENCE BUTTON ========================================================================
	REF = COLUMN.row(align=True)
	NAME = REF.row(align=True)
	NAME.alignment = "LEFT"

	# Reference icon
	ref_icon = "MESH_DATA"
	if parent.data.animeoutline.state == "APPLIED": ref_icon = "LOCKED"
	elif parent == context.active_object: ref_icon = "TRIA_RIGHT"
	else: ref_icon = "OBJECT_DATA"

	# Display reference button and set target
	operator_base = NAME.operator(misc.Select.bl_idname, text=parent.name, icon=ref_icon, emboss=False)
	operator_base.target = parent.name
	operator_base.panel = True
	
	# Display apply/restore button
	APPLY = REF.row()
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
	if parent.data.animeoutline.state == 'REF':
		for i in range(len(parent.children)):
			if parent.children[i].data.animeoutline.state == 'OUTLINE':
				LINE = OUTLINES.row(align=True)

				# Color
				color = LINE.row(align=True)
				color.ui_units_x = 1
				if parent.children[i].modifiers[0] and parent.children[i].modifiers[0].node_group.name == "Anime Outline - Base":
					if (3, 6, 0) <= bpy.app.version < (4, 0, 0): color.prop(parent.children[i].modifiers[0], f'["Input_{misc.ConvertID(10)}"]', text="")
					elif (4, 0, 0) <= bpy.app.version < (5, 2, 0): color.prop(parent.children[i].modifiers[0], '["Socket_10"]', text="")
					else: color.prop(parent.children[i].modifiers[0].properties.inputs.Socket_10, "value", text="")
				else:
					color.prop(context.scene.animeoutline, "color_missing", text="")
					color.enabled = False

				# Select Outline Button
				nameoutlinefull = parent.children[i].name
				namesplit = nameoutlinefull.split(" - ")
				nameoutline = namesplit[len(namesplit) - 1]
				if nameoutline == "": nameoutline = " "
				op_outline = LINE.operator(misc.Select.bl_idname, text=nameoutline, icon="TRIA_RIGHT" if context.active_object.name == nameoutlinefull else "BLANK1")
				op_outline.target = nameoutlinefull

				# Rename
				op_rename = LINE.operator(add.RenameOutline.bl_idname, text="", icon="GREASEPENCIL")
				op_rename.target = nameoutlinefull

				# Show/Hide
				hide_state = (bpy.data.objects.get(nameoutlinefull).modifiers[0].show_viewport)
				op_hide = LINE.operator(add.HideOutline.bl_idname, text="", icon="HIDE_OFF" if hide_state else "HIDE_ON")
				op_hide.target = nameoutlinefull

				# Delete Button
				op_delete = LINE.operator(add.DeleteOutline.bl_idname, text="", icon="X")
				op_delete.target = parent.children[i].name
	elif parent.data.animeoutline.state == 'APPLIED':
		for i in range(parent.animeoutline[0].max):
			namesplit = parent.animeoutline[0][str(i)].name.split(" - ")
			nameoutline = namesplit[len(namesplit) - 1]
			LINE = OUTLINES.row(align=True)
			color = LINE.row(align=True)
			color.ui_units_x = 1
			if (3, 6, 0) <= bpy.app.version < (4, 0, 0): color.prop(parent.animeoutline[0][str(i)].modifiers[0], f'["Input_{misc.ConvertID(10)}"]', text="")
			elif (4, 0, 0) <= bpy.app.version < (5, 2, 0): color.prop(parent.animeoutline[0][str(i)].modifiers[0], '["Socket_10"]', text="")
			else: color.prop(parent.animeoutline[0][str(i)].modifiers[0].properties.inputs.Socket_10, "value", text="")
			# color.prop(parent.animeoutline[0][str(i)].modifiers[0], '["Socket_10"]', text="")
			LINE.operator(misc.Empty.bl_idname, text=nameoutline, icon="BLANK1")
			LINE.operator(misc.Empty.bl_idname, text="", icon="GREASEPENCIL")
			LINE.operator(misc.Empty.bl_idname, text="", icon="HIDE_OFF")
			LINE.operator(misc.Empty.bl_idname, text="", icon="X")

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


# EDIT --------------------------------------------------------------------------------------------------------
class ANIMEOUTLINE_PT_edit(bpy.types.Panel):
	bl_idname = "ANIMEOUTLINE_PT_edit"
	bl_label = "Attribute Editor"
	bl_space_type = "VIEW_3D"
	bl_region_type = "UI"
	bl_category = "Anime Outline"

	@classmethod
	def poll(cls, context):
		if context.active_object and context.active_object.type == "MESH":
			parent = context.active_object
			if parent.data.animeoutline.state == "OUTLINE":
				parent = parent.parent

			if parent.mode == "EDIT":
				return True

	def draw_header(self, context):
		header = self.layout.row(align=True)
		header.label(text="", icon_value=addon_icons["icon"].icon_id)

	def draw(self, context):
		# Get Parent
		parent = bpy.context.active_object
		if parent.data.animeoutline.state == "OUTLINE":
			parent = parent.parent

		# Lite Warning
		if mode.lite:
			BOX = self.layout.box()
			LAB = BOX.row()
			LAB.alignment = 'CENTER'
			LAB.label(text="Not available in Lite Version !", icon_value=addon_icons["warning"].icon_id)
		
		# Draw
		DisplayThickness(self.layout, parent)
		self.layout.separator()
		DisplayDelete(self.layout, parent)
		self.layout.separator()
		DisplayColor(self.layout, parent)

def DisplayThickness(layout, parent):
	THICK_BOX = layout.box()
	THICK_BOX.enabled = not mode.lite
	THICK = THICK_BOX.column()

	THICK_LABEL = THICK.row(align=True)
	# THICK_LABEL.prop(bpy.context.scene.animeoutline, "thickness_attribute", text="")
	THICK_LABEL.prop_search(bpy.context.scene.animeoutline, "thickness_attribute", parent, "vertex_groups", text="", icon="DOT", results_are_suggestions=True)
	op_ = THICK_LABEL.operator(edit.ClearVertexGroup.bl_idname, text="", icon="TRASH")
	op_.group = bpy.context.scene.animeoutline.thickness_attribute

	THICK_BUTTONS = THICK.row(align=True)
	THICK_BUTTONS.scale_y = 1.5

	for i in range(5):
		value = i * 0.25
		op = THICK_BUTTONS.operator(edit.SetVertexGroup.bl_idname, text=f"{value}".replace(".0", ""))
		op.group = bpy.context.scene.animeoutline.thickness_attribute
		op.weight = value

	THICK_CUSTOM = THICK.row(align=True)
	THICK_CUSTOM.prop(bpy.context.scene.animeoutline, "thickness_value", text="", slider=True)
	op = THICK_CUSTOM.operator(edit.SetVertexGroup.bl_idname, text="Assign")
	op.group = bpy.context.scene.animeoutline.thickness_attribute
	op.weight = bpy.context.scene.animeoutline.thickness_value

def DisplayDelete(layout, parent):
	DELETE_BOX = layout.box()
	DELETE_BOX.enabled = not mode.lite
	DELETE = DELETE_BOX.column()

	DELETE_LABEL = DELETE.row(align=True)
	# DELETE_LABEL.prop(bpy.context.scene.animeoutline, "delete_attribute", text="")
	DELETE_LABEL.prop_search(bpy.context.scene.animeoutline, "delete_attribute", parent, "vertex_groups", text="", icon="DOT", results_are_suggestions=True)
	op = DELETE_LABEL.operator(edit.ClearVertexGroup.bl_idname, text="", icon="TRASH")
	op.group = bpy.context.scene.animeoutline.delete_attribute

	DELETE_BUTTONS = DELETE.row(align=True)
	DELETE_BUTTONS.scale_y = 1.5

	op_on = DELETE_BUTTONS.operator(edit.SetVertexGroup.bl_idname, text="Show")
	op_on.group = bpy.context.scene.animeoutline.delete_attribute
	op_on.weight = 0

	op_off = DELETE_BUTTONS.operator(edit.SetVertexGroup.bl_idname, text="Hide")
	op_off.group = bpy.context.scene.animeoutline.delete_attribute
	op_off.weight = 1

def DisplayColor(layout, parent):
	COLOR_BOX = layout.box()
	COLOR_BOX.enabled = not mode.lite
	COLOR = COLOR_BOX.column()

	COLOR_LABEL = COLOR.row(align=True)
	# COLOR_LABEL.prop(bpy.context.scene.animeoutline, "color_attribute", text="")
	COLOR_LABEL.prop_search(bpy.context.scene.animeoutline, "color_attribute", parent.data, "color_attributes", text="", results_are_suggestions=True)
	op = COLOR_LABEL.operator(edit.ClearColorAttribute.bl_idname, text="", icon="TRASH")
	op.group = bpy.context.scene.animeoutline.color_attribute

	COLOR_BUTTONS = COLOR.row(align=True)
	COLOR_BUTTONS.scale_y = 1.5

	COLOR_BUTTONS.prop(bpy.context.scene.animeoutline, "color_value", text="")
	op = COLOR_BUTTONS.operator(edit.SetColorAttribute.bl_idname, text="Apply")
	op.group = bpy.context.scene.animeoutline.color_attribute
	op.color = bpy.context.scene.animeoutline.color_value

	COLOR_SHELF = COLOR.row(align=True)
	COLOR_SHELF.scale_y = 1.25
	COLOR_SHELF.prop(bpy.context.scene.animeoutline, "color_shelf_1", text="")
	COLOR_SHELF.prop(bpy.context.scene.animeoutline, "color_shelf_2", text="")
	COLOR_SHELF.prop(bpy.context.scene.animeoutline, "color_shelf_3", text="")
	COLOR_SHELF.prop(bpy.context.scene.animeoutline, "color_shelf_4", text="")
	COLOR_SHELF.prop(bpy.context.scene.animeoutline, "color_shelf_5", text="")
	COLOR_SHELF.prop(bpy.context.scene.animeoutline, "color_shelf_6", text="")
	COLOR_SHELF.prop(bpy.context.scene.animeoutline, "color_shelf_7", text="")
	COLOR_SHELF.prop(bpy.context.scene.animeoutline, "color_shelf_8", text="")


# MODIFIERS --------------------------------------------------------------------------------------------------
def DisplayModifiers(self, context):
	layout = self.layout

	if context.active_object.type != 'MESH': return
	if context.active_object.data.animeoutline.state != 'OUTLINE': return

	MODS_BOX = layout.box()
	MODS = MODS_BOX.row(align=True)

	MODS_0 = MODS.row(align=True)
	MODS_0.alignment = "LEFT"
	MODS_0.label(text="", icon_value=addon_icons["icon"].icon_id)
	MODS_0.separator(factor=0.5)
	
	MODS_1 = MODS.row(align=True)
	MODS_1.operator(ANIMEOUTLINE_OT_modifiersbox.bl_idname, icon="ADD")

	MODS.enabled = False if context.active_object.mode == "EDIT" else True

class ANIMEOUTLINE_OT_modifiersbox(bpy.types.Operator):
	"""Anime Outline Modifiers"""

	bl_idname = "animeoutline.show_modifiers_box"
	bl_label = "Anime Outline Modifiers"

	def execute(self, context):
		def draw_popup(self, context):
			layout = self.layout
			MODS = layout.column()
			MODS.enabled = not mode.lite
			MODS.operator(mods.ThicknessByAttribute.bl_idname, text="Thickness by Attribute", icon="ADD")
			MODS.operator(mods.ThicknessByTexture.bl_idname, text="Thickness by Texture", icon="ADD")
			MODS.operator(mods.ThicknessByCamera.bl_idname, text="Thickness by Camera", icon="ADD")
			MODS.operator(mods.ThicknessByNoise.bl_idname, text="Thickness by Noise", icon="ADD")
			MODS.separator(factor=3)
			MODS.operator(mods.ColorByAttribute.bl_idname, text="Color by Attribute", icon="ADD")
			MODS.operator(mods.DeleteGeometry.bl_idname, text="Delete Geometry", icon="ADD")
			MODS.operator(mods.Subdivision.bl_idname, text="Subdivision", icon="ADD")
			MODS.separator(factor=3)
			MODS.operator(mods.EffectDepth.bl_idname, text="Effect : Depth", icon="ADD")
			MODS.operator(mods.EffectStrokes.bl_idname, text="Effect : Strokes", icon="ADD")

		# Display Popup Menu
		context.window_manager.popup_menu(draw_popup, title="")
		return {"FINISHED"}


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


def register():
	# Classes
	bpy.utils.register_class(ANIMEOUTLINE_PT_settings)
	bpy.utils.register_class(ANIMEOUTLINE_PT_defaultthickness)
	bpy.utils.register_class(ANIMEOUTLINE_PT_main)
	bpy.utils.register_class(ANIMEOUTLINE_OT_modifiersbox)
	# bpy.utils.register_class(ANIMEOUTLINE_PT_update)
	
	if mode.lite == False: bpy.utils.register_class(ANIMEOUTLINE_PT_exportwrapper)
	if mode.lite == False: bpy.utils.register_class(ANIMEOUTLINE_PT_edit)

	# UI Injection
	if mode.lite == False: bpy.types.DATA_PT_modifiers.append(DisplayModifiers)

def unregister():
	# Classes
	bpy.utils.unregister_class(ANIMEOUTLINE_PT_settings)
	bpy.utils.unregister_class(ANIMEOUTLINE_PT_defaultthickness)
	bpy.utils.unregister_class(ANIMEOUTLINE_PT_main)
	bpy.utils.unregister_class(ANIMEOUTLINE_OT_modifiersbox)
	# bpy.utils.unregister_class(ANIMEOUTLINE_PT_update)

	if mode.lite == False: bpy.utils.unregister_class(ANIMEOUTLINE_PT_exportwrapper)
	if mode.lite == False: bpy.utils.unregister_class(ANIMEOUTLINE_PT_edit)

	# UI Injection
	if mode.lite == False: bpy.types.DATA_PT_modifiers.remove(DisplayModifiers)
